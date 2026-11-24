# Skin dataset — how to add skins to the AI library

This folder is where you collect **reference pictures of known MLBB skins**.
The AI learns a skin by seeing ONE clear picture of it. More skins here = the
AI can recognise more skins. **No coding and no retraining — just add pictures.**

## What you need
- `skins.csv` — the LIST of skins (name, hero, rarity). A starter list is
  included; add your own rows for every skin you want the AI to know.
- `images/` — put the PICTURE of each skin here.

## The 3 simple steps

**1. Get a clear picture of the skin.**
Best and safest source is **your own screenshot** from the game (you own it).
One clear picture per skin is enough. Crop it so the skin fills most of the picture.

**2. Save the picture with the SAME name as the skin.**
Put it in the `images/` folder and name the file after the skin.
Example: for the skin "Cyber Ops", save `images/Cyber Ops.png`.
(Spaces and capital letters are fine — the loader is forgiving.)

**3. Make sure the skin is listed in `skins.csv`.**
One row per skin: `skin_name,hero_name,rarity`.
Example row: `Cyber Ops,Gusion,Epic`

Then run the loader (one command) and every skin that has a picture gets added:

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
- Skins listed in `skins.csv` with **no picture yet** are reported as
  "waiting for image" — add the picture later and run again.
- Start with ~50 popular skins. Do the **expensive ones first** (Collector,
  Legend), because those matter most for selling.
- Your pictures in `images/` are **not** uploaded to GitHub (they stay on your
  computer), in case any are copyrighted game art.
