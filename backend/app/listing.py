"""
listing.py
----------
Phase 7 — AI Listing Generator.

In simple words:
  1. We gather the facts about an account (rank, skins, recall, price).
  2. We turn those facts into a friendly Burmese sales post.
       - If a GEMINI_API_KEY is set in .env, we ask Google's Gemini (a real
         LLM, free tier) to write it.
       - If there is NO key (or the call fails), we fall back to a built-in
         Burmese template that fills in the same facts.
  3. The seller can then review, edit, and save the text (done in main.py).

No extra Python packages are needed: the Gemini call uses the standard library
(urllib), so it works without installing an SDK.
"""

import os
import re
import json
import time
import urllib.request
import urllib.error
from typing import List, Optional, Tuple, Dict

from . import catalog

# Gemini settings (all optional — read from .env / environment).
#   GEMINI_API_KEY : your free key from https://aistudio.google.com/apikey
#   GEMINI_MODEL   : which model to use (names change over time; override here)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

# ---------------------------------------------------------------------------
# What counts as a "valuable" skin worth listing. Myanmar sellers don't list
# every skin — only the notable tiers below, named as HERO + collab/event or
# HERO + tier (e.g. "Paquito KOF", "Alucard Legend skin"). Ordinary tiers
# (plain Special, Painted, Starlight, Elite, Seasonal, Basic) are skipped.
# ---------------------------------------------------------------------------

# A skin is listed when its BADGE (the text read off the top-right of the card)
# CONTAINS one of these words — so 'Collector Titans' and 'Collector 10th' both
# qualify via 'collector'. Everything else (plain Normal, Elite, Special, Basic,
# Starlight, Painted, Christmas, Seasons, ...) is skipped. Lowercased.
NOTABLE_TIERS = {"legend", "grand", "collector", "epic", "lucky box"}
# Premium collaborations / named events that make a skin worth listing even when
# its badge carries no tier word (matched as a substring of the badge).
COLLAB_WORDS = {
    "kof", "king of fighters", "naruto", "jujutsu kaisen", "street fighter",
    "saint seiya", "transformers", "deadly sins", "m world", "mistbenders",
    "titans", "neobeasts", "zenith", "aspirants", "soul vessel", "attack on titan",
}
# Any badge word that counts as "worth listing" (substring match).
KEEP_WORDS = NOTABLE_TIERS | COLLAB_WORDS
# For ordering the post: a badge's main tier, lowest shown first.
_TIER_ORDER = ["legend", "grand", "collector", "epic", "lucky box"]

# The high-value tiers a buyer always wants to see — these are ALWAYS listed in
# full. Epic is handled separately (capped), and anything below Epic is dropped.
PREMIUM_TIERS = {"legend", "grand", "collector", "lucky box"}
# Epic skins are common, so we only show a few popular ones then write "etc.".
EPIC_CAP = 4


def _classify(label: str) -> str:
    """Bucket a resolved badge/label into how the post should treat it:
      'premium' — Legend / Grand / Collector / Lucky Box, OR any collaboration
                  skin (these are always listed, in full);
      'epic'    — a plain Epic skin (listed only up to EPIC_CAP, then 'etc.');
      'skip'    — anything else (ordinary tiers — not listed).
    A collaboration always wins over the Epic bucket (a collab Epic is premium)."""
    b = (label or "").lower()
    if any(w in b for w in COLLAB_WORDS):
        return "premium"
    if any(w in b for w in PREMIUM_TIERS):
        return "premium"
    if "epic" in b:
        return "epic"
    return "skip"


def _api_key() -> Optional[str]:
    """Read the Gemini key fresh each call (so adding it to .env needs no restart
    of this module's import, just the normal process env)."""
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    return key.strip() if key else None


def _is_valuable(badge: str) -> bool:
    """True when the badge is worth listing — it contains a notable tier or a
    collaboration/event word. 'Collector Titans', 'Lucky Box', 'Street Fighter'
    -> True; 'Elite', 'Christmas', '' -> False."""
    b = (badge or "").lower()
    return any(w in b for w in KEEP_WORDS)


def _badge_rank(badge: str) -> int:
    """Sort key: order the post by the badge's main tier (Legend first), with
    pure-collab badges (no tier word) coming after the tiers."""
    b = (badge or "").lower()
    for i, w in enumerate(_TIER_ORDER):
        if w in b:
            return i
    return len(_TIER_ORDER)


