# Skin dataset — how to add skins to the AI library

This folder is where you collect **reference pictures of known MLBB skins**.
The AI learns a skin by seeing ONE clear picture of it. More skins here = the
AI can recognise more skins. **No coding and no retraining — just add pictures.**

## What you need
- `images/` — put the PICTURE of each skin here. **The file name is the skin name.**
- `skins.csv` — OPTIONAL list. Only used to add the hero and rarity for a skin.
  You do **not** need to edit it just to add a skin.

## The 2 simple steps

**1. Get a clear picture of the skin.**
Best and safest source is **your own screenshot** from the game (you own it).
One clear picture per skin is enough. Crop it so the skin fills most of the picture.

**2. Save the picture named after the skin, in the `images/` folder.**
The file name becomes the skin's name. That's the only "label" needed.
Example: for the skin "Cyber Ops", save `images/Cyber Ops.png`.
(Spaces and capital letters are fine — the loader is forgiving.)

That's it. Then run the loader (one command) and every picture gets added:

```bash
cd backend
.venv\Scripts\python.exe tools\import_skins.py
```

Want to see what WOULD happen first, without changing anything?

```bash
cd backend
.venv\Scripts\python.exe tools\import_skins.py --dry-run
```

## Good to know
- Skins already in the library are **skipped** (so you can run it again safely
  after adding more pictures).
- Want the hero and rarity saved too? Add a row in `skins.csv`
  (`skin_name,hero_name,rarity`, e.g. `Cyber Ops,Gusion,Epic`). This is optional
  and only needs to match the picture's name. Skins listed there with **no
  picture yet** are shown as "waiting for image".
- Start with ~50 popular skins. Do the **expensive ones first** (Collector,
  Legend), because those matter most for selling.
- Your pictures in `images/` are **not** uploaded to GitHub (they stay on your
  computer), in case any are copyrighted game art.
