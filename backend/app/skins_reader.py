"""
skins_reader.py
---------------
Phase 6 — read the skins an account owns from a Collection screenshot.

The idea (no image recognition needed):
  - The game prints the SKIN NAME (green) with the HERO NAME right below it.
  - Hero names are a known, finite list, so we use them as "anchors".
  - For each hero we find on the screen, the skin is the text just ABOVE it.
  - A small list of badge words (Epic, Collector, Luckybox…) gives the rarity.

So the flow is: OCR the screenshot -> find heroes -> pair each with the skin
above it -> (best effort) read the rarity badge -> return the list. The seller
then reviews and saves.
"""

import re
import difflib
from functools import lru_cache
from pathlib import Path
from typing import List, Dict, Optional

from . import ocr, catalog

DATA_DIR = Path(__file__).resolve().parent / "data"

# How close (in pixels) a skin name must sit above its hero to be paired.
MAX_VERTICAL_GAP = 140   # skin name is just above the hero name
MIN_VERTICAL_GAP = 4
X_TOLERANCE = 170        # same card column (cards are ~560px wide)

# An anniversary token printed as part of a badge, e.g. '10th', '5th'.
_ANNIV_RE = re.compile(r"^\d{1,2}(st|nd|rd|th)$", re.IGNORECASE)

# A skin is OWNED only when its hero name is BRIGHT. Not-owned skins show a
# greyed-out (dim) hero name. Bright hero names measure ~200+, grey ones ~120.
OWNED_BRIGHTNESS = 160

# UI words that are NOT skins (the hero anchor already filters most of these).
UI_STOPWORDS = {
    "collectible", "gallery", "owned", "showcase", "skins", "chromaticskins",
    "chromatic", "collection", "collectiona", "inmatch", "nonmatch",
    "achievements", "themlabel", "recalleffect", "eliminationeffect",
    "sacredstatue", "notification", "spawneffect", "traileffect", "battle",
}


def _norm(text: str) -> str:
    """Lowercase and keep only letters/numbers, so matching is forgiving."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


@lru_cache(maxsize=1)
def _load_set(filename: str) -> Dict[str, str]:
    """Load a data file into {normalized -> original name}."""
    out: Dict[str, str] = {}
    path = DATA_DIR / filename
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out[_norm(line)] = line
    return out


def load_heroes() -> Dict[str, str]:
    return _load_set("heroes.txt")


def load_badges() -> Dict[str, str]:
    return _load_set("skin_badges.txt")


# How close a garbled badge must be to a known one to count (0..1). OCR mangles
# collab banners ('STREETFIGHTER' -> 'SYREETEIGHTER' ~0.85), while skin names
# score <=0.5 against every badge, so 0.7 separates them cleanly.
BADGE_FUZZY_CUTOFF = 0.70


def _fuzzy_badge(key: str, badges: Dict[str, str], badge_norms: List[str]) -> Optional[str]:
    """Return the clean badge label for an OCR word, allowing for OCR garble.
    Exact match first, then a close fuzzy match. None if it is not a badge."""
    if not key:
        return None
    if key in badges:
        return badges[key]
    m = difflib.get_close_matches(key, badge_norms, n=1, cutoff=BADGE_FUZZY_CUTOFF)
    return badges[m[0]] if m else None


def read_skins(image_path: str) -> List[Dict]:
    """
    Read the (skin_name, hero_name, rarity) list from one collection screenshot.

    Returns a list of dicts like:
        {"skin_name": "Doom Duelist", "hero_name": "Karina", "rarity": "Collector"}
    Rarity may be None if no badge was read near the skin.
    """
    # Anchor heroes = the hero list PLUS any hero that appears in the catalog.
    heroes = dict(load_heroes())
    heroes.update(catalog.heroes_from_catalog())
    badges = load_badges()
    badge_norms = list(badges.keys())
    items = ocr.read_text_items(image_path, with_brightness=True)

    # Tag each OCR item.
    for it in items:
        key = _norm(it["text"])
        it["key"] = key
        it["is_hero"] = key in heroes
        it["is_badge"] = key in badges
        it["is_ui"] = key in UI_STOPWORDS or key.isdigit() or key == ""

    results: List[Dict] = []
    seen = set()

    for hero in items:
        if not hero["is_hero"]:
            continue

        # Only OWNED skins: the hero name must be bright. A greyed-out (dim)
        # hero name means this account does NOT own the skin, so skip it.
        if hero.get("bright", 999) < OWNED_BRIGHTNESS:
            continue

        # Find the skin name: the nearest text ABOVE this hero, same column,
        # that is not itself a hero / badge / UI word.
        skin = _nearest_above(
            items, hero,
            reject=lambda it: it["is_hero"] or it["is_badge"] or it["is_ui"],
        )
        if skin is None:
            continue

        # Read the badge banner at the TOP of the card. The badge is the exact
        # tier/collab printed there, and is often TWO stacked lines, e.g.
        # "COLLECTOR" over "TITANS", or "COLLECTOR" over "10th". The skin name is
        # at the bottom, so the badge can be most of a card height above it —
        # collect every badge-like line in this card's column, above the name.
        # OCR often garbles collab banners ("STREETFIGHTER" -> "SYREETEIGHTER"),
        # so we fuzzy-match each line to the known badges, and also keep an
        # anniversary token like "10th". Non-badge garble is ignored.
        cands = []  # (cy, label)
        for it in items:
            if it["is_hero"] or it["is_ui"]:
                continue
            gap = skin["cy"] - it["cy"]                        # positive => above
            if gap < MIN_VERTICAL_GAP or gap > 480:
                continue
            if abs(it["cx"] - skin["cx"]) > X_TOLERANCE:       # same card column
                continue
            lab = _fuzzy_badge(it["key"], badges, badge_norms)
            if not lab and _ANNIV_RE.match((it["text"] or "").strip()):
                lab = (it["text"] or "").strip()
            if lab:
                cands.append((it["cy"], lab))
        cands.sort(key=lambda c: c[0])                         # top line first
        parts, bseen = [], set()
        for _, lab in cands:
            k = _norm(lab)
            if k and k not in bseen:
                bseen.add(k)
                parts.append(lab)
        rarity = " ".join(parts) or None

        skin_name = skin["text"].strip()
        hero_name = heroes[hero["key"]]

        # The badge read off the card IS the tier/collab, and the ONLY source for
        # it. The catalog is used ONLY to fix OCR spelling of the skin NAME —
        # never to supply a tier. If no badge could be read, rarity stays blank
        # so the seller verifies it; we never guess a tier from the catalog.
        match = catalog.match_skin(skin_name, hero_name)
        if match:
            skin_name = match["skin_name"]          # correct the NAME only

        dedupe_key = (_norm(skin_name), hero["key"])
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)

        results.append(
            {"skin_name": skin_name, "hero_name": hero_name, "rarity": rarity}
        )

    return results


def _nearest_above(items, anchor, reject, max_gap: int = MAX_VERTICAL_GAP) -> Optional[Dict]:
    """Find the closest item sitting just above `anchor` in the same column."""
    best = None
    best_gap = None
    for it in items:
        if it is anchor:
            continue
        gap = anchor["cy"] - it["cy"]           # positive => it is above
        if gap < MIN_VERTICAL_GAP or gap > max_gap:
            continue
        if abs(it["cx"] - anchor["cx"]) > X_TOLERANCE:
            continue
        if reject(it):
            continue
        if best_gap is None or gap < best_gap:
            best_gap = gap
            best = it
    return best