# How a CSV collaboration/event value is written in the post. The CSV stores
# long labels like 'MLBB x The King of Fighters (KOF)'; sellers write the short
# form. Lowercased key -> short display.
COLLAB_SHORT = {
    "the king of fighters": "KOF",
    "king of fighters": "KOF",
    "naruto shippuden": "Naruto",
    "jujutsu kaisen": "Jujutsu Kaisen",
    "street fighter": "Street Fighter",
    "saint seiya": "Saint Seiya",
    "attack on titan": "Attack on Titan",
    "transformers": "Transformers",
    "soul vessels": "Soul Vessel",
    "soul vessel": "Soul Vessel",
    "the aspirants": "Aspirants",
}
# CSV series values that are not really a premium collab (a tier mirror / blank).
SERIES_NOT_COLLAB = {
    "", "none", "collector", "legend", "epic", "grand", "basic", "special",
    "starlight", "season", "seasonal", "zodiac", "lucky box", "mythic",
}


def _short_collab(series: Optional[str]) -> Optional[str]:
    """Shorten a collaboration/event label to how sellers write it, e.g.
    'MLBB x The King of Fighters (KOF)' -> 'KOF', 'Soul Vessels' -> 'Soul
    Vessel'. Returns None for values that are not a real collab/event."""
    if not series:
        return None
    s = series.strip()
    if s.lower() in SERIES_NOT_COLLAB:
        return None
    base = re.sub(r"^\s*MLBB\s*x\s*", "", s, flags=re.IGNORECASE).strip()
    m = re.search(r"\(([^)]+)\)", base)                   # a '(KOF)' style alias
    if m and m.group(1).strip().isupper() and len(m.group(1).strip()) <= 5:
        return m.group(1).strip()
    base = re.sub(r"\s*\([^)]*\)", "", base).strip()
    if base.lower() in SERIES_NOT_COLLAB:
        return None
    return COLLAB_SHORT.get(base.lower(), base)


def _resolve(skin) -> Dict:
    """Work out a skin's tier/collab in the seller's required order:
      1) the BADGE our OCR read off the card (ground truth);
      2) if the badge was unclear, the main CSV (by skin name) — a
         collaboration/event is preferred over a plain tier;
      3) if still unknown, the PDF reference tag.
    Returns {hero, name, label, known}. `known` is False only when NONE of the
    sources knew it — those go to the AI for a knowledge check.
    """
    hero = (getattr(skin, "hero_name", None) or "").strip() or "Unknown"
    name = (getattr(skin, "skin_name", None) or "").strip()
    badge = (getattr(skin, "rarity", None) or "").strip()
    if badge:                                            # 1) OCR badge
        return {"hero": hero, "name": name, "label": badge, "known": True}
    row = catalog.match_skin(name, hero)                 # 2) main CSV
    if row:
        collab = _short_collab(row.get("series"))        # collab beats tier
        if collab:
            return {"hero": hero, "name": name, "label": collab, "known": True}
        if row.get("rarity"):
            return {"hero": hero, "name": name, "label": row["rarity"], "known": True}
    ref = catalog.match_reference(name, hero)             # 3) PDF reference
    tag = (ref or {}).get("tag")
    if tag:
        return {"hero": hero, "name": name, "label": _short_collab(tag) or tag, "known": True}
    return {"hero": hero, "name": name, "label": None, "known": False}    # 4) AI


def _select_skins(skins: List) -> Tuple[List[str], List[str], bool]:
    """Pick the skins worth listing, the way Myanmar sellers do — NOT every skin.
    Returns (premium, epics, epic_more):
      premium   — ALWAYS listed in full: Legend / Grand / Collector / Lucky Box
                  and every collaboration skin, each as 'Hero (Tier/Collab)',
                  ordered (Legend first).
      epics     — at most EPIC_CAP plain-Epic skins (the rest are summarised).
      epic_more — True when there were more Epic skins than we kept, so the post
                  should add an 'etc.' line after the epics.
    Ordinary tiers (Elite, Special, Starlight, Season, Basic...) are dropped."""
    seen = set()
    prem_rows: List[Tuple[int, str]] = []
    epics: List[str] = []
    for s in skins:
        r = _resolve(s)
        if not r["known"] or not _is_valuable(r["label"]):
            continue
        label = f"{r['hero']} ({r['label']})"
        if label.lower() in seen:
            continue
        seen.add(label.lower())
        kind = _classify(r["label"])
        if kind == "premium":
            prem_rows.append((_badge_rank(r["label"]), label))
        elif kind == "epic":
            epics.append(label)
    prem_rows.sort(key=lambda r: (r[0], r[1]))
    premium = [label for _, label in prem_rows]
    epic_more = len(epics) > EPIC_CAP
    return premium, epics[:EPIC_CAP], epic_more


