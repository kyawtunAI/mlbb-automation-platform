"""
import_skins.py
---------------
Phase 6, step 6.1 / 6.8 — BATCH add many skins to the library at once.

How it works, in simple words:
  - It looks at every picture in  skin_dataset/images/
  - The PICTURE'S FILE NAME is the skin's name
        e.g.  images/Cyber Ops.png   ->   skin "Cyber Ops"
  - It makes each picture's AI fingerprint and saves it to the database
  - Skins already in the library are skipped (so you can run it again safely)

The list file  skin_dataset/skins.csv  is OPTIONAL. If a skin's name is in it,
we also save its hero and rarity. If it is not, we still add the skin using the
file name — you just won't have the hero/rarity filled in.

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


def load_csv(csv_path: Path) -> dict:
    """
    Read the OPTIONAL skins list. Returns a lookup:
       normalized skin name -> {skin_name, hero, rarity}
    If the file is missing, we just return an empty lookup.
    """
    rows = {}
    if not csv_path.exists():
        return rows
    # utf-8-sig also handles files saved by Excel (which add a hidden BOM).
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            name = (row.get("skin_name") or "").strip()
            if not name or name.startswith("#"):
                continue
            rows[normalize(name)] = {
                "skin_name": name,
                "hero": (row.get("hero_name") or "").strip() or None,
                "rarity": (row.get("rarity") or "").strip() or None,
            }
    return rows


def main():
    parser = argparse.ArgumentParser(description="Batch-add skins to the library.")
    parser.add_argument("--csv", default=str(DEFAULT_CSV), help="Optional skins list.")
    parser.add_argument("--dry-run", action="store_true", help="Preview only; change nothing.")
    args = parser.parse_args()

    if not IMAGES.exists():
        print(f"Could not find the images folder: {IMAGES}")
        return

    csv_rows = load_csv(Path(args.csv))
    UPLOADS.mkdir(parents=True, exist_ok=True)

    db = SessionLocal()
    try:
        existing = {
            r[0] for r in db.execute(text("SELECT skin_name FROM skin_library")).fetchall()
        }

        images = sorted(p for p in IMAGES.glob("*") if p.suffix.lower() in EXTS)
        if not images:
            print("No pictures found in skin_dataset/images/ yet.")
            print("Save a skin picture there, named after the skin (e.g. 'Cyber Ops.png').")
            return

        added = already = 0
        seen = set()
        for img in images:
            key = normalize(img.stem)
            seen.add(key)
            info = csv_rows.get(key)
            # The FILE NAME is the skin name (CSV only adds hero/rarity).
            skin_name = info["skin_name"] if info else img.stem.strip()
            hero = info["hero"] if info else None
            rarity = info["rarity"] if info else None

            if skin_name in existing:
                already += 1
                print(f"  already in library:  {skin_name}")
                continue

            if args.dry_run:
                extra = f"  ({hero or '?'} / {rarity or '?'})" if info else ""
                print(f"  WOULD ADD:           {skin_name}{extra}  <-  {img.name}")
                added += 1
                continue

            dest_name = f"{uuid.uuid4().hex}{img.suffix.lower()}"
            shutil.copy(img, UPLOADS / dest_name)
            vector = vision.embed_image(str(UPLOADS / dest_name))
            db.execute(
                text(
                    "INSERT INTO skin_library (skin_name, hero_name, rarity, file_path, embedding) "
                    "VALUES (:n, :h, :r, :f, CAST(:e AS vector))"
                ),
                {
                    "n": skin_name,
                    "h": hero,
                    "r": rarity,
                    "f": f"/uploads/{dest_name}",
                    "e": vision.to_pgvector(vector),
                },
            )
            db.commit()
            existing.add(skin_name)
            added += 1
            print(f"  added:               {skin_name}")

        # Friendly reminder: skins listed in the CSV that still have no picture.
        waiting = [
            info["skin_name"]
            for key, info in csv_rows.items()
            if key not in seen and info["skin_name"] not in existing
        ]
        for name in waiting:
            print(f"  waiting for image:   {name}   (save it as images/{name}.png)")

        verb = "would add" if args.dry_run else "added"
        print(
            f"\nDone. {verb}={added}, already-in-library={already}, "
            f"waiting-for-image={len(waiting)}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
