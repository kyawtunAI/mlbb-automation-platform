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

# How close an OCR name must be to a catalog name to count as a match (0..1).
MATCH_CUTOFF = 0.84


def _norm(text: str) -> str:
    """Lowercase, keep only letters/numbers, so matching is forgiving."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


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
    """All catalog skins: [{skin_name, hero, rarity, norm}]."""
    out = []
    for r in _read_csv(SKINS_CSV):
        name = r.get("skin_name") or ""
        if not name or name.startswith("#"):
            continue
        out.append(
            {
                "skin_name": name,
                "hero": r.get("hero") or None,
                "rarity": r.get("rarity") or None,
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
    best = difflib.get_close_matches(_norm(name), list(by_norm.keys()), n=1, cutoff=MATCH_CUTOFF)
    return by_norm[best[0]] if best else None


def match_recall(name: str) -> Optional[dict]:
    """Find the catalog recall effect that best matches an OCR-read name."""
    effects = load_recall()
    if not effects:
        return None
    by_norm = {e["norm"]: e for e in effects}
    best = difflib.get_close_matches(_norm(name), list(by_norm.keys()), n=1, cutoff=MATCH_CUTOFF)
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