def _unknown_skins(skins: List) -> List[Dict]:
    """Owned skins NO source could identify — the AI gets ONLY these to try to
    resolve from its own MLBB knowledge (else they go to 'Please verify')."""
    out, seen = [], set()
    for s in skins:
        r = _resolve(s)
        if r["known"] or not r["name"]:
            continue
        key = (r["hero"].lower(), r["name"].lower())
        if key in seen:
            continue
        seen.add(key)
        out.append({"hero": r["hero"], "name": r["name"]})
    return out


def _facts(account, skins: List, recall: List) -> Dict:
    """Pull the useful facts out of the account + its skins + recall effects."""
    recall_names = [r.effect_name for r in recall if getattr(r, "effect_name", None)]
    price = None
    if getattr(account, "price", None) is not None:
        # Show a clean integer when the price has no decimals (e.g. 200000).
        p = account.price
        price = f"{int(p):,}" if p == int(p) else f"{p:,}"
    premium, epics, epic_more = _select_skins(skins)
    return {
        "title": account.title,
        "rank": account.rank,
        "highest_rank": account.highest_rank,
        "collector_level": account.collector_level,
        "collection_points": account.collection_points,
        "skin_count": account.skin_count,
        "total_skins": account.total_skins,
        "price": price,
        "currency": account.currency or "MMK",
        "skin_lines": premium,       # ALWAYS listed: Legend/Grand/Collector/LuckyBox/Collab
        "epic_lines": epics,         # at most EPIC_CAP Epic skins
        "epic_more": epic_more,      # True -> add an 'etc.' line after the epics
        "unknown_skins": _unknown_skins(skins),  # no source knew — AI/verify only
        "recall": recall_names,                  # recall effects (all Epic tier)
    }


# ----------------------------------------------------------------------------
# Built-in Burmese template (used when there is no Gemini key, or Gemini fails)
# ----------------------------------------------------------------------------
def _template_my(f: Dict) -> str:
    """Assemble a tidy Burmese sales post from the facts. Only includes a line
    when we actually have that piece of data. Each valuable skin is written as
    'Hero (Badge)' — the exact tier/collab read off the card."""
    lines: List[str] = ["🔥 MLBB Account ရောင်းရန် 🔥", ""]

    if f["collector_level"]:
        lines.append(f"👑 Collector Level — {f['collector_level']}")
    if f["rank"]:
        lines.append(f"🏆 လက်ရှိ Rank — {f['rank']}")
    if f["highest_rank"]:
        lines.append(f"⭐ အမြင့်ဆုံး Rank — {f['highest_rank']}")
    if f["skin_count"] is not None:
        total = f"/{f['total_skins']}" if f["total_skins"] else ""
        lines.append(f"🎮 Skins — {f['skin_count']}{total} လုံး")
    if f["collection_points"] is not None:
        lines.append(f"💎 Collection Points — {f['collection_points']:,}")

    if f["skin_lines"]:
        lines.append("")
        lines.append("🎨 Top Skins (Legend / Grand / Collector / Lucky Box / Collab) —")
        lines += [f"• {it}" for it in f["skin_lines"]]

    if f["epic_lines"]:
        lines.append("")
        lines.append("💠 Epic Skins —")
        lines += [f"• {it}" for it in f["epic_lines"]]
        if f["epic_more"]:
            lines.append("• etc...")

    if f["unknown_skins"]:
        lines.append("")
        lines.append("⚠️ Please verify —")
        lines += [f"• {u['hero']} — {u['name']}" for u in f["unknown_skins"]]

    if f["recall"]:
        lines.append("")
        lines.append("🌀 Epic Recall Effects —")
        lines += [f"• {name}" for name in f["recall"]]

    if f["price"]:
        lines.append("")
        lines.append(f"💰 ဈေးနှုန်း — {f['price']} {f['currency']}")

    lines.append("")
    lines.append("📩 စိတ်ဝင်စားပါက Inbox မှာ မေးမြန်းနိုင်ပါတယ် ✅")
    return "\n".join(lines)


