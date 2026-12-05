"""
ingest_reference_pdf.py
-----------------------
DEV-ONLY tool. Parses the reference PDF (a RAG-formatted hero/skin catalog) into
a flat CSV the app reads at runtime: data/skins_reference.csv with columns
hero, skin, tag — where `tag` is the single tier OR collaboration/event label
printed in parentheses after each skin (e.g. 'Collector', 'KOF', 'Zenith').

Run from the backend/ folder:
    python scripts/ingest_reference_pdf.py

The runtime (catalog.load_reference) only needs the generated CSV; it does NOT
need pypdf or this script.
"""
import csv
import re
import sys
from pathlib import Path

from pypdf import PdfReader

DATA = Path(__file__).resolve().parents[1] / "app" / "data"
PDF = DATA / "skins_reference.pdf"
OUT = DATA / "skins_reference.csv"

# Heroes the PDF lists that are (or were) missing from the main CSV, plus spacing
# fixes for names the PDF wraps oddly. The hero roster is otherwise taken from
# the main catalog so we stay in sync as it grows.
EXTRA_HEROES = ["Zetian", "Hirara", "Marcel", "Sora", "Lukas", "Suyou", "Zhuxin",
                "Kalea", "Obsidia", "Yin"]


def _clean(text: str) -> str:
    """Fix the PDF's mojibake (U+FFFD for en-dash / apostrophes) and collapse
    whitespace so wrapped lines join cleanly."""
    text = text.replace("�", "-")          # en-dash / smart punctuation
    text = text.replace("’", "'").replace("–", "-").replace("—", "-")
    text = re.sub(r"\s+", " ", text)
    text = text.replace("Yi Sun- shin", "Yi Sun-shin")   # PDF wraps this name
    return text


def _hero_names() -> list:
    """All hero names to anchor on: the main catalog plus the extras above,
    longest first so multi-word names win (e.g. 'Luo Yi' before 'Luo')."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app import catalog
    names = {s["hero"] for s in catalog.load_skins() if s["hero"]}
    names.update(EXTRA_HEROES)
    return sorted(names, key=len, reverse=True)


def main() -> None:
    reader = PdfReader(str(PDF))
    full = _clean("\n".join(p.extract_text() for p in reader.pages))

    # Drop everything before the directory and strip the repeated page headers.
    start = full.find("Master A-Z Hero & Skin Directory")
    if start != -1:
        full = full[start:]
    full = full.replace(
        "Hero Name Count Complete Available Skins with Tier & Collaboration Tags", " "
    )

    heroes = _hero_names()
    # One big alternation: a hero name followed by its skin count (1-2 digits).
    anchor = re.compile(
        r"(?:^|\s)(" + "|".join(re.escape(h) for h in heroes) + r")\s+(\d{1,2})\s"
    )

    # Find every hero anchor, then the skins block is the text up to the next one.
    matches = list(anchor.finditer(full))
    rows = []
    seen_pairs = set()
    for i, m in enumerate(matches):
        hero = m.group(1)
        block_start = m.end()
        block_end = matches[i + 1].start() if i + 1 < len(matches) else len(full)
        block = full[block_start:block_end]
        # Each skin is 'Name (Tag)'. Capture the name (lazy) and the final tag.
        for sm in re.finditer(r"([^,()]+?)\s*\(([^()]+)\)", block):
            skin = sm.group(1).strip(" ,")
            tag = sm.group(2).strip()
            if not skin or not tag:
                continue
            key = (hero.lower(), skin.lower())
            if key in seen_pairs:
                continue
            seen_pairs.add(key)
            rows.append({"hero": hero, "skin": skin, "tag": tag})

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["hero", "skin", "tag"])
        w.writeheader()
        w.writerows(rows)

    heroes_hit = len({r["hero"] for r in rows})
    print(f"heroes matched: {heroes_hit} | skins: {len(rows)} -> {OUT}")
    # A couple of spot checks.
    for h, s in [("Karina", "Leona"), ("Balmond", "Ironhide Berserker"),
                 ("Saber", "Golden Flash"), ("Zilong", "")]:
        hits = [r for r in rows if r["hero"] == h and (not s or s.lower() in r["skin"].lower())]
        print(f"  {h} {s!r}: {[(r['skin'], r['tag']) for r in hits][:3]}")


if __name__ == "__main__":
    main()
