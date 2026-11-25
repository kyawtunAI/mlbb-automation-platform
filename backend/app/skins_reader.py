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
from functools import lru_cache
from pathlib import Path
from typing import List, Dict, Optional

from . import ocr, catalog

DATA_DIR = Path(__file__).resolve().parent / "data"

# How close (in pixels) a skin name must sit above its hero to be paired.
MAX_VERTICAL_GAP = 140   # skin name is just above the hero name
MIN_VERTICAL_GAP = 4
X_TOLERANCE = 170        # same card column (cards are ~560px wide)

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

        # Find the rarity badge for this card. The badge sits at the TOP of the
        # card and the skin name at the BOTTOM, so it can be most of a card
        # height above the name — search a wider window, same column.
        badge = _nearest_above(
            items, skin,
            reject=lambda it: not it["is_badge"],
            max_gap=480,
        )
        rarity = badges[badge["key"]] if badge else None

        skin_name = skin["text"].strip()
        hero_name = heroes[hero["key"]]

        # If the catalog knows this skin, use its EXACT name + rarity
        # (fixes small OCR spelling mistakes). Otherwise keep what we read.
        match = catalog.match_skin(skin_name, hero_name)
        if match:
            skin_name = match["skin_name"]
            rarity = match["rarity"] or rarity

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