# ----------------------------------------------------------------------------
# Gemini (real LLM) path
# ----------------------------------------------------------------------------
def _build_prompt(f: Dict) -> str:
    """Write the instructions we send to Gemini.

    The workflow the seller asked for:
      OCR reads the hero + skin name AND the BADGE printed on each card (the
      tier or collaboration name, e.g. 'LUCKYBOX', 'COLLECTOR', 'KOF'). That
      badge is the GROUND TRUTH for the tier/collab. We pass hero + skin name +
      badge to Gemini, which classifies each skin from its badge and writes the
      Burmese post naming skins as HERO + collab/tier. Gemini must NOT invent or
      change a tier — the badge decides it.
    """
    facts: List[str] = []
    if f["collector_level"]:
        facts.append(f"Collector level: {f['collector_level']}")
    if f["rank"]:
        facts.append(f"Current rank: {f['rank']}")
    if f["highest_rank"]:
        facts.append(f"Highest rank: {f['highest_rank']}")
    if f["skin_count"] is not None:
        total = f" of {f['total_skins']}" if f["total_skins"] else ""
        facts.append(f"Skins owned: {f['skin_count']}{total}")
    if f["collection_points"] is not None:
        facts.append(f"Collection points: {f['collection_points']}")
    if f["price"]:
        facts.append(f"Price: {f['price']} {f['currency']}")
    facts_block = "\n".join(f"- {x}" for x in facts) or "- (no details provided)"

    # Skins are already resolved in priority order (OCR badge -> CSV -> PDF) AND
    # already filtered the way sellers list them:
    #   `skin_lines` — PREMIUM skins (Legend/Grand/Collector/Lucky Box/Collab),
    #                  pre-written as 'Hero (Tier/Collab)'. List ALL of these.
    #   `epic_lines` — a SHORT, capped sample of Epic skins (do not expand).
    #   `epic_more`  — True when more Epic skins exist than we kept ('etc.').
    #   `unknown_skins` — not identified by any source (AI knowledge, premium only).
    premium_block = "\n".join(f"- {line}" for line in f["skin_lines"]) or "- (none)"
    epic_block = "\n".join(f"- {line}" for line in f["epic_lines"]) or "- (none)"
    unknown_block = "\n".join(
        f"- {u['hero']} — {u['name']}" for u in f["unknown_skins"]
    ) or "- (none)"

    sections = [f"Account facts:\n{facts_block}"]
    sections.append(
        "PREMIUM skins — Legend / Grand / Collector / Lucky Box / collaboration. "
        "List EVERY one of these, EXACTLY as written, keeping the parentheses "
        "verbatim:\n" + premium_block
    )
    epic_note = (
        epic_block
        + ("\n- etc... (there are MORE Epic skins — do NOT list them, just write "
           "\"etc\")" if f["epic_more"] else "")
    )
    sections.append(
        "EPIC skins — a short sample only. List ONLY the Epic skins below; do NOT "
        "add any other Epic skins:\n" + epic_note
    )
    sections.append(
        "UNIDENTIFIED skins — no source knew these. Use your own MLBB knowledge "
        "(see STEP 3):\n" + unknown_block
    )
    if f["recall"]:
        sections.append("Epic recall effects:\n" + ", ".join(f["recall"]))

    return (
        "You are helping a Myanmar seller write a short Mobile Legends: Bang Bang "
        "(MLBB) account sales post in Burmese, in the style sellers use on "
        "Facebook/Telegram.\n\n"
        "IMPORTANT — do NOT describe every skin. Buyers only care about the "
        "high-value skins. List ALL of the PREMIUM skins (Legend, Grand, Collector, "
        "Lucky Box, and collaboration skins), but for EPIC skins show only the few "
        "given and then write 'etc' — never list every Epic. Skip ordinary skins "
        "entirely.\n\n"
        "Skins are named in the format 'Hero (Tier/Collab)', e.g. 'Balmond "
        "(Collector Titans)', 'Karina (KOF)', 'Paquito (Street Fighter)'. The "
        "tier/collab in parentheses comes, in order, from the card badge, then the "
        "catalog — it is the SOURCE OF TRUTH.\n\n"
        "STEP 1 — PREMIUM skins: list every one EXACTLY as given, keeping the text "
        "in the parentheses VERBATIM. Do NOT rephrase, shorten, translate, reorder, "
        "add the word 'skin', or write the skin's proper name. These are already "
        "correct — do NOT change a tier/collab from memory.\n\n"
        "STEP 2 — EPIC skins: list ONLY the Epic skins given (a small sample). If an "
        "'etc...' line is shown, end the Epic list with a simple 'etc' instead of "
        "more names. NEVER add Epic skins that are not in the given list.\n\n"
        "STEP 3 — UNIDENTIFIED skins: for each, use your own MLBB knowledge of that "
        "hero + skin name.\n"
        "- Add it ONLY if you are CONFIDENT it is a collaboration/event or a PREMIUM "
        "tier (Legend, Grand, Collector, Lucky Box), in the SAME 'Hero (Tier/Collab)' "
        "format, e.g. 'Dyrroth (Street Fighter)'.\n"
        "- If it is Epic or an ordinary skin (Normal, Basic, Elite, Special, "
        "Starlight, Season, Zodiac...), DROP it — do not add more Epic/ordinary skins.\n"
        "- If you are NOT sure, put it under a group titled '⚠️ Please verify' with "
        "just the hero and skin name — do NOT guess a tier.\n\n"
        "STEP 4 — write the post:\n"
        "- Put the PREMIUM skins first (you may group them loosely, e.g. Collab, "
        "Collector, Lucky Box), then a short Epic section ending in 'etc' if shown. "
        "EVERY skin line must stay in the 'Hero (Tier/Collab)' format.\n"
        "- Write marketing wording in natural Burmese, but keep hero names, "
        "tier/collab names and rank names in English.\n"
        "- Include the account facts (rank, skins owned, collection points, price).\n"
        "- If Epic recall effects are listed, include them (call them Epic Recall).\n"
        "- Add a few relevant emojis and end with a short Burmese call-to-action to "
        "inbox/message.\n"
        "- Do NOT invent skins or facts that are not listed. Output ONLY the post "
        "text, no preamble, no explanation of your steps.\n\n"
        + "\n\n".join(sections) + "\n"
    )


