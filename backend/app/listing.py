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
import json
import time
import urllib.request
import urllib.error
from typing import List, Optional, Tuple, Dict

# Gemini settings (all optional — read from .env / environment).
#   GEMINI_API_KEY : your free key from https://aistudio.google.com/apikey
#   GEMINI_MODEL   : which model to use (names change over time; override here)
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

# How many skins / recall effects to name in the post (keep it readable).
MAX_SKINS_IN_POST = 8
MAX_RECALL_IN_POST = 6


def _api_key() -> Optional[str]:
    """Read the Gemini key fresh each call (so adding it to .env needs no restart
    of this module's import, just the normal process env)."""
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    return key.strip() if key else None


def _facts(account, skins: List, recall: List) -> Dict:
    """Pull the useful facts out of the account + its skins + recall effects."""
    skin_names = [s.skin_name for s in skins if getattr(s, "skin_name", None)]
    recall_names = [r.effect_name for r in recall if getattr(r, "effect_name", None)]
    price = None
    if getattr(account, "price", None) is not None:
        # Show a clean integer when the price has no decimals (e.g. 200000).
        p = account.price
        price = f"{int(p):,}" if p == int(p) else f"{p:,}"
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
        "skins": skin_names,
        "recall": recall_names,
    }


# ----------------------------------------------------------------------------
# Built-in Burmese template (used when there is no Gemini key, or Gemini fails)
# ----------------------------------------------------------------------------
def _template_my(f: Dict) -> str:
    """Assemble a tidy Burmese sales post from the facts. Only includes a line
    when we actually have that piece of data."""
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

    if f["skins"]:
        shown = f["skins"][:MAX_SKINS_IN_POST]
        lines.append("")
        lines.append("✨ ပါဝင်တဲ့ Skins အချို့ —")
        lines += [f"• {name}" for name in shown]
        if len(f["skins"]) > MAX_SKINS_IN_POST:
            lines.append(f"• …နှင့် အခြား {len(f['skins']) - MAX_SKINS_IN_POST} ခု")

    if f["recall"]:
        shown = f["recall"][:MAX_RECALL_IN_POST]
        lines.append("")
        lines.append("🌀 Recall Effects —")
        lines += [f"• {name}" for name in shown]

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
    """Write the instructions we send to Gemini. We give it ONLY the facts and
    ask for a natural Burmese sales post."""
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
    if f["skins"]:
        facts.append("Notable skins: " + ", ".join(f["skins"][:MAX_SKINS_IN_POST]))
    if f["recall"]:
        facts.append("Recall effects: " + ", ".join(f["recall"][:MAX_RECALL_IN_POST]))
    if f["price"]:
        facts.append(f"Price: {f['price']} {f['currency']}")

    facts_block = "\n".join(f"- {x}" for x in facts) or "- (no details provided)"

    return (
        "You are writing a short, friendly sales post in Burmese (Myanmar "
        "language) for a Mobile Legends: Bang Bang (MLBB) game account.\n\n"
        "Rules:\n"
        "- Use ONLY the facts below. Do NOT invent anything.\n"
        "- Keep MLBB skin names, hero names, and rank names in English.\n"
        "- Write all the sales/marketing wording in natural Burmese.\n"
        "- Add a few relevant emojis.\n"
        "- Keep it concise, like a social-media post (not an essay).\n"
        "- End with a short Burmese call-to-action to message/inbox.\n"
        "- Output ONLY the post text, with no preamble or explanation.\n\n"
        "Facts:\n" + facts_block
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
def generate_listing(account, skins: List, recall: List) -> Tuple[str, str]:
    """
    Write a Burmese sales post for one account.

    Returns (content, source) where source is:
      - "gemini"   : written by the real LLM
      - "template" : written by the built-in Burmese template (no key, or the
                     Gemini call failed)
    """
    f = _facts(account, skins, recall)
    key = _api_key()
    if key:
        try:
            return _generate_gemini(_build_prompt(f), key), "gemini"
        except Exception:
            # Any problem (bad key, wrong model name, no internet, rate limit) —
            # quietly fall back to the template so the seller still gets a post.
            pass
    return _template_my(f), "template"
