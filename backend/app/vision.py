"""
vision.py
---------
Phase 6 — Skin Recognition (the "eye").

What this file does, in simple words:
  - It loads an AI model called CLIP (ViT-B-32).
  - You give it an image, and it returns a list of 512 numbers.
  - This list is the image's "fingerprint" (also called a vector / embedding).
  - Two pictures that look alike get fingerprints that are close together.

We do NOT train anything. CLIP already knows how to "see".
We just use it to turn a picture into numbers, then pgvector finds
the closest known skin.
"""

from functools import lru_cache
from typing import List

# CLIP ViT-B-32 returns 512 numbers. Our database column is vector(512),
# so the two match exactly.
EMBEDDING_SIZE = 512


@lru_cache(maxsize=1)
def _get_model():
    """
    Load the CLIP model ONCE and reuse it (loading is slow the first time,
    and the first ever run also downloads the model).
    """
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("clip-ViT-B-32")


def embed_image(image_path: str) -> List[float]:
    """
    Turn one image into its 512-number fingerprint.

    We normalize the fingerprint (make its length = 1). This lets us use
    "cosine distance" in the database, where closer = more similar.
    """
    from PIL import Image

    model = _get_model()
    img = Image.open(image_path).convert("RGB")
    vector = model.encode(img, normalize_embeddings=True)
    return [float(x) for x in vector]


def to_pgvector(vector: List[float]) -> str:
    """
    Turn a Python list of numbers into the text form pgvector expects,
    e.g. [0.1, 0.2, 0.3] -> "[0.1,0.2,0.3]".
    """
    return "[" + ",".join(str(x) for x in vector) + "]"