# Free-tier flash models sometimes answer "high demand" (HTTP 503) or time out.
# These are temporary, so we retry a few times before giving up.
GEMINI_RETRIES = 3
GEMINI_BACKOFF = 1.5  # seconds, grows each try


def _call_gemini_once(prompt: str, key: str) -> str:
    """One Gemini REST call. Returns the text, or raises on any error."""
    url = GEMINI_URL.format(model=GEMINI_MODEL) + f"?key={key}"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.9, "maxOutputTokens": 800},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    # Dig the text out of Gemini's response shape.
    candidates = data.get("candidates") or []
    if not candidates:
        raise ValueError("Gemini returned no candidates")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise ValueError("Gemini returned empty text")
    return text


def _generate_gemini(prompt: str, key: str) -> str:
    """Call Gemini, retrying temporary failures (busy model / timeout)."""
    last_exc: Optional[Exception] = None
    for attempt in range(GEMINI_RETRIES):
        try:
            return _call_gemini_once(prompt, key)
        except urllib.error.HTTPError as exc:
            # 503 = model busy, 429 = rate limited: worth retrying. 404/400/403
            # (bad model name / bad key) won't fix themselves — stop now.
            last_exc = exc
            if exc.code not in (503, 429, 500):
                raise
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            last_exc = exc  # network hiccup / timeout / empty — retry
        if attempt < GEMINI_RETRIES - 1:
            time.sleep(GEMINI_BACKOFF * (attempt + 1))
    raise last_exc if last_exc else RuntimeError("Gemini call failed")


# ----------------------------------------------------------------------------
# Public entry point
# ----------------------------------------------------------------------------
def _with_contact(content: str, contact: Optional[str]) -> str:
    """Append the seller's contact line as the LAST line of the post, so buyers
    always know who to message. Added deterministically (not left to the AI) so
    it is always present and correct. No-op when there is nothing to show."""
    line = (contact or "").strip()
    if not line:
        return content
    return content.rstrip() + "\n\n" + line


def generate_listing(
    account, skins: List, recall: List, contact: Optional[str] = None
) -> Tuple[str, str]:
    """
    Write a Burmese sales post for one account.

    `contact` (optional) is appended as the final line — the seller's own
    Telegram @username and bot, so buyers know who to contact.

    Returns (content, source) where source is:
      - "gemini"   : written by the real LLM
      - "template" : written by the built-in Burmese template (no key, or the
                     Gemini call failed)
    """
    f = _facts(account, skins, recall)
    key = _api_key()
    if key:
        try:
            text = _generate_gemini(_build_prompt(f), key)
            return _with_contact(text, contact), "gemini"
        except Exception:
            # Any problem (bad key, wrong model name, no internet, rate limit) —
            # quietly fall back to the template so the seller still gets a post.
            pass
    return _with_contact(_template_my(f), contact), "template"
