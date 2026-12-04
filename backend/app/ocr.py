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
    """
    Find the account level, e.g. 'Level 72'. We match the full word 'level'
    (not bare 'Lv') so we don't grab things like 'Titan Lv.8'.
    """
    m = re.search(r"\blevel\s*[.:]?\s*(\d{1,3})", full_text, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None


def _find_collection_points(full_text: str) -> Optional[int]:
    """
    Collection points show as 'current/max' with big numbers, e.g.
    '110775/126000'. We take the first number of a 5-6 digit pair (so we don't
    mistake smaller pairs like skin counts '348/1165' for points).
    """
    m = re.search(r"(\d{5,6})\s*/\s*\d{5,6}", full_text)
    return int(m.group(1)) if m else None


def _find_collector_level(lines: List[str]) -> Optional[str]:
    """
    Find the collection tier, e.g. 'Exalted Collector III'. We look for a word
    before 'Collector' (not 'Collection') and count the I/l marks for the level.
    """
    for line in lines:
        if "collection" in line.lower():
            continue
        m = re.search(r"([A-Za-z]+)\s*Collector\s*([IilV]{1,4})?", line)
        if m:
            word = m.group(1).strip()
            n = sum(1 for c in (m.group(2) or "") if c in "Iil")  # I, II, III
            roman = "I" * n if 1 <= n <= 3 else ""
            return f"{word} Collector {roman}".strip()
    return None


def _find_skins_owned(lines: List[str]):
    """
    From the 'Skin Collection' label and its 'owned/total' (e.g. '348/1165').
    Returns (owned, total) or (None, None).
    """
    for i, line in enumerate(lines):
        low = line.lower()
        if "skin" in low and "collection" in low:
            for j in (i, i + 1, i + 2):
                if j < len(lines):
                    m = re.search(r"(\d{1,5})\s*/\s*(\d{1,5})", lines[j])
                    if m:
                        return int(m.group(1)), int(m.group(2))
    return None, None


def _letters_only(text: str) -> str:
    """Lowercase and drop everything but a-z, so 'Current Rank' == 'CurrentRank'."""
    return re.sub(r"[^a-z]", "", text.lower())


def _digits_in(text: str) -> Optional[str]:
    """
    Pull a 1-4 digit number out of a token, fixing common OCR mix-ups first
    (O->0, l/I/|->1). E.g. '★98' -> '98', '1OO' -> '100'.
    """
    t = (
        text.replace("★", "")
        .replace("O", "0")
        .replace("o", "0")
        .replace("l", "1")
        .replace("I", "1")
        .replace("|", "1")
    )
    m = re.search(r"\d{1,4}", t)
    return m.group(0) if m else None


def _number_above_label(items: List[dict], label: dict, max_dx: float = 130, max_dy: float = 180) -> Optional[str]:
    """
    On the profile, the rank number sits directly ABOVE its label (same column).
    Find the closest numeric token that is above `label` and roughly in line
    with it horizontally.
    """
    best, best_dy = None, 1e9
    for it in items:
        if it is label:
            continue
        num = _digits_in(it["text"])
        if not num:
            continue
        dy = label["cy"] - it["cy"]           # positive => the number is above
        if dy <= 0 or dy > max_dy:
            continue
        if abs(it["cx"] - label["cx"]) > max_dx:
            continue
        if dy < best_dy:
            best, best_dy = num, dy
    return best


def _find_ranks(items: List[dict]) -> (Optional[str], Optional[str]):
    """
    Read current + highest rank from a PROFILE screen. The profile shows two
    numbers above the labels 'Current Rank' and 'Highest Rank', plus a rank tier
    (e.g. 'Mythic Medal'). We pair each number with its label and prefix the tier
    so we get e.g. 'Mythic 98' and 'Mythic 100'. Returns (current, highest);
    either is None when its label isn't on this screen (so collection pages,
    which have no such labels, contribute nothing here).
    """
    cur_label = high_label = None
    for it in items:
        n = _letters_only(it["text"])
        if cur_label is None and "currentrank" in n:
            cur_label = it
        if high_label is None and "highestrank" in n:
            high_label = it

    # Rank tier (the word) from anywhere on this same screen.
    full_low = " ".join(it["text"] for it in items).lower()
    tier = next((r for r in sorted(KNOWN_RANKS, key=len, reverse=True) if r.lower() in full_low), None)

    def label_to_rank(label):
        if label is None:
            return None
        num = _number_above_label(items, label)
        if not num:
            return None
        return f"{tier} {num}" if tier else num

    return label_to_rank(cur_label), label_to_rank(high_label)


def extract_account_fields(image_path: str) -> Dict:
    """
    Read ONE screenshot and return our best guesses for the profile / collection
    details. Reads the useful things from the profile and collection screens:
      - collector_level  (e.g. 'Exalted Collector III')
      - collection_points (e.g. 110775)
      - skin_count + total_skins (e.g. 348 / 1165)
      - rank (current rank stars from the profile) ; highest_rank is manual
    Any field we could not find is None, so the seller can fill it in. When the
    seller uploads several screenshots, we merge these across all of them.
    """
    items = read_text_items(image_path)
    lines = [it["text"] for it in items]
    full_text = " ".join(lines)
    skin_owned, skin_total = _find_skins_owned(lines)
    current_rank, highest_rank = _find_ranks(items)

    return {
        "level": _find_level(lines, full_text),
        "rank": current_rank,
        "highest_rank": highest_rank,
        "collector_level": _find_collector_level(lines),
        "collection_points": _find_collection_points(full_text),
        "skin_count": skin_owned,
        "total_skins": skin_total,
        "raw_text": full_text,
        "lines": lines,
    }


def extract_account_fields_many(image_paths: List[str]) -> Dict:
    """
    Read SEVERAL screenshots and merge the details — for each field we keep the
    first screenshot that found it. This lets the seller upload the profile page,
    the collection page, etc. and get everything in one go.
    """
    merged = {
        "level": None, "rank": None, "highest_rank": None,
        "collector_level": None, "collection_points": None,
        "skin_count": None, "total_skins": None,
    }
    all_text = []
    for path in image_paths:
        fields = extract_account_fields(path)
        all_text.append(fields.get("raw_text", ""))
        for key in merged:
            val = fields.get(key)
            if val in (None, ""):
                continue
            # For the collector level, keep the fullest text (e.g. with "III").
            if key == "collector_level":
                if merged[key] is None or len(str(val)) > len(str(merged[key])):
                    merged[key] = val
            elif merged[key] in (None, ""):
                merged[key] = val
    merged["raw_text"] = "\n".join(all_text)
    merged["lines"] = []
    return merged
