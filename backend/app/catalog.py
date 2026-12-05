"""
catalog.py
----------
Phase 6 — the master catalog (text lists of all skins and recall effects).

What it's for:
  - When OCR reads a skin name, we match it here to get the EXACT name + rarity
    (fixes small spelling mistakes).
  - It tells us the TOTAL number of skins / effects (for "owns X of Y").

Everything is plain text in the data/ folder, so growing the catalog means just
adding rows — no code change and no retraining.
"""

import csv
import re
import difflib
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

DATA_DIR = Path(__file__).resolve().parent / "data"
SKINS_CSV = DATA_DIR / "skins_catalog.csv"
RECALL_CSV = DATA_DIR / "recall_effects.csv"
# Second, independent skin source: parsed from the reference PDF
# (scripts/ingest_reference_pdf.py). Columns: hero, skin, tag — where `tag` is a
# single tier OR collaboration/event label (e.g. 'Collector', 'KOF', 'Zenith').
# Used only as a FALLBACK when the OCR badge was unclear and the main CSV did not
# know the skin either.
REFERENCE_CSV = DATA_DIR / "skins_reference.csv"

# How close an OCR name must be to a catalog name to count as a match (0..1).
MATCH_CUTOFF = 0.84


def _norm(text: str) -> str:
    """Lowercase, keep only letters/numbers, so matching is forgiving."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _canon_tier(skin_tier: str) -> Optional[str]:
    """
    Reduce the catalog's verbose tier label to the canonical tier word.
    The catalog writes tiers like 'Supreme (Legend)', 'Deluxe (Epic)',
    'Exquisite (Collector)', 'Common (Basic)', 'Exceptional (Special)'. We keep
    the word in the brackets when present ('Legend', 'Epic', 'Collector',
    'Special', ...), otherwise the label itself ('Grand', 'Lucky Box').
    """
    s = (skin_tier or "").strip()
    if not s:
        return None
    m = re.search(r"\(([^)]+)\)", s)
    return (m.group(1).strip() if m else s) or None


def _clean_series(value: str) -> Optional[str]:
    """The collaboration/event column uses the literal 'None' for 'no collab'."""
    s = (value or "").strip()
    if not s or s.lower() == "none":
        return None
    return s


def _strip_variant(name: str) -> str:
    """
    Remove the in-game variant/outfit suffix the collection screen adds, so an
    OCR-read name like 'Guile (Outfit 2)' or 'Ryu (Elite)' still matches the
    catalog's 'Guile' / 'Ryu'. Collab/outfit skins share the base skin name.
    """
    s = re.sub(r"\(.*?\)", " ", name or "")          # drop "(Outfit 2)", "(Elite)"
    s = re.sub(r"\s*-\s*(outfit|skin)\s*\d*$", " ", s, flags=re.IGNORECASE)
    return s.strip()


def _read_csv(path: Path) -> List[dict]:
    if not path.exists():
        return []
    rows = []
    # utf-8-sig handles files saved by Excel (hidden BOM).
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows.append({k: (v.strip() if isinstance(v, str) else v) for k, v in row.items()})
    return rows


@lru_cache(maxsize=1)
def load_skins() -> List[dict]:
    """
    All catalog skins: [{skin_name, hero, rarity, series, norm}].

    The CSV columns are:
      hero_name, skin_name, skin_tier, skin_collaboration_event_name
    We normalise the verbose tier ('Supreme (Legend)' -> 'Legend') and drop the
    literal 'None' from the collaboration/event column.
    """
    out = []
    for r in _read_csv(SKINS_CSV):
        name = (r.get("skin_name") or "").strip()
        if not name or name.startswith("#"):
            continue
        out.append(
            {
                "skin_name": name,
                "hero": (r.get("hero_name") or "").strip() or None,
                "rarity": _canon_tier(r.get("skin_tier")),
                # collab/event line, e.g. 'MLBB x The King of Fighters (KOF)',
                # 'Soul Vessels', 'Neobeasts', 'Zenith' (None when absent).
                "series": _clean_series(r.get("skin_collaboration_event_name")),
                "norm": _norm(name),
            }
        )
    return out


@lru_cache(maxsize=1)
def load_recall() -> List[dict]:
    """All catalog recall effects: [{effect_name, tier, image, source_url, norm}]."""
    out = []
    for r in _read_csv(RECALL_CSV):
        name = r.get("effect_name") or ""
        if not name or name.startswith("#"):
            continue
        out.append(
            {
                "effect_name": name,
                "tier": r.get("tier") or None,
                "image": r.get("image") or None,       # file name under /recall-images/
                "source_url": r.get("source_url") or None,
                "norm": _norm(name),
            }
        )
    return out


def heroes_from_catalog() -> Dict[str, str]:
    """{normalized hero -> hero name} for every hero that appears in the skins list."""
    out = {}
    for s in load_skins():
        if s["hero"]:
            out[_norm(s["hero"])] = s["hero"]
    return out


def match_skin(name: str, hero: Optional[str] = None) -> Optional[dict]:
    """
    Find the catalog skin that best matches an OCR-read name.
    If `hero` is given, we only look at that hero's skins (safer).
    Returns the catalog row, or None if nothing is close enough.
    """
    skins = load_skins()
    if not skins:
        return None
    pool = skins
    if hero is not None:
        same_hero = [s for s in skins if _norm(s["hero"] or "") == _norm(hero)]
        if same_hero:
            pool = same_hero

    by_norm = {s["norm"]: s for s in pool}
    target = _norm(_strip_variant(name))
    best = difflib.get_close_matches(target, list(by_norm.keys()), n=1, cutoff=MATCH_CUTOFF)
    return by_norm[best[0]] if best else None


@lru_cache(maxsize=1)
def load_reference() -> List[dict]:
    """The PDF-derived reference: [{skin_name, hero, tag, norm}]. `tag` is one
    tier OR collaboration/event label (e.g. 'Collector', 'KOF', 'Zenith')."""
    out = []
    for r in _read_csv(REFERENCE_CSV):
        name = (r.get("skin") or "").strip()
        if not name or name.startswith("#"):
            continue
        out.append(
            {
                "skin_name": name,
                "hero": (r.get("hero") or "").strip() or None,
                "tag": (r.get("tag") or "").strip() or None,
                "norm": _norm(name),
            }
        )
    return out


def match_reference(name: str, hero: Optional[str] = None) -> Optional[dict]:
    """Best match for an OCR-read name in the PDF reference (fallback source).
    If `hero` is given, we only look at that hero's skins. Returns the row
    ({skin_name, hero, tag, ...}) or None."""
    ref = load_reference()
    if not ref:
        return None
    pool = ref
    if hero is not None:
        same_hero = [s for s in ref if _norm(s["hero"] or "") == _norm(hero)]
        if same_hero:
            pool = same_hero
    by_norm = {s["norm"]: s for s in pool}
    target = _norm(_strip_variant(name))
    best = difflib.get_close_matches(target, list(by_norm.keys()), n=1, cutoff=MATCH_CUTOFF)
    return by_norm[best[0]] if best else None


def match_recall(name: str) -> Optional[dict]:
    """Find the catalog recall effect that best matches an OCR-read name."""
    effects = load_recall()
    if not effects:
        return None
    by_norm = {e["norm"]: e for e in effects}
    target = _norm(_strip_variant(name))
    best = difflib.get_close_matches(target, list(by_norm.keys()), n=1, cutoff=MATCH_CUTOFF)
    return by_norm[best[0]] if best else None


def stats() -> dict:
    """How many skins / effects / heroes the catalog knows about."""
    skins = load_skins()
    heroes = {_norm(s["hero"]) for s in skins if s["hero"]}
    return {
        "skins": len(skins),
        "recall_effects": len(load_recall()),
        "heroes": len(heroes),
    }
