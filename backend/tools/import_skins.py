"""
import_skins.py
---------------
Phase 6, step 6.1 / 6.8 — BATCH add many skins to the library at once.

What it does, in simple words:
  - Reads the list of skins from  skin_dataset/skins.csv
  - For each skin, looks for a matching picture in  skin_dataset/images/
  - Makes the picture's AI fingerprint and saves it to the database
  - Skips skins already in the library, so you can run it again any time

Run it from the backend folder:
    .venv\\Scripts\\python.exe tools\\import_skins.py
Preview without changing anything:
    .venv\\Scripts\\python.exe tools\\import_skins.py --dry-run
"""

import sys
import csv
import re
import uuid
import shutil
import argparse
from pathlib import Path

# Make the "app" package importable (this file lives in backend/tools/).
BACKEND = Path(__file__).resolve().parents[1]
PROJECT = BACKEND.parent
sys.path.insert(0, str(BACKEND))

from sqlalchemy import text            # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app import vision                 # noqa: E402

DATASET = PROJECT / "skin_dataset"
IMAGES = DATASET / "images"
UPLOADS = PROJECT / "uploads"
DEFAULT_CSV = DATASET / "skins.csv"
EXTS = [".png", ".jpg", ".jpeg", ".webp"]


def normalize(name: str) -> str:
    """Turn 'Cyber Ops!' into 'cyberops' so matching is forgiving."""
    return re.sub(r"[^a-z0-9]", "", name.lower())


def find_image(skin_name: str):
    """Find a picture in images/ whose name matches the skin name."""
    target = normalize(skin_name)
    for p in IMAGES.glob("*"):
        if p.suffix.lower() in EXTS and normalize(p.stem) == target:
            return p
    return None


def main():
    parser = argparse.ArgumentParser(description="Batch-add skins to the library.")
    parser.add_argument("--csv", default=str(DEFAULT_CSV), help="Path to the skins list.")
    parser.add_argument("--dry-run", action="store_true", help="Preview only; change nothing.")
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"Could not find the list: {csv_path}")
        return

    UPLOADS.mkdir(parents=True, exist_ok=True)
    db = SessionLocal()
    try:
        existing = {
            r[0] for r in db.execute(text("SELECT skin_name FROM skin_library")).fetchall()
        }

        added = already = waiting = 0
        # utf-8-sig also handles files saved by Excel (which add a hidden BOM).
        with open(csv_path, newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                name = (row.get("skin_name") or "").strip()
                if not name or name.startswith("#"):
                    continue
                hero = (row.get("hero_name") or "").strip() or None
                rarity = (row.get("rarity") or "").strip() or None

                if name in existing:
                    already += 1
                    print(f"  already in library:  {name}")
                    continue

                image_path = find_image(name)
                if image_path is None:
                    waiting += 1
                    print(f"  waiting for image:   {name}   (save it as images/{name}.png)")
                    continue

                if args.dry_run:
                    print(f"  WOULD ADD:           {name}  <-  {image_path.name}")
                    added += 1
                    continue

                # Copy the picture into uploads/ (same place web uploads go).
                dest_name = f"{uuid.uuid4().hex}{image_path.suffix.lower()}"
                shutil.copy(image_path, UPLOADS / dest_name)

                vector = vision.embed_image(str(UPLOADS / dest_name))
                db.execute(
                    text(
                        "INSERT INTO skin_library (skin_name, hero_name, rarity, file_path, embedding) "
                        "VALUES (:n, :h, :r, :f, CAST(:e AS vector))"
                    ),
                    {
                        "n": name,
                        "h": hero,
                        "r": rarity,
                        "f": f"/uploads/{dest_name}",
                        "e": vision.to_pgvector(vector),
                    },
                )
                db.commit()
                existing.add(name)
                added += 1
                print(f"  added:               {name}")

        verb = "would add" if args.dry_run else "added"
        print(
            f"\nDone. {verb}={added}, already-in-library={already}, "
            f"waiting-for-image={waiting}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
