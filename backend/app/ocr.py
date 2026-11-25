"""
ocr.py
------
Phase 5 — OCR (reading text from a screenshot).

What this file does, in simple words:
  1. It looks at an uploaded screenshot.
  2. It reads ALL the text it can find (this is "OCR").
  3. It tries to guess three useful things:
        - the account LEVEL      (a number)
        - the RANK               (e.g. Mythic, Legend)
        - the COLLECTION POINTS  (a number)
  4. It returns those guesses, PLUS the raw text it read,
     so the seller can check and fix any mistakes (step 5.6).

We use RapidOCR. It needs NO separate install (no Tesseract),
and it runs fully offline on this computer.
"""

import re
from functools import lru_cache
from typing import Optional, List, Dict

# The ranks used in Mobile Legends, from lowest to highest.
# We match the screenshot text against these words.
KNOWN_RANKS = [
    "Warrior",
    "Elite",
    "Master",
    "Grandmaster",
    "Epic",
    "Legend",
    "Mythic",
    "Mythical Honor",
    "Mythical Glory",
    "Mythical Immortal",
]


@lru_cache(maxsize=1)
def _get_engine():
    """
    Load the OCR engine ONCE and reuse it (loading is slow).
    lru_cache makes sure we only build it the first time.
    """
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def read_text_lines(image_path: str) -> List[str]:
    """Read every line of text found in the image."""
    engine = _get_engine()
    result, _ = engine(image_path)
    if not result:
        return []
    # Each item looks like: [box_points, text, confidence_score]
    return [item[1] for item in result if len(item) >= 2 and item[1]]


def read_text_items(image_path: str, with_brightness: bool = False) -> List[dict]:
    """
    Read text WITH its position on the screen.

    Returns a list of {"text", "cx", "cy", "x0","y0","x1","y1"}. Position lets
    us pair a skin name with the hero printed just below it.

    If with_brightness=True, each item also gets "bright": how bright the text
    is (0-255). Owned items on the collection screens have BRIGHT text; not-owned
    (greyed-out) items are much dimmer. We use this to keep only owned items.
    """
    engine = _get_engine()
    result, _ = engine(image_path)
    if not result:
        return []
    items = []
    for entry in result:
        if len(entry) < 2 or not entry[1]:
            continue
        box, text = entry[0], entry[1]
        xs = [float(p[0]) for p in box]
        ys = [float(p[1]) for p in box]
        items.append(
            {
                "text": text,
                "cx": sum(xs) / len(xs),
                "cy": sum(ys) / len(ys),
                "x0": min(xs),
                "y0": min(ys),
                "x1": max(xs),
                "y1": max(ys),
            }
        )

    if with_brightness:
        import numpy as np
        from PIL import Image

        arr = np.asarray(Image.open(image_path).convert("RGB")).astype(np.int32)
        h, w = arr.shape[:2]
        for it in items:
            x0, y0 = max(0, int(it["x0"])), max(0, int(it["y0"]))
            x1, y1 = min(w, int(it["x1"]) + 1), min(h, int(it["y1"]) + 1)
            crop = arr[y0:y1, x0:x1, :]
            # The text strokes are the brightest pixels; use a high percentile.
            it["bright"] = (
                float(np.percentile(crop.max(axis=2), 92)) if crop.size else 0.0
            )

    return items


def _find_rank(full_text: str) -> Optional[str]:
    """Find a rank name inside the text (longest match wins)."""
    text_low = full_text.lower()
    found = None
    # Check longer names first so "Mythical Glory" beats "Mythic".
    for rank in sorted(KNOWN_RANKS, key=len, reverse=True):
        if rank.lower() in text_low:
            found = rank
            break
    return found


def _find_level(lines: List[str], full_text: str) -> Optional[int]:
    """Find the account level, e.g. 'Lv.72' or 'Level 72'."""
    # Pattern: the word level / lv, then a number.
    m = re.search(r"(?:level|lv)\s*[.:]?\s*(\d{1,3})", full_text, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None


def _find_collection_points(lines: List[str], full_text: str) -> Optional[int]:
    """
    Find collection points. We look for the word 'collection' (or 'points')
    and grab the number that appears near it.
    """
    for i, line in enumerate(lines):
        if "collection" in line.lower() or "points" in line.lower():
            # Try a number on the SAME line first.
            m = re.search(r"(\d{1,5})", line)
            if m:
                return int(m.group(1))
            # Otherwise try the NEXT line (number often sits below the label).
            if i + 1 < len(lines):
                m2 = re.search(r"(\d{1,5})", lines[i + 1])
                if m2:
                    return int(m2.group(1))
    return None


# Words that sit next to the "highest / peak rank" value on a profile screen.
HIGHEST_RANK_KEYWORDS = ("peak", "highest", "best", "max rank", "record", "top rank")


def _find_highest_rank(lines: List[str]) -> Optional[str]:
    """
    Best-effort: find the highest/peak rank. We look for a keyword like
    'Peak' or 'Highest' and take the rank name on that line or just after it.
    Returns None if not found (then the seller fills it in).
    """
    for i, line in enumerate(lines):
        low = line.lower()
        if any(k in low for k in HIGHEST_RANK_KEYWORDS):
            for j in range(i, min(i + 3, len(lines))):
                rank = _find_rank(lines[j])
                if rank:
                    return rank
    return None


def extract_account_fields(image_path: str) -> Dict:
    """
    Main function: read the screenshot and return our best guesses.

    Returns a dictionary like:
      {
        "level": 72,
        "rank": "Mythic",
        "highest_rank": "Mythical Glory",
        "collection_points": 345,
        "raw_text": "all text we read...",
        "lines": ["line1", "line2", ...]
      }
    Any field we could not find is None, so the seller can fill it in.
    """
    lines = read_text_lines(image_path)
    full_text = " ".join(lines)

    return {
        "level": _find_level(lines, full_text),
        "rank": _find_rank(full_text),
        "highest_rank": _find_highest_rank(lines),
        "collection_points": _find_collection_points(lines, full_text),
        "raw_text": full_text,
        "lines": lines,
    }
