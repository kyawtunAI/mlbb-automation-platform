"""
recall_reader.py
----------------
Phase 6 — read the recall effects shown on a Collection > Recall Effect screenshot.

How it works:
  - The screen prints each effect's NAME as text.
  - We OCR all the text, then check the recall CATALOG: an effect "appears" on
    the screen when all the important words of its name are found in the text.
  - We return the matched effects WITH their sample image, so the buyer can SEE
    what each recall looks like (most buyers know the look, not the name).

Tip for the seller: turn on the in-game "Owned" filter first, so only owned
effects show — then everything read is owned. The seller still reviews before saving.
"""

import re
from typing import List, Dict

from . import ocr, catalog


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def read_recall(image_path: str) -> List[Dict]:
    """
    Return the recall effects found on the screenshot:
        [{"effect_name", "tier", "image"}]
    `image` is the file name under /recall-images/ (None if the catalog has none).
    """
    items = ocr.read_text_items(image_path)
    # All text on screen, letters/digits only, so word lookups are forgiving.
    full = _norm(" ".join(it["text"] for it in items))

    found = []
    for e in catalog.load_recall():
        words = [w for w in (_norm(p) for p in e["effect_name"].split()) if len(w) >= 3]
        if words and all(w in full for w in words):
            found.append(
                {
                    "effect_name": e["effect_name"],
                    "tier": e["tier"],
                    "image": e.get("image"),
                }
            )
    return found
