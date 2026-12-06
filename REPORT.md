# PROJECT REPORT — MLBB Account Automation Platform

This file is our **progress diary**.
After we finish **each step** in `STEPS.md`, we write a short, simple report here.

**Why we keep this file:**
- So we always know what is done and why.
- So we can remember how each part works.
- So a new person (or future you) can understand the project fast.

**How to read this file:**
- Reports are added from top to bottom, in the order we build.
- Each report uses the simple template below.

---

## Report Template (we copy this for every step)

### Step X.Y — [Step Name]
- **Date:** YYYY-MM-DD
- **What we did:** (one or two simple sentences)
- **Why we did it:** (why this step matters)
- **Files/Tools used:** (what we created or installed)
- **How to test it:** (how to check it works)
- **Result:** ✅ Done / ⚠️ Partly done / ❌ Blocked
- **Notes:** (any problem, decision, or thing to remember)

---

## Build Log

### Phase 0 — Project Setup
- **Date:** 2026-11-19
- **What we did:** Checked installed tools, created the project folder structure, added `.gitignore` and `README.md`, and started a local Git repository with the first commit.
- **Why we did it:** A clean, organized project with version control is the foundation. Every later phase has a clear place to live, and Git saves our history.
- **Files/Tools used:**
  - Folders created: `frontend/`, `backend/`, `database/`, `ml/ocr/`, `ml/skin-recognition/`, `n8n/`, `docs/`, `uploads/`
  - Files created: `.gitignore`, `README.md`, and a short `README.md` inside each folder
  - Tools confirmed: Node.js v24.13.0, npm 11.6.2, Git v2.56, Docker v29.9.2, Python v3.10.11
- **How to test it:** Open the project folder — you should see all the folders above. Run `git log --oneline` and you should see the commit "Phase 0: project setup and folder structure".
- **Result:** ✅ Done. Pushed to GitHub: `github.com/kyawtunAI/mlbb-automation-platform` (private repo).
- **Notes:**
  - Python is **3.10.11**, our plan prefers **3.11+**. It will work fine for now; upgrade later only if a library needs it.
  - **VS Code** not auto-detected — please confirm it's installed.
  - **Postman** not installed yet — we only need it in Phase 2, so install it before then.
  - **GitHub push** not done yet. See the steps at the bottom of this report to create a GitHub repo and push.

