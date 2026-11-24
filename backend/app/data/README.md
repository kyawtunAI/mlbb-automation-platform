# The catalog — the master lists the AI matches against

These small text files are the **"source of truth"** the skin reader uses. When
OCR reads a skin name off a screenshot, we match it to this catalog to:
- fix small spelling mistakes (get the exact official name),
- fill in the rarity, and
- know the **total** number of skins (for "owns 342 of 1,900").

**No images here — just text.** Adding to the catalog = adding text rows.

## Files

### `heroes.txt`
One hero per line. The "anchor" list used to find skins on a screenshot.
Add new heroes here when MLBB releases them.

### `skins_catalog.csv`  — ALL skins
Columns: `skin_name,hero,rarity`
```
skin_name,hero,rarity
Cyber Ops,Gusion,Epic
Modena Butterfly,Miya,Legend
```
- `skin_name` — the exact in-game name.
- `hero` — the hero it belongs to (must match a name in `heroes.txt`).
- `rarity` — the tier: `Normal`, `Elite`, `Special`, `Epic`, `Legend`,
  `Collector` (or an event tag like `Lightborn`, `Starlight`). Leave blank if unsure.

### `recall_effects.csv`  — ALL recall effects
Columns: `effect_name,tier`
```
effect_name,tier
Abyssal Thunder,Grand
Fire Crown,Grand
```
- `effect_name` — the exact in-game name.
- `tier` — e.g. `Grand`, `Exquisite` (leave blank if unsure).

### `skin_badges.txt`
Badge words (Epic, Collector, Luckybox, event tags…) used to read rarity
straight off the card. You rarely need to touch this.

## How to fill them
The files above currently hold a **few real examples** to show the format.
Replace them with the full lists. You can paste your data in any tidy form
(CSV, or even "Hero: skin1, skin2, …") and it will be formatted into these files.
Re-run nothing else — the backend reads these files on the next request.