#### GitHub push — DONE ✅
- Repo: `github.com/kyawtunAI/mlbb-automation-platform` (private)
- Account used: **kyawtunAI** (note: this computer's Git was previously signed in as `kyawtun7`; we set a per-repo login so the correct account is used for this project).
- The code is now safely backed up on GitHub. Future pushes won't ask for login again.

---

### Phase 1 — Database (PostgreSQL + pgvector)
- **Date:** 2026-11-20
- **What we did:** Set up a local PostgreSQL database with the pgvector add-on using Docker. Created all 7 tables automatically, and added a test account to prove it works.
- **Why we did it:** The database is the heart of the project — the single source of truth. Everything else (website, chatbot, AI) reads and writes here. pgvector is included now so skin-image search (Phase 6) works later with no changes.
- **Files/Tools used:**
  - `database/docker-compose.yml` — one file that runs the whole database
  - `database/.env` — local password/settings (NOT on GitHub)
  - `database/.env.example` — a safe template others can copy
  - `database/init/01-extensions.sql` — turns on pgvector
  - `database/init/02-schema.sql` — creates the 7 tables
  - `database/init/03-seed.sql` — adds a test seller, account, and skins
  - Image used: `pgvector/pgvector:pg16` (PostgreSQL 16 + pgvector 0.8.7)
- **The 7 tables:** `users`, `accounts`, `skins`, `heroes`, `images`, `listings`, `activity_log`.
  Key point: `accounts.status` can only be **Available / Reserved / Sold** (the database enforces this), which keeps the chatbot honest.
- **How to test it:**
  1. Start the database: open the `database` folder and run `docker compose up -d`
  2. See the tables: `docker exec mlbb_postgres psql -U mlbb_admin -d mlbb -c "\dt"`
  3. See the test account: `docker exec mlbb_postgres psql -U mlbb_admin -d mlbb -c "SELECT * FROM accounts;"`
  4. Stop the database when done: `docker compose down` (your data stays safe in the volume)
- **Result:** ✅ Done. Database runs, pgvector is active (v0.8.7), all 7 tables exist, and the test account + 2 skins read back correctly.
- **Notes:**
  - **Docker Desktop must be running** before `docker compose up -d`. If you get a "cannot connect to the daemon" error, just open the Docker Desktop app first.
  - Database login (local dev): user `mlbb_admin`, database `mlbb`, at `localhost:5433`. Password is in `database/.env`.
  - The special pgvector search index is added later in Phase 6 (it needs real image data first).
  - ⚠️ **Update (2026-12-06):** pgvector and the unused `heroes` / `activity_log`
    tables were later **removed** — see the "Cleanup — deployment prep" entry at
    the end of this log. The current schema has **6 tables**.

---

### Phase 2 — Backend API (Python + FastAPI)
- **Date:** 2026-11-20
- **What we did:** Built the backend API that connects the database to the outside world. Created endpoints to add, list, filter, and update accounts, then tested them all successfully.
- **Why we did it:** The website and the chatbot cannot talk to the database directly. The API is the safe middle layer ("the brain") that everything goes through.
- **Files/Tools used:**
  - `backend/app/main.py` — the API and all endpoints
  - `backend/app/database.py` — connects to PostgreSQL
  - `backend/app/models.py` — maps the `accounts` table
  - `backend/app/schemas.py` — checks the shape of incoming/outgoing data
  - `backend/requirements.txt` — list of Python packages
  - `backend/.env` — database connection (NOT on GitHub)
  - A Python virtual environment in `backend/.venv` (NOT on GitHub)
- **Endpoints built:**
  - `GET /` and `GET /health` — is it alive? is the database connected?
  - `POST /accounts` — add a new account
  - `GET /accounts` — list all accounts
  - `GET /accounts/available` — list ONLY Available accounts
  - `GET /accounts/{id}` — get one account
  - `PUT /accounts/{id}` — change an account's status
- **How to test it:**
  1. Make sure the database is running (`docker compose up -d` in the `database` folder).
  2. Start the API (in the `backend` folder):
     `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload`
  3. Open the automatic test page in your browser: **http://127.0.0.1:8000/docs**
     (FastAPI builds this page for free — you can click to test every endpoint, no Postman needed.)
- **Result:** ✅ Done. All endpoints tested and working: created a test account, listed accounts, filtered Available, changed status to Sold, and confirmed Sold accounts disappear from the Available list. Invalid status values are rejected automatically (HTTP 422).
- **Notes / problem we solved:**
  - **Port clash:** Your computer already has another PostgreSQL running on port **5432**. Our Docker database could not be reached there. We moved our Docker database to port **5433** (your existing PostgreSQL was left untouched). All project files now use 5433.
  - Database test data now has 2 accounts (id 1 = Available Mythic, id 2 = Sold Epic from the API test).
  - The `/docs` page is the easiest way to try the API — it replaces the need for Postman for most testing.

---

### Phase 3 (Part 1) — Website Dashboard (Next.js)
- **Date:** 2026-11-20
- **What we did:** Built the website with Next.js and made a working dashboard that lists accounts, adds new accounts, and changes account status — all connected to the backend API. Tested it live in the browser.
- **Why we did it:** Sellers need a simple visual screen to manage accounts, instead of typing API commands. This is the first screen a real user sees.
- **Files/Tools used:**
  - Next.js 16 + Tailwind CSS v4 (scaffolded with `create-next-app`)
  - `frontend/src/app/page.tsx` — welcome/home page
  - `frontend/src/app/dashboard/page.tsx` — the dashboard
  - `frontend/src/components/AccountsTable.tsx` — table + status buttons
  - `frontend/src/components/AddAccountForm.tsx` — add-account form
  - `frontend/src/lib/api.ts` — functions that call the backend API
  - `frontend/.env.local` — the API address (NOT on GitHub)
- **How to test it:**
  1. Database running (Docker) + backend API running (port 8000).
  2. In the `frontend` folder: `npm run dev`
  3. Open **http://localhost:3000** → click "Open Dashboard".
- **Result:** ✅ Dashboard works end-to-end. We added an account from the form, it appeared in the table, and the summary count updated — proving browser → API → database all connect.
- **What's NOT done yet (next part of Phase 3):**
  - **Login / Signup pages** and **user authentication** (steps 3.2, 3.3). Right now the dashboard is open (no login). We add secure login next, which also needs new auth endpoints in the backend.
- **Notes / things to remember:**
  - **Docker Desktop must be running** for the database. It closed once during this phase and the API lost its database connection — reopening Docker Desktop fixed it.
  - To see the site you need 3 things running: Docker (database) → backend API → frontend (`npm run dev`).
  - This is Next.js **16**, which is new; we build pages as client components that call the API.

---

### Phase 3 (Part 2) — Login & Authentication
- **Date:** 2026-11-20
- **What we did:** Added secure login. Sellers can now sign up, log in, and log out. The dashboard is protected (you must log in to see it), and adding or changing accounts now requires being logged in.
- **Why we did it:** Without login, anyone could change your accounts. Login makes the platform safe and ties each account to the seller who created it.
- **How the security works (simple):**
  - Passwords are **hashed** with bcrypt before saving — we never store the real password.
  - On login, the backend gives the browser a **token** (JWT). The browser sends this token with every protected request to prove who you are.
  - The token is saved in the browser so you stay logged in until you log out.
- **Files/Tools used:**
  - Backend: `backend/app/auth.py` (hashing + tokens), new endpoints in `main.py` (`/auth/register`, `/auth/login`, `/auth/me`), `User` model, new packages `bcrypt` + `pyjwt`, and a `SECRET_KEY` in `backend/.env`.
  - Frontend: `frontend/src/lib/auth.ts` (remembers login), `frontend/src/app/login/page.tsx`, `frontend/src/app/signup/page.tsx`, and a login-guard + logout button on the dashboard.
- **How to test it:**
  1. Open **http://localhost:3000** → Sign up (or log in).
  2. You land on the dashboard and can add/change accounts.
  3. Click **Log out** → you are sent back to the login page.
  4. Try opening `/dashboard` while logged out → it sends you to login.
- **Result:** ✅ Done and tested in the browser. Register, login (right and wrong password), protected create (blocked without login, works with login), dashboard guard, and logout all work.
- **Notes:**
  - Reading accounts (`GET /accounts`) is still open on purpose — the customer chatbot (Phase 9) will need to read available accounts. Only **writing** (create/change) needs login.
  - The old seed user `test_seller` cannot log in (its password was a fake placeholder). Create a real account via Sign up.
  - Test login made during build: username `seller1`, password `mypassword123` (local only).

---

### Phase 4 — Screenshot Upload
- **Date:** 2026-11-20
- **What we did:** Sellers can now open an account's detail page, upload screenshots, and see them in a gallery. Images are saved to a local folder and linked to the account in the database.
- **Why we did it:** Screenshots are the raw material for everything later — OCR (Phase 5) reads text from them, and skin recognition (Phase 6) detects skins from them. First we need to store and show them.
- **Files/Tools used:**
  - Backend: `Image` model, new endpoints `POST /accounts/{id}/images` (upload, login required) and `GET /accounts/{id}/images` (list). Images are served at `/uploads/...`. New package `python-multipart`.
  - Storage: files saved in the project `uploads/` folder with unique names (the image files are NOT pushed to GitHub).
  - Frontend: `frontend/src/app/dashboard/accounts/[id]/page.tsx` — account detail page with an upload button and image gallery. The account title in the dashboard table now links here.
  - `frontend/src/lib/api.ts` — new functions `getAccount`, `getImages`, `uploadImage`, `fileUrl`.
- **How to test it:**
  1. Log in → on the dashboard, click an account's **title**.
  2. On the detail page, use **Upload screenshots** to pick an image.
  3. It appears in the gallery below. Click it to open full size.
- **Result:** ✅ Done and tested. Upload is blocked without login (403), works with login, the file is saved and served (HTTP 200), linked to the account, and shown on the detail page.
- **Notes:**
  - Only image files are accepted (png/jpg/jpeg/webp/gif).
  - Uploaded files live in `uploads/` locally. For the real cloud version (Phase 10) we would move these to cloud storage.
  - The `images` table already has an `embedding` column for AI search; we leave it empty until Phase 6.

---

### Phase 5 — OCR (Read Text from Screenshots) — First AI Feature
- **Date:** 2026-11-23
- **What we did:** The computer can now **read a screenshot by itself**. On an account's detail page there is a new "🤖 Read details from screenshot (AI)" button. It reads the newest screenshot and fills in three things automatically: **level**, **rank**, and **collection points**. The seller can fix any value, then click **Save to account**.
- **Why we did it:** Typing account details by hand is slow and easy to get wrong. OCR ("Optical Character Recognition") lets the computer read the numbers straight from the screenshot. This is the first real AI step, and it makes adding accounts much faster.
- **Which OCR tool we picked (step 5.1):** **RapidOCR**.
  - Installs with one command (`pip install rapidocr-onnxruntime`) — **no separate Tesseract install** needed.
  - Runs **fully offline** on your computer (free, private, no API key).
  - If it ever struggles with game fonts, we can swap it later without changing the rest of the code.
- **Files/Tools used:**
  - Backend: `backend/app/ocr.py` — reads all text from the image, then finds the level (e.g. "Level 72"), the rank (matches the 10 MLBB ranks, longest name wins so "Mythical Glory" beats "Mythic"), and the collection points (number near the word "Collection").
  - Backend: new endpoint `POST /accounts/{id}/ocr` (login required) returns the AI's guesses + the raw text it read.
  - Backend: the update endpoint `PUT /accounts/{id}` now accepts any fields, so the website can save the OCR results onto the account. New schemas `AccountUpdate` and `OCRResult`.
  - Frontend: `frontend/src/app/dashboard/accounts/[id]/page.tsx` — the AI button, the editable suggestion boxes (Level / Rank / Collection points), a "Show all text the AI read" view, and "Save to account".
  - Frontend: `frontend/src/lib/api.ts` — new functions `scanScreenshot` and `updateAccount`, and the `OcrResult` type.
- **How to test it:**
  1. Log in → open an account → upload a clear screenshot (one showing level, rank, collection points).
  2. Click **Read newest screenshot**. The boxes fill with what the AI read.
  3. Fix anything that is wrong, then click **Save to account**. The account header updates.
- **Result:** ✅ Done and tested **three ways**:
  1. Ran OCR directly on a test image → read level 72, rank "Mythical Glory", points 345 correctly.
  2. Full API flow (login → upload → scan → save) → account updated correctly; scanning without login is blocked (403).
  3. In the browser → clicked the button, the boxes pre-filled, and "Save to account" worked.
- **Notes:**
  - The AI only **suggests** — the seller always has the final say (step 5.6). This keeps the data trustworthy.
  - First scan after starting the backend is a little slower (the AI model loads once), then it's fast.
  - Also fixed a small Next.js 16 warning by wrapping the detail page in `<Suspense>`.

---

### Phase 6 — Skin Recognition (the hardest part)
- **Date:** 2026-11-24
- **What we did:** The app can now **look at a skin screenshot and guess which skin it is**. On an account's page there is a new "🎨 Detect skins" button. The AI compares the screenshot to a library of known skins and shows the closest matches with a % score. The seller clicks the correct one to save it. We also built a **Skin library** page to add new known skins.
- **Why we did it:** Listing every skin by hand is slow. This is the project's biggest AI feature — it helps the seller fill in an account's skins quickly and correctly.
- **How it works (in simple words):**
  1. **The eye (CLIP):** an AI model turns any picture into a list of 512 numbers (a "fingerprint"). Similar pictures get similar fingerprints. We do **not** train it — it already knows how to see.
  2. **The memory (pgvector):** we save each known skin's fingerprint in the database. For a new screenshot, we make its fingerprint and ask the database "which saved skin is closest?" That is our guess.
  3. **The boss (seller):** the AI only suggests; the seller confirms the right skin. This keeps the data trustworthy.
- **Which model we picked:** **CLIP ViT-B-32**. It outputs 512 numbers, which exactly matches our `vector(512)` database column (chosen back in Phase 1). Installed as CPU-only PyTorch + `sentence-transformers` (works offline after a one-time model download).
- **Files/Tools used:**
  - Database: new table `skin_library` (`database/init/04-skin-library.sql`) — one row per known skin, with its fingerprint. Applied to the running database.
  - Backend: `backend/app/vision.py` — loads CLIP and turns an image into its 512-number fingerprint.
  - Backend: new endpoints — `POST /skins/library` (add a known skin, login required), `GET /skins/library` (list them), `POST /accounts/{id}/detect-skins` (guess skins in a screenshot, login required), `GET /accounts/{id}/skins` and `POST /accounts/{id}/skins` (list / save confirmed skins). New `Skin` model and skin schemas.
  - Frontend: account page now has a "Detect skins" section (matches + "This one ✓" to confirm) and a "Confirmed skins" list.
  - Frontend: new **Skin library** page (`frontend/src/app/dashboard/skin-library/page.tsx`) to add known skins; linked from the dashboard header.
  - Frontend: `frontend/src/lib/api.ts` — new functions `detectSkins`, `getAccountSkins`, `confirmSkin`, `getSkinLibrary`, `addReferenceSkin`.
- **How to test it:**
  1. Open **Skin library** (top-right on the dashboard) → add a few known skins (name + picture).
  2. Open an account → upload a skin screenshot → click **Detect skins**.
  3. Pick the correct match with **This one ✓** → it appears under **Confirmed skins**.
- **Result:** ✅ Engine done and tested. With 3 sample skins in the library, a red test image matched **"Red Hero" at 99%** (clearly ahead of the others at 84% and 80%); confirming it saved the skin to the account. Detecting without login is blocked (403). Verified in the browser too.
- **Notes:**
  - **No retraining to grow the library.** Adding a skin = uploading one picture. This answers the early question about scaling from ~50 skins to the full MLBB dataset: just keep adding pictures on the Skin library page.
  - Collecting the real ~50+ skin images is an **ongoing task for you** (steps 6.1, 6.8, 6.9). The tool is ready for it.
  - For best results, the reference picture and the uploaded screenshot should show the skin similarly (clear, not tiny). We can add cropping later to improve accuracy.
  - The first detection after starting the backend is slower (the AI model loads once), then it's fast.

---

### Phase 6.1 — Collecting skins made easy (batch loader)
- **Date:** 2026-11-24
- **What we did:** Built the tools to collect the real skin dataset without
  clicking "upload" 50 times. You drop correctly-named pictures into one folder
  and run one command; every skin that has a picture is added at once.
- **Why we did it:** The AI engine (Phase 6) was tested with fake sample images.
  To make it actually useful, it needs real skin pictures — and adding ~50 of
  them by hand would be slow. This makes it fast and repeatable.
- **Files/Tools used:**
  - `skin_dataset/skins.csv` — a starter LIST of popular skins (name, hero, rarity).
  - `skin_dataset/images/` — where you put one clear picture per skin, named
    after the skin (e.g. `Cyber Ops.png`).
  - `skin_dataset/README.md` — simple 3-step how-to.
  - `backend/tools/import_skins.py` — the batch loader. Reads the list, finds each
    picture, makes its fingerprint, and saves it. Skips skins already added, and
    reports skins still "waiting for image". Has a `--dry-run` preview.
- **How to use it:**
  1. Save skin pictures in `skin_dataset/images/`, each named after the skin
     (the file name becomes the skin name — this is the only "label" needed).
  2. From the `backend` folder, run: `.venv\Scripts\python.exe tools\import_skins.py`
  3. *(Optional)* Add a row in `skin_dataset/skins.csv` to also save a skin's
     hero and rarity. Not required just to add a skin.
- **Result:** ✅ Tool tested. A dry-run listed all 10 starter skins as
  "waiting for image"; a real test added one entry, skipped it on the second run
  (no duplicates), and we cleaned the test entry afterwards. Also made it safe
  for CSV files saved by Excel (handles the hidden BOM character).
- **Notes:**
  - **The real pictures are yours to provide** — your own screenshots are the
    safest source. The library currently still holds 3 fake test skins
    (Red/Blue/Green Hero) from Phase 6 testing; we can delete those to start clean.
  - Your pictures in `skin_dataset/images/` are kept out of GitHub (gitignored).

---

### Phase 6 — Direction change: image-matching ➜ OCR + text catalog
- **Date:** 2026-11-25
- **What changed:** We looked at real seller screenshots (the in-game "Collection"
  and "Recall Effect" screens). They already show each skin's **name as text**
  (plus hero and rarity). So recognising 1000+ skin *pictures* is unnecessary —
  we can **read the names with OCR** (built in Phase 5) and match them to a simple
  **text list** of all skins.
- **Why:** This is far easier and scales to the whole game:
  - No need to collect and name 1000+ skin images.
  - A text catalog (names + hero + rarity) is easy to get and tiny to store.
  - New skins = add a few text rows. No training, ever.
- **What we removed** (the old CLIP image-matching built earlier in Phase 6):
  - Backend: `app/vision.py`, the `/skins/library` and `/accounts/{id}/detect-skins`
    endpoints, the `skin_library` database table, and the `SkinMatch` /
    `SkinDetectResult` / `SkinLibraryItem` schemas.
  - Tooling: `backend/tools/import_skins.py` and the whole `skin_dataset/` folder.
  - Frontend: the "Skin library" page, the "Detect skins" section, and the
    related API functions.
  - Packages: `torch` and `sentence-transformers` removed from requirements
    (still installed in the local `.venv`; you can uninstall them to free space).
- **What we KEPT** (still needed for the new approach):
  - OCR (Phase 5) — this is now the main tool for reading skins.
  - The `skins` database table + the `GET/POST /accounts/{id}/skins` endpoints
    (to store the owned skins per account).
- **New plan:** see the rewritten **Phase 6** in `STEPS.md` — read skins, recall
  effects, and rank from the collection/profile screenshots with OCR, matched to
  a text catalog.
- **Result:** ✅ Cleanup done. Backend imports fine, `skin_library` table dropped
  (this also removed the 3 fake test skins). The new Phase 6 is ready to build.

---

### Phase 6 (build 1) — Read skins from a Collection screenshot (OCR)
- **Date:** 2026-11-25
- **What we did:** The app can now read the **skins an account owns** straight
  from a Collection screenshot. On the account page there's a "🎮 Read skins from
  screenshot (AI)" button. It reads each skin's name, hero, and rarity; the seller
  ticks the correct ones and saves them all at once. The account's skin **count**
  updates automatically.
- **How it works (the clever part):** We do **not** recognise skin pictures. The
  game prints the **skin name** with the **hero name** right below it. Hero names
  are a known list, so we use them as **anchors**: OCR reads all the text, we find
  the hero names, and the skin is the text just above each hero. A small badge list
  (Epic, Collector, Luckybox…) gives the rarity.
- **Files/Tools used:**
  - `backend/app/data/heroes.txt` — the hero "anchor" catalog (your step 6.1).
  - `backend/app/data/skin_badges.txt` — rarity/event badge words.
  - `backend/app/skins_reader.py` — pairs skin↔hero by position on screen.
  - `backend/app/ocr.py` — added `read_text_items()` (OCR text **with positions**).
  - Backend endpoints: `POST /accounts/{id}/read-skins` (read, login required) and
    `POST /accounts/{id}/skins/bulk` (save many at once, updates `skin_count`).
  - Frontend: the "Read skins" button + review tick-list on the account page;
    `readSkins` / `bulkAddSkins` in `api.ts`.
- **How to test it:**
  1. In MLBB, turn ON the **"Owned"** filter, screenshot a Collection page.
  2. Open an account → upload that screenshot → click **Read skins**.
  3. Untick any wrong ones → **Save**. They appear under "Skins" and the count updates.
- **Result:** ✅ Tested on the real screenshots you provided. Skin + hero pairing was
  **100% correct** (e.g. "Doom Duelist / Karina", "Guile (Outfit 2) / Dyrroth");
  rarity was read most of the time (best effort, seller can fix). Full flow verified
  by API and in the browser; reading without login is blocked (403).
- **Notes:**
  - Add new heroes to `heroes.txt` when MLBB releases them (one line each, no code).
  - Still to do in Phase 6: recall effects (6.7) and current/highest rank (6.8).
  - A couple of leftover test skins remain on account #1 from earlier — harmless.

---

### Phase 6 (build 2) — The catalog (master skin & recall lists)
- **Date:** 2026-11-25
- **What we did:** Created the **catalog** — the master text lists the AI matches
  against. Now when OCR reads a skin name, we match it to the catalog to get the
  **exact official name** (fixing small spelling mistakes), fill in the **rarity**,
  and know the **total** number of skins (for "owns X of Y" later).
- **Files created (ready for the full data):**
  - `backend/app/data/skins_catalog.csv` — all skins: `skin_name,hero,rarity`.
  - `backend/app/data/recall_effects.csv` — all recall effects: `effect_name,tier`.
  - `backend/app/data/README.md` — the format and how to fill them.
  - `backend/app/catalog.py` — loads the lists, matches a read name to the exact
    catalog name (using close-match, no new libraries), and reports totals.
- **How it's wired in:**
  - The skin reader now corrects each read skin against the catalog and treats any
    hero in the catalog as an anchor too.
  - New endpoint `GET /catalog/stats` → how many skins / effects / heroes are known.
- **Result:** ✅ Tested. With the example rows, "Codename Storm" was corrected to
  "Codename - Storm" and a typo "Modena Buttrfly" to "Modena Butterfly"; unknown
  names are left alone (no wrong corrections). Reader output is now catalog-clean.
- **Notes:**
  - The files currently hold a **few real examples** (from the screenshots) to show
    the format. **Next: drop in the full skin + recall lists** — then the catalog is
    complete and the counts become real. Just paste the data in any tidy form.
  - Growing it later = adding text rows. No code, no retraining.

---

### Phase 6 (build 3) — Loaded the FULL skins catalog (1,090 skins)
- **Date:** 2026-11-25
- **What we did:** You provided a complete dataset (`Hero,Skin,Series,Collaboration`
  for every hero). We converted it into the catalog: **1,090 skins across 133
  heroes**, and rebuilt the hero anchor list from it (so the newest heroes —
  Zetian, Obsidia, Hirara, Lukas, Suyou, Kalea, etc. — are now included).
- **How:** a small one-off script mapped `Skin → skin_name`, `Hero → hero`,
  `Series → rarity` (e.g. Elite / StarLight / Collector / Legend / event tags),
  and wrote `skins_catalog.csv` + `heroes.txt`.
- **Result:** ✅ `GET /catalog/stats` → `{skins: 1090, recall_effects: 9, heroes: 133}`.
  The skin reader now matches every read name to this catalog: it fixes OCR
  spelling (e.g. "Modena Buttrfly" → "Modena Butterfly") and fills the exact
  rarity (e.g. it upgraded a screenshot's "Collector" badge to the catalog's
  precise "Collector 10th" for Layla's "Prismatic Rhythm"). Verified on a real
  collection screenshot.
- **Notes:**
  - `rarity` holds the in-game **series/tier** from your data (a true tier like
    Epic/Legend, or an event tag like Summer/Christmas) — same as the card badge.
  - **Still needed:** the full **recall-effects** list (this file was skins only).
    That file (`recall_effects.csv`) is ready and waiting for the data.

---

### Phase 6 (build 4) — Recall-effects catalog WITH sample images
- **Date:** 2026-11-25
- **What we did:** Built the recall-effects catalog so buyers can recognise an
  effect by its **picture**, not just its name (many buyers only know "an Epic
  recall" + what it looks like). Added the 9 **Epic** recall effects, each with a
  **sample image**.
- **Where the images came from:** cropped straight from your own recall screenshot
  (`IMG_9782`) — it shows all 9 effects. This is cleaner than scraping the wiki
  (which the pasted links pointed to) and uses an image you own.
- **Files/Tools used:**
  - `backend/app/data/recall_effects.csv` — columns `effect_name,tier,image,source_url`.
  - `backend/app/data/recall_images/*.png` — the 9 cropped effect icons.
  - `app/catalog.py` — now loads the image + source for each effect.
  - `main.py` — serves images at `/recall-images/<file>`, and `GET /catalog/recall`
    returns each effect with its `image_url` + `source_url`.
- **Result:** ✅ Tested. `GET /catalog/recall` returns all 9 with image URLs;
  `GET /recall-images/fire_crown.png` → HTTP 200 (image/png). A contact sheet of
  the crops confirmed each icon is centred and recognisable.
- **Notes:**
  - `tier` is "Epic" as you labelled it (the in-game screen groups them under
    "Grand"/"Exquisite"; we use your buyer-facing label).
  - Owned effects (Abyssal Thunder, Fire Crown) crop brightest; the not-yet-owned
    ones are a little dim with a lock badge — any image can be swapped for a
    cleaner one later by replacing the file.
  - **Next:** read an account's owned recall effects from its screenshot (6.7) and
    show these images in the account's result.

---

### Phase 6 (build 5) — Final skins catalog (1,215 skins, proper tiers)
- **Date:** 2026-11-25
- **What we did:** Replaced the skins catalog with your **final** dataset
  (`Downloads\MLBB_Skins.csv`): **1,215 skins across 133 heroes**. This version has
  a clean **Tier** column (Elite, Special, Epic, Collector, Legend, Starlight,
  Painted, Seasonal, Grand…) which we use as the rarity — more accurate than the
  earlier "Series" field — and an **Acquisition** column (price / how to get it),
  which we keep in the catalog for later (pricing & AI listings in Phase 7).
- **How:** a one-off script mapped `Skin Name → skin_name`, `Hero → hero`,
  `Tier → rarity`, and also kept `series` + `acquisition` columns. `heroes.txt`
  was rebuilt from the unique heroes.
- **Result:** ✅ `GET /catalog/stats` → `{skins: 1215, recall_effects: 9, heroes: 133}`.
  The reader matches read skins to this catalog and fills the proper tier
  (verified on a real screenshot — 4/5 skins matched; "Vulcan Lionheart" is not in
  this dataset so it fell back to the screenshot badge — a minor list gap, not a bug).
- **Notes:**
  - `rarity` now holds the real in-game tier from your data.
  - Restart the backend to load the new catalog into the running app.
  - Any missing skin can be added as one more row anytime.

---

### Phase 6 (build 6) — Catalog completeness pass + trim columns
- **Date:** 2026-11-25
- **What we did:** (1) Did a **completeness pass**: compared your final list against
  the previous one and **recovered 34 real skins** the final list had dropped —
  e.g. Vulcan Lionheart (Balmond), Galactic Starhawk (Fanny), Ryu (Outfit 2)
  (Paquito), and about ten Miya skins. Catalog is now **1,249 skins / 133 heroes**.
  (2) **Removed the `acquisition` column** — the original purchase price/method of a
  skin isn't needed for selling accounts. Kept `series` (useful for collab skins).
- **How:** matched each previous-catalog skin against the new one per hero (close
  match), and only added the ones with no match — so no near-duplicates were created.
- **Result:** ✅ `GET /catalog/stats` → `{skins: 1249, heroes: 133}`. "Vulcan
  Lionheart" now reads as **Collector** from the catalog (before it fell back to the
  screenshot badge). Columns are now `skin_name, hero, rarity, series`.
- **About keeping it "always up to date":** adding a skin is one row, and this merge
  can be re-run whenever you give an updated export. I can't auto-pull the newest
  patch's skins (no live feed), so brand-new releases are added by dropping in a row
  or sending a fresh list — the structure makes that trivial.

---

### Phase 6 (build 7) — Recall-effects reader (with images)
- **Date:** 2026-11-25
- **What we did:** Built the feature that reads an account's **recall effects** from
  a screenshot and shows each one **with its picture** — the buyer-facing payoff
  (buyers recognise an effect by its look, not its name).
- **How it works:** OCR reads the effect names off the Recall Effect screen, then we
  match them to the recall catalog to attach each effect's **sample image** + tier.
  The seller ticks the owned ones (tip: use the in-game "Owned" filter) and saves.
- **Files/Tools used:**
  - `backend/app/recall_reader.py` — finds catalog effects whose name words all
    appear in the screenshot text.
  - `database/init/05-account-recall.sql` + `AccountRecall` model — stores an
    account's owned effects (name, tier, image_url).
  - Endpoints: `POST /accounts/{id}/read-recall`, `GET /accounts/{id}/recall`,
    `POST /accounts/{id}/recall/bulk`.
  - Frontend: a "Read recall effects" card (image thumbnails + tick-boxes) and a
    "Recall effects" display, both showing the pictures; `readRecall` /
    `getAccountRecall` / `bulkAddRecall` in `api.ts`.
- **Result:** ✅ Tested on your real recall screenshot (IMG_9782): all 9 Epic effects
  read with images; saved to the account; reading without login blocked (403).
  Verified in the browser — the effects show as picture cards.
- **Notes:**
  - Other effect screens (Elimination / Spawn / Trail) correctly read 0 recall
    effects. Those can get their own catalogs later the same way.
  - Owned vs not-owned is decided by the seller's ticks (+ the in-game "Owned"
    filter). We can add automatic owned-detection later if needed.

---

### Phase 6 (build 8) — Only count OWNED items (bright, not greyed-out)
- **Date:** 2026-11-25
- **What we did:** Important fix. The collection screens show **both** owned and
  not-owned items; not-owned ones are **greyed-out**. Before, the readers counted
  everything. Now they count **only the bright (owned) items**.
- **How we found the signal:** we measured the brightness of the on-screen text:
  - **Recall effects:** owned name ≈ 200+, greyed name ≈ 100–135.
  - **Skins:** the skin name is green either way (~178), but the **hero name** is
    bright (~200+) when owned and dim (~120) when not. So we judge a skin by its
    **hero name** brightness.
  - A threshold of **160** cleanly separates owned from not-owned in both.
- **Files/Tools used:** `ocr.read_text_items(..., with_brightness=True)` now returns
  each text's brightness; `skins_reader` skips a skin whose hero name is dim;
  `recall_reader` skips an effect whose name is dim.
- **Result:** ✅ Tested on real screenshots:
  - IMG_9782 recall → only **Abyssal Thunder + Fire Crown** (the 2 owned); the 7
    greyed ones dropped.
  - IMG_9785 skins ("Legend 0/17" = none owned) → **0 skins** (before: wrongly 5).
  - IMG_9778 skins (owned) → all 5 kept.
  - Live `read-recall` now returns 2, not 9.
- **Note:** works best when the screenshot is clear; the in-game "Owned" filter is
  still a good habit but no longer required for correctness.

---

### Phase 6 (build 9) — Rank reading (current + highest) — Phase 6 complete
- **Date:** 2026-11-25
- **What we did:** Added **current rank + highest (peak) rank** to each account.
  The account page shows them ("Mythic (peak Mythical Glory)"). The OCR "Read
  details" box now has a **Highest rank** picker next to the current rank, and the
  manual add-account form has both.
- **Files/Tools used:**
  - DB: new `highest_rank` column on `accounts` (added live + in `02-schema.sql`).
  - Backend: `Account.highest_rank`; schemas updated; OCR now also returns a
    best-effort `highest_rank` (it looks for a rank next to words like "Peak" or
    "Highest").
  - Frontend: `Account`/`NewAccount`/`OcrResult` types, the Highest rank field in
    the OCR box and the add form, and both ranks in the account header.
- **Result:** ✅ Tested the data flow: set rank=Mythic + highest_rank=Mythical Glory
  → saved, returned, and shown in the header. OCR returns the `highest_rank` field.
- **Honest note:** none of the shared screenshots are a **profile/rank** screen, so
  the auto-read of "highest rank" is **best-effort and uncalibrated**. Current rank
  auto-reads (Phase 5), and highest rank is a quick manual pick. Upload a profile
  screenshot and I'll sharpen the automatic reading.
- **🎉 Phase 6 is complete:** read owned skins (1,249-skin catalog), owned recall
  effects (with images), current + highest rank — all reading only the **owned
  (bright)** items.

---

### Upload improvement — multiple screenshots at once
- **Date:** 2026-11-26
- **What we did:** The upload now takes **several screenshots at once** (sellers
  have many). The file picker allows multi-select, each file uploads in turn with
  an "Uploading X of N…" progress line, and the gallery refreshes once at the end.
  If some fail, it says how many so they can retry just those.
- **Files/Tools used:** `frontend/src/app/dashboard/accounts/[id]/page.tsx`
  (`multiple` on the file input + a loop in the upload handler). No backend change —
  it reuses the existing per-image endpoint.
- **Result:** ✅ The button now reads "Choose Files"; the multi-select hint shows;
  type-check passes.

---

### Fixes — multi-image reading, details rework, readable UI
- **Date:** 2026-11-26
- **Problems the seller found:** (1) uploading several screenshots broke the
  readers (they only looked at the newest one); (2) the details extractor read
  the wrong things; (3) the page text was dark-on-dark (unreadable in dark mode).
- **What we fixed:**
  1. **All readers now scan EVERY uploaded screenshot and combine** (details,
     skins, recall). So the seller uploads the profile page, the collection page,
     the recall page, several skin pages — all at once — and each reader picks out
     what it needs. (`_account_image_paths` + `extract_account_fields_many`, and
     the skins/recall endpoints loop over all images and de-duplicate.)
  2. **Details extractor reworked** to read the right things from the profile and
     collector screens:
     - `collector_level` (e.g. "Exalted Collector III")
     - `collection_points` (e.g. 110775 — the first of a 5–6 digit pair)
     - `skin_count` + `total_skins` (e.g. 348 / 1165, from "Skin Collection")
     - current `rank` (the stars, e.g. 98) — only read from a real **profile**
       screen, so a collection page's "LEGEND" badges aren't mistaken for a rank.
     The rank **tier** (Mythic) is a badge, not text, so the seller adds it; the
     highest-rank number is small and OCR misreads it, so that stays manual.
     Also stopped reading "Titan Lv.8" as the account level.
  3. **UI readability:** forced a light theme in `globals.css` (the app is built
     light; dark mode was turning the page black but leaving text dark).
- **New fields:** `collector_level`, `total_skins` on accounts (DB + schema +
  model + forms + header). Rank / highest rank are now free-text (they hold stars
  like "Mythic 98"). Saving skins no longer overwrites the owned `skin_count`.
- **Result:** ✅ Tested end-to-end. Uploading the profile + collector screenshots
  and clicking "Read all screenshots" fills: Exalted Collector III, 110775 points,
  348/1165 skins, rank 98. Uploading two skin pages + a recall page and reading
  gives 10 combined skins and the 2 owned recall effects. The dashboard is now
  light and every text is readable.
- **Note:** after pulling, **restart the frontend** (`npm run dev`) so the new
  `globals.css` is picked up (the dev server caches it).

---

### Delete screenshots + nicer popups (no "localhost says")
- **Date:** 2026-11-26
- **What we did:** (1) Sellers can now **select and delete** screenshots. Each
  screenshot has a tick-box; a "Select all" / "Delete N" toolbar appears, and
  deleting asks for confirmation. (2) Replaced the ugly browser `alert()`
  ("localhost says…") with **cool custom UI**: a styled confirm popup and a
  slide-up toast message.
- **Files/Tools used:**
  - Backend: `DELETE /accounts/{id}/images/{image_id}` (removes the file + the row).
  - Frontend: `components/ConfirmDialog.tsx` (styled modal), `components/Toast.tsx`
    (bottom toast), selection + delete on the account gallery, `deleteImage` in
    `api.ts`. The accounts table's old `alert()` now uses the toast too.
- **Result:** ✅ Tested end-to-end: delete endpoint works (and blocks no-login,
  403); in the browser, selecting two screenshots → "Delete 2" → the custom
  "Delete screenshots?" popup → confirm → both removed and a "Deleted 2
  screenshots" toast appears. No native dialogs anywhere.

---

### UX redesign — dashboard-first flow
- **Date:** 2026-12-04
- **What we did:** Reworked the whole app around the seller's real workflow:
  **upload → generate → edit in the dashboard → (soon) publish to Telegram.**
- **New dashboard** (`/dashboard`): the hub. A big **"New account from
  screenshots"** button, Available/Reserved/Sold summary, and every account as a
  **card** showing collector level, rank, skins, price, and status — with Edit, a
  status dropdown, Delete, and a **"Publish to Telegram (soon)"** placeholder.
- **New account page** (`/dashboard/new`): a clean **step-by-step** flow —
  (1) upload screenshots from the device, (2) **Generate** (one button reads the
  details + owned skins + recall effects across all screenshots and saves them),
  (3) go to **Review & edit**.
- **Account editor** (`/dashboard/accounts/[id]`): now has an **editable details
  card** at the top — title, price, status, collector level, current/highest
  rank, collection points, skins owned/total, notes — with **Save**. Plus Delete
  account and the Telegram placeholder, on top of the existing read/skins/recall
  tools and the screenshot gallery.
- **Files/Tools used:** backend `DELETE /accounts/{id}` (removes the account +
  its files); `deleteAccount` in `api.ts`; rewritten `dashboard/page.tsx`; new
  `dashboard/new/page.tsx`; editable card + delete added to the account editor.
  Removed the old `AddAccountForm` and `AccountsTable` (replaced by the cards).
- **Result:** ✅ Tested end-to-end in the browser: new dashboard, the 3-step new
  flow, editing title/price/status (saved + reflected everywhere), and deleting an
  account via the custom confirm popup + toast. (Telegram is a disabled
  placeholder for now — Phase 8.)
- **Note:** restart the frontend to pick up the new pages.

---

### Phase 7 — AI Listing Generator
- **Date:** 2026-12-04
- **What we did:** Added a one-click **AI sales listing** written in **Burmese**
  from an account's own facts — collector level, current/highest rank, skins
  owned/total, collection points, notable skins, recall effects, and price.
- **Two engines (so it always works):**
  - **Gemini (real AI):** when a free `GEMINI_API_KEY` is set in `.env`, the
    backend calls Google's Gemini and asks for a natural Burmese post. No SDK —
    it uses the Python standard library (`urllib`), so nothing extra to install.
  - **Built-in template (fallback):** with no key (or if the API call fails), a
    Burmese template fills in the same facts. The demo works out of the box;
    adding a key later upgrades it to a real LLM with no code change.
- **Review & save:** the text appears in an **editable** box on the account page.
  The seller can fix anything, then **Save draft** or **Approve**. It's stored in
  the `listings` table (one per account, `language = 'my'`, status
  draft/approved/posted). A **Copy** button grabs the text for pasting.
- **Files/Tools used:**
  - Backend: new `app/listing.py` (facts → prompt → Gemini, plus the template);
    `Listing` model; `ListingOut`/`ListingGenerated`/`ListingSave` schemas;
    endpoints `POST /accounts/{id}/listing/generate`, `GET /accounts/{id}/listing`,
    `PUT /accounts/{id}/listing`; `GEMINI_API_KEY` / `GEMINI_MODEL` in `.env.example`.
  - Frontend: `generateListing`/`getListing`/`saveListing` in `api.ts`; a
    **"Sales listing (Burmese) — AI"** card on the account editor with a Generate
    button, editable text, Gemini/Template + draft/approved badges, and Save/Approve/Copy.
- **Result:** ✅ Tested end-to-end in the browser (template path): Generate fills
  a clean Burmese post for the real account; Save draft persisted it to the
  `listings` table (status `draft`). Gemini path is wired and activates the moment
  a free key is added.
- **Note:** Telegram auto-posting of the approved listing is Phase 8.

---

### Phase 6/7 refinement — Badge-first skin tiers + layered fallback
- **Date:** 2026-12-05
- **What we did:** Made the skin tier/collab labels in the listing far more
  accurate by reading the **badge printed on each skin card** as the source of
  truth, with a layered fallback only when a badge is unreadable.
- **The problem it fixed:** earlier the listing sometimes showed the wrong tier
  (e.g. "Roger Epic" or a plain "Grand") because it leaned on stale saved data and
  the catalog's guess. The seller's rule: **write exactly what the card shows** —
  `Hero Name (Tier or Collab)`, e.g. `Balmond (Collector Titans)`, `Karina (KOF)`.
- **How it works now (the order):**
  1. **OCR badge** — read the full two-line badge off the card (e.g. "COLLECTOR
     TITANS"), with fuzzy matching so garbled collab names still resolve
     (e.g. a mangled "Street Fighter"). This is the source of truth.
  2. **CSV** (`skins_catalog.csv`) — if the badge is unclear, look the skin up by
     name to get its collab/event or tier.
  3. **PDF reference** (`skins_reference.csv`, parsed from the catalog PDF) — a
     second independent name→tag source when the CSV misses.
  4. **AI knowledge** — only for a still-unknown skin; otherwise the listing says
     "⚠️ Please verify" rather than guess.
- **Files/Tools used:** `backend/app/skins_reader.py` (full-banner badge capture +
  fuzzy match), `backend/app/listing.py` (the `_resolve` layered resolver +
  known/unknown prompt blocks), `backend/app/catalog.py` (restored `load_reference`
  / `match_reference`), `backend/app/data/skins_reference.csv` (1,133 skins) built
  by `backend/scripts/ingest_reference_pdf.py`, and `data/skin_badges.txt`.
- **Result:** ✅ Verified on a real 18-skin account: every skin resolved to the
  correct label (e.g. `Karina (KOF)` and `Aamon (Soul Vessel)` from CSV,
  `Balmond (Collector Titans)` from the OCR badge) — nothing fell to "Please verify".
- **Notes:** a few stylized emblems (like an anniversary "10th") still can't be
  read cleanly off the card; those are left honest (unreadable) rather than guessed.
  Committed as `e4e746c`.

---

### Phase 8 — Telegram Posting (direct from backend, no n8n)
- **Date:** 2026-12-05
- **What we did:** Added one-click **publishing of an approved listing to a
  Telegram channel** — the listing text **plus the account's screenshots** — right
  from the account page.
- **Why no n8n:** the original plan used n8n (a separate workflow app) as the
  middle-man. But the backend already calls the Gemini API directly, so it posts to
  Telegram the same way — with Python's standard library. Result: **one less
  service to run**, posting logic stays in our codebase, and we fully control the
  Burmese text + photo album. n8n would only pay off for drag-and-drop workflows or
  posting to many platforms at once.
- **How it works:**
  - The seller writes/generates a listing (Phase 7), clicks **✓ Approve**, then the
    **✈ Publish to Telegram** button lights up.
  - The backend sends the account's screenshots as a photo **album**
    (`sendMediaGroup`). The listing text rides as the caption on the first photo
    when it fits (Telegram's limit is 1024 chars); if it's longer, the text is sent
    as its own follow-up message so nothing is cut off. No screenshots → plain text.
  - After posting, the listing's status is set to **posted** and the button shows
    "Posted to Telegram ✓".
- **Files/Tools used:**
  - Backend: new `backend/app/telegram.py` (Bot API client — multipart upload for
    photos, all via stdlib `urllib`, no new packages); `POST
    /accounts/{id}/listing/publish` in `main.py` (checks the listing is approved and
    Telegram is configured, posts, marks it posted); `TELEGRAM_BOT_TOKEN` /
    `TELEGRAM_CHAT_ID` read from `backend/.env`.
  - Frontend: `publishListing()` in `api.ts`; the Publish button + handler on the
    account page (enabled only after Approve; surfaces backend errors as a toast).
- **Setup (one-time, done by the seller):**
  1. Create a bot with **@BotFather** → get the **bot token**.
  2. **Add the bot to your channel as an admin** with "Post Messages" permission
     (this works with any existing channel — no need to make a new one).
  3. Put `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` (either `@channel_username` or
     the numeric `-100…` id) in `backend/.env`, then restart the backend.
- **Result:** ✅ Code complete and wired end-to-end. Configured live with bot
  `@mlbbselling_bot` and channel `@mlbbtestchannel`; verified via Telegram's API
  that the bot is a channel admin with post permission and the backend loads the
  config. The route is auth-protected (403 without login). Final proof is clicking
  Publish in the app.
- **Notes:** `backend/.env` (holding the bot token) stays gitignored — never
  committed. Logging the post to `activity_log` (step 8.5) is deferred as a
  nice-to-have. Committed as `ab15dde`.

---

### Phase 9 — AI Customer Chatbot (Telegram, grounded on the live DB)
- **Date:** 2026-12-06
- **What we did:** Built a **customer-facing Telegram chatbot** that answers buyer
  questions — stock checks ("what accounts do you have?"), account info ("which
  has the most Collector skins?"), and recommendations ("Mythic rank with many
  skins") — using **only the live database**. It never invents accounts and never
  shows a Reserved/Sold (or draft) account as available.
- **How it stays honest (grounding):**
  1. Python reads the DB and keeps **only** accounts with `status = 'Available'`
     and not a draft (`available_accounts()`). This hard filter lives in code, so
     Reserved/Sold rows never reach the AI or the customer (step 9.6).
  2. Those real rows are turned into a short "ACCOUNTS DATA" block — including
     each account's rank, skins owned, collection points, price, **per-tier skin
     counts** (Collector/Legend/Grand/Lucky Box/Epic/Collab) and notable skins.
  3. **Gemini** phrases a friendly Burmese reply using ONLY that block, told never
     to invent anything. With no Gemini key (or on failure) a plain built-in
     summary of the same rows is sent instead — so it always answers (step 9.5).
- **Why one grounded answer instead of three hard-coded functions:** stock /
  info / recommend (9.2–9.4) are all "read the available accounts and answer" —
  the grounded LLM handles all three from the same real-data block, which is
  simpler and more natural than three fixed query functions.
- **How it runs:** it **long-polls** Telegram (`getUpdates`), so no public URL or
  webhook is needed — ideal for local dev. It reuses the existing
  `@mlbbselling_bot` (the publisher bot can also receive customer DMs); set
  `TELEGRAM_CUSTOMER_BOT_TOKEN` in `.env` to use a separate bot instead. Only
  private chat messages are answered — channel posts (our own listings) are
  ignored.
- **Files/Tools used:**
  - `backend/app/chatbot.py` — the whole feature: `available_accounts()` (the
    guardrail), `_account_block()` + `_tier_counts()` (real-data context),
    `answer()` (grounded Gemini, with a rule-based fallback), and the long-poll
    `run()` loop. Reuses `telegram._call` (Bot API) and `listing._generate_gemini`
    / `listing._select_skins` — no new packages.
- **How to run it:** DB up + `TELEGRAM_BOT_TOKEN` in `backend/.env`, then from
  `backend/`: `python -m app.chatbot`. Message the bot on Telegram to chat.
- **Result:** ✅ Tested against the live DB. With one Available account (#22), the
  bot answered "which has the most Collector/Legend skins, any Mythic?" correctly:
  it reported the real Collector count (3) and collab count (7), named the real
  skins, confirmed Mythic 98 (peak Mythic 100), and **honestly said there were no
  Legend skins** rather than inventing any. `getUpdates` polling verified with the
  live bot token.
- **Notes:** the Available-only rule is enforced in Python, not trusted to the
  LLM, so a Reserved/Sold account can never leak even if the model is prompted to.
  Gemini output is occasionally imperfect (a stray non-Burmese character now and
  then) — harmless and varies per call.

---

### Phase 9 refinement — keyword/skin search, pictures, seller alerts
- **Date:** 2026-12-06
- **What changed (seller's request):** the bot should behave like a real shop
  assistant, not a catalog:
  - The customer asks for a **skin by keyword** ("Paquito KOF ပါတဲ့ account
    ရှိလား?"). If an Available account has it → confirm and show **that one**
    account. If they then say **"ပုံ"** → send **all** of that account's photos.
  - If no account has that skin → say so politely and **do NOT list / push** the
    other available accounts.
  - If the customer wants to **buy**, or the bot is **unsure** how to answer →
    notify the **seller (human)** and tell the customer a person will help.
- **How it works now:** Python tokenises the message and matches the terms against
  each Available account's owned skins (hero / skin name / badge), so Burmese
  sentences still resolve the English skin term (e.g. "...KOF..." → `kof`). Gemini
  phrases the reply for the ONE matched account (told never to mention another
  account); a template is the fallback. Pictures are sent straight to the
  customer's chat as photo albums (`sendMediaGroup`, batches of 10). The bot
  remembers the last account per chat, so "ပုံ" after a search knows which one.
- **Files/Tools used:** rewrote `backend/app/chatbot.py` — `_find_by_keywords()`,
  `_found_reply()`, `_account_photo_paths()` / `_send_photos()`, `_notify_seller()`,
  and an intent router (buy → picture → search). New env vars documented in
  `backend/.env.example`: `TELEGRAM_CUSTOMER_BOT_TOKEN` (optional separate bot) and
  `TELEGRAM_SELLER_CHAT_ID` (where buy/help alerts go — message @userinfobot to
  get your id).
- **Result:** ✅ Tested on the live DB: "Paquito KOF" / "Aamon Soul Vessel" both
  resolved to the right account; a non-existent skin returned a clean "we don't
  have it" with no inventory pushed; a Burmese sentence correctly yielded the skin
  term; the matched account had 7 photos ready to send; the Gemini reply described
  only that one account and invited "ပုံ".
- **Note:** seller alerts need `TELEGRAM_SELLER_CHAT_ID` set; without it the
  customer still gets the "a human will help" reply but no alert is delivered
  (logged). Next up is **Phase 11** (multi-user, bring-your-own bot + onboarding,
  UI redesign) — see STEPS.md.

---

### Phase 9 refinement 2 — live human handoff (same chat)
- **Date:** 2026-12-06
- **What changed (seller's request):** when a buyer says they want to buy, the
  seller must be able to continue in the **same** Telegram chat as the buyer —
  not message them from a separate account. So the bot now does a **live
  handoff**: it relays messages both ways so a human finishes the deal in one
  place, and the buyer never leaves @mlbbselling_bot.
- **How it works:**
  1. Buyer says "ဝယ်မယ်/buy" → the bot marks that chat as **handed off** and
     sends the seller an alert tagged with the buyer's id, e.g. `[id:12345]`.
  2. The seller **swipe-replies** to that alert; the bot sends the seller's words
     straight to the buyer (so it looks like one continuous chat).
  3. While handed off, every further buyer message is **relayed to the seller**
     and the bot stays silent (the human is in control).
  4. The seller sends **/end** (reply to the buyer's message, or `/end 12345`) →
     the bot resumes for that buyer.
  - The "unsure" alert is tagged the same way, so the seller can jump into any
    chat by replying. Price questions ("ဈေးဘယ်လောက်") are NOT treated as "buy",
    so the bot still answers those itself.
- **Files/Tools used:** `backend/app/chatbot.py` — `_handoff` set (live chats),
  `_handle_seller()` (routes the seller's replies / `/end`, maps a reply to its
  buyer via the `[id:…]` tag), and seller/handoff routing at the top of
  `_handle_update`. Reuses `TELEGRAM_SELLER_CHAT_ID` (set to the seller's id).
- **Result:** ✅ Tested offline end-to-end with a stubbed Telegram API: buy →
  handoff + tagged alert; seller reply → delivered to the buyer; buyer follow-up
  → relayed to the seller; `/end` → handoff cleared and both sides notified.
- **Note:** handoff state is in memory, so a bot restart ends any live chats
  (the bot simply resumes answering) — fine for this single-seller stage; it
  would move to the database in the Phase 11 multi-user build.

---

### Phase 9 refinement 3 — seller can read the buyer↔bot chat history
- **Date:** 2026-12-06
- **What changed (seller's request):** when the bot hands a chat over, the seller
  could only see the latest "wants to buy" line — not what the buyer and the bot
  had already said. Now the seller can see the **whole conversation**.
- **How it works:**
  1. The bot keeps a short rolling transcript of each buyer's chat in memory —
     every buyer message, every bot reply, and (once a human takes over) the
     seller's own replies, tagged 👤 buyer / 🤖 bot / 🧑‍💼 seller.
  2. The **buy** and **unsure** alerts now include a `🗒️ အရင် ပြောခဲ့တာများ`
     section with the last few lines, so the seller sees the context at a glance.
  3. The seller can pull the **full** transcript any time with **/history** —
     reply to the buyer's alert, or `/history 12345`.
- **Files/Tools used:** `backend/app/chatbot.py` — `_history` dict (capped at
  `HISTORY_MAX=30` per buyer), `_log()` / `_transcript()` helpers, a local
  `reply()` wrapper that logs each bot reply, the `/history` command in
  `_handle_seller()`, and the transcript block in the handoff alerts.
- **Result:** ✅ Tested offline with a stubbed Telegram API: the buy alert carried
  the earlier Q&A; `/history` returned the full transcript; after the seller
  replied, that line showed up in the transcript too.
- **Note:** the transcript is in memory (lost on a bot restart, like the handoff
  state) — it moves to the database in the Phase 11 multi-user build.

---

### Phase 11.1 — Per-user data isolation
- **Date:** 2026-12-06
- **What changed:** before, any logged-in seller could read, edit, or delete ANY
  account — the read endpoints had no login at all, and the write endpoints only
  checked "is logged in", never "is this YOURS". Now each seller sees and manages
  only their own data.
- **How it works:**
  1. One guard, `_owned_account(account_id, db, current_user)`, fetches the account
     and returns **404** unless it belongs to the caller (404, not 403, so we don't
     reveal that someone else's account exists). Every per-account endpoint — reads
     included — now goes through it.
  2. `GET /accounts` requires login and is filtered by `seller_id`, so the dashboard
     only ever lists your own accounts. The six read endpoints that were public
     (`/accounts`, `/accounts/{id}`, `…/images`, `…/skins`, `…/recall`, `…/listing`)
     now require a token.
  3. The frontend's GET helpers (`api.ts`) now send the `Authorization` header too.
- **Files/Tools used:** `backend/app/main.py` (the `_owned_account` guard + scoping
  on every account/image/skin/recall/listing endpoint), `frontend/src/lib/api.ts`
  (auth headers on the GETs).
- **Result:** ✅ Two-user test: a fresh user sees an empty dashboard, gets 404 on
  every path under someone else's account (`GET/PUT /accounts/22`, its skins,
  recall, listing, images), and can create + see only their own. No-token requests
  are rejected (403).
- **Note:** `/accounts/available` stays public on purpose — it's the buyer-facing
  "for sale" list, not seller data. Next: 11.2 (bring-your-own bot) and 11.3
  (in-app onboarding guide).

---

### Phase 11.2 — Bring-your-own bot (per-seller Telegram)
- **Date:** 2026-12-06
- **What changed:** the app used one shared bot/channel from `backend/.env`. Now
  each seller connects their OWN Telegram bot + channel in a **Settings** page, so
  their listings publish — and their buyer chatbot runs — under their own bot.
- **How it works:**
  1. New per-user columns on `users`: `telegram_bot_token`, `telegram_channel_id`,
     `telegram_seller_chat_id`. Applied by a self-running startup migration
     (`ADD COLUMN IF NOT EXISTS`) so existing databases upgrade with no manual step;
     fresh installs get them from `02-schema.sql`.
  2. Endpoints: `GET /settings/telegram` (returns the channel/alert id + whether a
     token is set and its **last 4 chars** — never the raw token), `PUT` to save
     (only the fields sent change; `""` clears one), `POST …/test` to verify the
     token + channel via Telegram's getMe / getChat.
  3. **Publishing** now posts with the seller's own bot + channel (falls back to the
     shared `.env` config if they haven't connected one). `telegram.publish()` takes
     an explicit `token`/`chat`; added `telegram.verify_bot()` for the test button.
  4. **Chatbot** is seller-aware: with `CHATBOT_SELLER_ID` set it uses that seller's
     saved token + alert id and filters `available_accounts()` to their accounts, so
     each seller runs their own instance (backward-compatible when unset).
  5. Frontend: a themed **/dashboard/settings** page (token is a password field, a
     Test button, a short 3-step BotFather guide), a Settings link in the dashboard
     header, and `api.ts` helpers.
- **Files/Tools used:** `backend/app/models.py`, `backend/app/main.py`
  (`_ensure_schema` + the three settings endpoints + publish wiring),
  `backend/app/telegram.py` (`verify_bot`, token/chat params), `backend/app/chatbot.py`
  (seller scoping), `database/init/02-schema.sql`, `frontend/src/lib/api.ts`,
  `frontend/src/app/dashboard/settings/page.tsx`, `frontend/src/app/dashboard/page.tsx`.
- **Result:** ✅ Tested the endpoints (save masks the token, partial update keeps it,
  `""` clears it, test reports a friendly failure for a bad token) and the UI
  end-to-end (sign up → Settings → save → "Connected", Test button enables).
- **Security note:** the bot token is stored in plaintext in the DB and is
  write-only over the API (never returned). Encrypting it at rest is a later
  hardening step. Next: 11.3 (fuller in-app onboarding guide).

---

### Phase 11.3 — In-app onboarding guide
- **Date:** 2026-12-06
- **What changed:** the Settings page had only a terse 3-line setup note. It now
  has a proper, friendly walkthrough so a non-technical seller can connect their
  bot alone — in both English and Burmese (the sellers are Burmese).
- **How it works:** a reusable `TelegramGuide` component renders a collapsible card
  (open until the seller is connected, then tucked away). Five numbered steps —
  create the bot with @BotFather, paste the token, add the bot to the channel as
  admin, get your chat id from @userinfobot, then Save + Test. Each step has an
  English line and a Burmese line. Niceties: clickable `t.me/BotFather` and
  `t.me/userinfobot` links (new tab), a copy button for the `/newbot` command, and
  an amber tip callout about the admin-permission and private-channel id gotchas.
- **Files/Tools used:** `frontend/src/components/TelegramGuide.tsx` (new), wired into
  `frontend/src/app/dashboard/settings/page.tsx` (replacing the old 3-line note).
- **Result:** ✅ Verified in the browser — the guide shows all five bilingual steps,
  the copy chip and Telegram links render, and it collapses once connected. This
  completes **Phase 11** (per-user isolation, bring-your-own bot, onboarding guide,
  grey+gold UI).

---

### Listing tweak — seller contact line
- **Date:** 2026-12-06
- **What changed:** every generated listing now ends with a **contact line** so
  buyers know who to message — the seller's own Telegram **@username** and their
  **bot's @username**, e.g. `📩 ဆက်သွယ်ရန် (Contact) — Seller - @kt_seller | Bot - @mlbbselling_bot`.
- **How it works:** a new per-user field `telegram_contact` (seller's @handle, set
  in Settings, normalised to a clean `@name`). `generate_listing()` appends the line
  deterministically as the LAST line of BOTH the Gemini and template output (not left
  to the AI), so it's always present and correct. The bot's @username is read live
  from the seller's token via `telegram.get_bot_username()` (getMe); nothing is added
  when neither handle is set.
- **Files/Tools used:** `backend/app/models.py`, `backend/app/main.py`
  (`telegram_contact` column + migration, `_norm_handle`, `_contact_line`, passed into
  generate), `backend/app/telegram.py` (`get_bot_username`), `backend/app/listing.py`
  (`_with_contact` + `contact` arg), `backend/app/schemas.py`, `frontend/src/lib/api.ts`,
  `frontend/src/app/dashboard/settings/page.tsx` (the @username field).
- **Result:** ✅ Tested: the line is appended last, the bot handle resolves from the
  live token, `@username` input is normalised (`@`, `t.me/` stripped), and nothing is
  added when unset.

---

### Cleanup — deployment prep (removed unused scaffolding)
- **Date:** 2026-12-06
- **What we did:** Removed parts of the project that were planned early on but
  that the finished app never actually uses, so the database is leaner and can
  deploy on **any** plain PostgreSQL (e.g. Neon) with no extensions.
- **What was removed (and why it was safe):**
  - **pgvector** — the vector extension + the `images.embedding vector(512)` column.
    The original Phase 6 plan was AI *image* search (CLIP vectors), but we built
    skin reading with **OCR + the skin catalog** instead, so no vectors are stored
    or queried anywhere in the code. Removed `database/init/01-extensions.sql`, the
    `embedding` column, and switched the Docker image from `pgvector/pgvector:pg16`
    to plain `postgres:16`.
  - **`heroes` table** — never mapped in `models.py`, never inserted or read. (The
    live hero data is the `hero_name` column on `skins` plus the catalog files
    `heroes.txt` / `skins_catalog.csv`, all kept.)
  - **`activity_log` table** — never mapped or used (posting is already tracked by
    the listing's `status`).
- **How we made sure nothing broke:** confirmed by search that no Python code,
  ORM model, raw SQL, or seed file touches `embedding`, `heroes`, or `activity_log`.
  All backend modules still import; `/health` returns 200; the running local DB and
  stack were left untouched (these changes only affect a **freshly created** DB).
- **Files/Tools used:** `database/init/01-extensions.sql` (deleted),
  `database/init/02-schema.sql`, `database/docker-compose.yml`,
  `database/README.md`, `backend/app/models.py`, `backend/app/main.py` (comment).
- **Current schema — 6 tables:** `users`, `accounts`, `skins`, `images`,
  `listings`, `account_recall`.
- **Result:** ✅ Done. Leaner schema, app behaviour unchanged, deploy-ready on plain Postgres.
- **Notes:** The existing local Docker database still has the old tables/column
  (harmless). To match the new schema exactly, recreate it from scratch
  (`docker compose down -v` then `up -d`) — only do this if you don't mind losing
  local test data.

---

## Quick Summary (updated as we go)

| Phase | Status | Notes |
|-------|--------|-------|
| Phase 0 — Tools & Setup | ✅ Done | On GitHub (kyawtunAI, private). Postman/VS Code optional for later |
| Phase 1 — Database | ✅ Done | PostgreSQL 16 in Docker; 6 tables; test data OK. (pgvector + unused `heroes`/`activity_log` tables removed 2026-12-06 — see Cleanup entry) |
| Phase 2 — Backend API | ✅ Done | FastAPI + SQLAlchemy; 6 endpoints tested OK; DB moved to port 5433 |
| Phase 3 — Website Login & Dashboard | ✅ Done | Dashboard + signup/login/logout (JWT + bcrypt); tested in browser |
| Phase 4 — Screenshot Upload | ✅ Done | Upload + gallery on account detail page; files served at /uploads |
| Phase 5 — OCR | ✅ Done | RapidOCR (no Tesseract install); reads level/rank/CP; seller can fix; tested 3 ways |
| Phase 6 — Read Skins, Recall & Rank | ✅ Done | Owned-only readers: skins (1,249-skin catalog), recall effects (with images), current + highest rank. Only bright (owned) items counted |
| Phase 7 — AI Listing Generator | ✅ Done | Generates a Burmese sales post from account facts; Gemini free API when GEMINI_API_KEY is set, built-in Burmese template otherwise; seller edits + saves (draft/approved) to the listings table |
| Phase 8 — Telegram Posting | ✅ Done | Publishes an approved listing (text + screenshots) to a Telegram channel straight from the backend (stdlib `urllib`, **no n8n**); sends a photo album, marks the listing `posted`. Configured with `@mlbbselling_bot` → `@mlbbtestchannel` |
| Phase 9 — Customer Chatbot | ✅ Done | Telegram bot (long-polling, `backend/app/chatbot.py`) answers buyer questions from the **live DB only**; Available-only guardrail in Python, Gemini phrases the Burmese reply from real rows, rule-based fallback. Reuses `@mlbbselling_bot` |
| Phase 9 — Customer Chatbot | ⬜ Not started | |
| Phase 10 — Docker, CI/CD, Deploy | ⬜ Not started | |

Status key: ⬜ Not started · 🟨 In progress · ✅ Done
