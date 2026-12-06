# PROJECT STEPS — MLBB Account Automation Platform

This is our **master checklist** for the whole project, from start to finish.
We follow this file **step by step, from top to bottom**.

**How to use this file:**
- Each small step has a checkbox `[ ]`.
- When a step is done, change it to `[x]`.
- After finishing a step, we write its report in `REPORT.md`.
- Do **not** skip ahead. Finish one step, test it, then move to the next.

**Status meaning for accounts (remember this):**
`Available` = can be sold · `Reserved` = being bought · `Sold` = gone.
The chatbot must NEVER show Reserved or Sold as Available.

---

## PHASE 0 — Prepare Tools & Project Setup

- [ ] 0.1 Install VS Code (code editor) — *please confirm it's installed*
- [x] 0.2 Install Node.js (for the website / Next.js) — v24.13.0 ✅
- [x] 0.3 Install Python 3.11+ (for backend and AI) — v3.10.11 (works; upgrade to 3.11+ later if needed)
- [x] 0.4 Install Docker Desktop (to run the database easily) — v29.9.2 ✅
- [x] 0.5 Install Git and create a GitHub account — Git v2.56 installed, user config set ✅
- [ ] 0.6 Install Postman (to test the backend) — *needed in Phase 2, install before then*
- [x] 0.7 Create the project folder structure (frontend, backend, folders) ✅
- [x] 0.8 Create a GitHub repository and push the empty project — pushed to github.com/kyawtunAI/mlbb-automation-platform (private) ✅
- [x] 0.9 Add a `.gitignore` and a main `README.md` ✅

**Done when:** All tools installed and empty project is on GitHub.
**Local setup is done. Remaining: confirm VS Code, install Postman later, and push to GitHub.**

---

## PHASE 1 — Database (The Heart of the Project)

- [x] 1.1 Write a `docker-compose.yml` to run PostgreSQL ✅
- [x] 1.2 Start the database with Docker ✅ (container `mlbb_postgres`)
- [x] 1.3 Add the `pgvector` extension (for image search later) ✅ (v0.8.7)
      → **REMOVED 2026-12-06:** the final app reads skins via OCR + catalog, not
      image vectors, so pgvector is no longer used. DB is now plain `postgres:16`.
- [x] 1.4 Design the tables (users, accounts, skins, heroes, images, listings, activity_log) ✅
      → **Cleanup 2026-12-06:** the unused `heroes` and `activity_log` tables were
      removed (no code ever used them). Current tables: `users`, `accounts`,
      `skins`, `images`, `listings`, `account_recall`.
- [x] 1.5 Create the tables in the database ✅ (now **6 tables**, auto-created on first start)
- [x] 1.6 Add one fake account by hand to test the database ✅ (seed: test account + 2 skins)

**Done when:** Database runs and you can add/read a fake account. ✅ DONE

---

## PHASE 2 — Backend API (No AI Yet)

- [x] 2.1 Set up a Python + FastAPI project ✅ (backend/app + venv)
- [x] 2.2 Connect the backend to the PostgreSQL database ✅ (SQLAlchemy, port 5433)
- [x] 2.3 Create endpoint: `POST /accounts` (add an account) ✅
- [x] 2.4 Create endpoint: `GET /accounts` (list all accounts) ✅
- [x] 2.5 Create endpoint: `GET /accounts/available` (only Available) ✅
- [x] 2.6 Create endpoint: `PUT /accounts/{id}` (update status) ✅
- [x] 2.7 Test every endpoint ✅ (tested via automated requests + built-in /docs page; Postman optional)

**Done when:** You can create and read accounts through the API. ✅ DONE
**Bonus:** invalid status values (e.g. "Banana") are automatically rejected (HTTP 422).

---

## PHASE 3 — Website: Login & Dashboard

- [x] 3.1 Set up a Next.js project ✅ (Next.js 16 + Tailwind v4)
- [x] 3.2 Build the Login and Signup pages for sellers ✅
- [x] 3.3 Add user authentication (secure login) ✅ (JWT token + bcrypt password hashing)
- [x] 3.4 Build the Dashboard page (table showing all accounts) ✅
- [x] 3.5 Build a form to manually add an account (level, rank, price) ✅
- [x] 3.6 Add buttons to change status (Available / Reserved / Sold) ✅

**Done when:** A seller can log in and manage accounts by hand. ✅ DONE
**This is now a usable product:** sign up → log in → manage accounts → log out, all tested in the browser.

---

## PHASE 4 — Screenshot Upload

- [x] 4.1 Add an upload button on the website ✅ (on each account's detail page)
- [x] 4.2 Save uploaded images to storage (local folder first) ✅ (uploads/ folder)
- [x] 4.3 Link each image to its account in the database ✅ (images table)
- [x] 4.4 Show uploaded screenshots next to the account ✅ (gallery on detail page)

**Done when:** Seller uploads screenshots and sees them saved. ✅ DONE

---

## PHASE 5 — OCR (Read Text from Screenshots) — First Easy AI

- [x] 5.1 Choose an OCR tool (Tesseract or OCR API) ✅ (RapidOCR — pip only, no Tesseract install, runs offline)
- [x] 5.2 Read account level from a screenshot ✅
- [x] 5.3 Read rank from a screenshot ✅ (matches the 10 MLBB ranks; longest name wins)
- [x] 5.4 Read collection points from a screenshot ✅
- [x] 5.5 Auto-fill the account form with these numbers ✅ (editable boxes on the account page)
- [x] 5.6 Let the seller correct any mistakes ✅ (fix the boxes, then "Save to account")

**Done when:** Upload a screenshot → level and rank fill in automatically. ✅ DONE
**This is your first AI feature:** the computer reads the screenshot and fills the form for you.

---

## PHASE 6 — Read Skins, Recall Effects & Rank (OCR + Catalog)

> **Big change (why this is easier):** The game's Collection screen already shows
> each skin's **name as text** (and the hero + rarity badge). The Recall Effect
> screen shows effect names as text too. So we don't need to recognise 1000+ skin
> *pictures* — we **read the names with OCR** (built in Phase 5) and match them to
> a simple **text list** of all skins. No image dataset, no training.
>
> We removed the earlier image-matching (CLIP) approach for this reason. Reading
> text scales to all 1000+ skins and to new skins automatically.

- [x] 6.1 Build the **skins catalog** ✅ — **1,249 skins across 133 heroes** (`data/skins_catalog.csv`: `skin_name, hero, rarity, series`). Built from your final list, then a completeness pass recovered 34 real skins it had dropped (e.g. Vulcan Lionheart, several Miya skins). `acquisition` column removed (not needed for selling). `heroes.txt` auto-built; `GET /catalog/stats` reports totals.
- [x] 6.2 Build the **recall-effects catalog with sample images** ✅ — `data/recall_effects.csv` (effect, tier, image, source) holds the 9 Epic recall effects, each with a **sample image** (cropped from your screenshot) so buyers recognise it by look. Served at `/recall-images/...`, listed by `GET /catalog/recall`. Add more tiers/effects as rows.
- [x] 6.3 Seller turns ON the **"Owned"** filter, screenshots a Collection page, uploads it ✅ (the website tells them to)
- [x] 6.4 OCR reads the **skin names, hero names, and rarity** from the screenshot ✅ — and keeps **only OWNED skins**: a greyed-out (not-owned) hero name is dim, so it's skipped (brightness check). Bright = owned, grey = not owned.
- [x] 6.5 **Match** each read skin to the catalog ✅ — pairs skin↔hero, fixes small OCR spelling mistakes (e.g. "Codename Storm" → "Codename - Storm"), fills rarity, removes duplicates
- [x] 6.6 Save the owned skins to the account, **count** them (updates `skin_count`), seller reviews with tick-boxes ✅
- [x] 6.7 Read owned **recall effects** from a screenshot ✅ — OCR + recall catalog; keeps **only OWNED (bright) effects** (greyed-out ones skipped). Each is shown **with its sample image**; seller confirms and saves. Stored in `account_recall` and shown (with images) on the account.
- [x] 6.8 Read **current rank + highest rank** ✅ — account now stores both (`rank` + `highest_rank`); current rank auto-reads via OCR (Phase 5), highest rank is a quick pick with a best-effort auto-read; both show on the account ("Mythic (peak Mythical Glory)"). (Auto-reading "highest" will be sharpened once a profile screenshot is provided.)

**Done when:** Seller uploads the collection + profile screenshots → the system
lists the owned skins (with a total count), the owned recall effects, and the
account's current + highest rank → the seller confirms. ✅ DONE

> How to get the catalogs (no image collecting): skin and recall-effect **names**
> are facts, available from MLBB community wikis and open datasets. We compile them
> into a text list (CSV / table). New skins = add a few text rows. No retraining.

---

## PHASE 7 — AI Listing Generator ✅

- [x] 7.1 Connect an LLM to the backend (Gemini free API; built-in Burmese
      template fallback when no key is set)
- [x] 7.2 Send the account data (rank, skins, recall, price) to the LLM
- [x] 7.3 Generate a Burmese sales description
- [x] 7.4 Let the seller review and edit the listing (editable on the account page)
- [x] 7.5 Save the approved listing to the database (draft / approved status)

**Done when:** Click a button → nice Burmese listing text appears. ✅

---

## PHASE 8 — Telegram Posting ✅

> **Change of plan (no n8n needed):** the original plan routed posting through
> **n8n** (a separate workflow app). But the backend already talks to the Gemini
> API directly, so we post to Telegram the same way — straight from the backend
> with Python's standard library (`urllib`). This means **one less service to run**,
> the posting logic stays in our own codebase, and there's full control over the
> Burmese text + photo album. n8n would only be worth it for drag-and-drop
> workflows or fanning out to many platforms at once — not needed here.

- [x] 8.1 Create a Telegram Bot with BotFather ✅ (bot `@mlbbselling_bot`; token in `backend/.env`)
- [x] 8.2 ~~Install and run n8n~~ → **replaced** by a direct Telegram client in the backend (`backend/app/telegram.py`, stdlib `urllib`) ✅
- [x] 8.3 On "Publish" → send listing text + screenshots to the Telegram channel ✅ (media group: caption on the first photo, or a follow-up message when the text is over Telegram's 1024-char caption limit)
- [x] 8.4 After posting, mark the listing **posted** automatically ✅ (listing `status` → `posted`, shown on the account page)
- [x] 8.5 Log the posting action in `activity_log` — **dropped** (the `activity_log` table was removed in the 2026-12-06 cleanup; the listing `status` already records that it was posted)

**Done when:** Approve a listing → click Publish → it posts to Telegram. ✅
**Setup (one-time):** add the bot as a channel **admin**, then set `TELEGRAM_BOT_TOKEN`
and `TELEGRAM_CHAT_ID` in `backend/.env` and restart the backend.

---

## PHASE 9 — AI Customer Chatbot

> Rule: the chatbot reads the REAL database only. It never invents accounts.
> It must never show Reserved or Sold accounts as Available.

- [x] 9.1 Connect a chatbot to Telegram (customer side) ✅ (`backend/app/chatbot.py`, long-polls `getUpdates` — no webhook/public URL needed; reuses `@mlbbselling_bot`, or set `TELEGRAM_CUSTOMER_BOT_TOKEN` for a dedicated bot)
- [x] 9.2 Keyword/skin search: "Paquito KOF ပါတဲ့ account ရှိလား?" → if an Available account has it, confirm + show THAT one account ✅
- [x] 9.3 Send pictures on request: "ပုံ"/"picture" → send ALL of that account's screenshots ✅
- [x] 9.4 If it does NOT exist → say so politely and do **NOT** push/list the other available accounts ✅
- [x] 9.5 Wants to buy, or bot unsure → **live handoff**: the seller takes over the SAME chat and the bot relays messages both ways, so the deal continues in one place with a human — the buyer never leaves the bot or talks to another account ✅ (`TELEGRAM_SELLER_CHAT_ID`; seller replies to the tagged alert, `/end` hands back to the bot)
- [x] 9.6 Make sure answers use only live DB data AND never show Reserved/Sold/draft ✅ (`available_accounts()` filters `status = 'Available'` AND not a draft — those rows never reach the AI or the customer)
- [x] 9.7 Seller can read the **buyer↔bot chat history** ✅ — the bot keeps a short per-buyer transcript (👤 buyer / 🤖 bot / 🧑‍💼 seller); the buy/unsure alerts show the recent lines, and **/history** (reply to the alert, or `/history 12345`) shows the full one

**How it works:** Python matches the query terms against each Available account's
owned skins (hero/name/badge), so "Paquito KOF" finds the right account. Gemini
phrases the Burmese reply for the ONE matched account (template fallback, no key).
It never lists the inventory — it only answers about the account the customer named.

**Done when:** A customer asks for a skin → bot shows the matching account (and its
pictures on request), or says we don't have it — without pushing other accounts. ✅
**Run it:** from `backend/`, `python -m app.chatbot` (needs the DB running and
`TELEGRAM_BOT_TOKEN` in `.env`; set `TELEGRAM_SELLER_CHAT_ID` to get buy/help alerts).

---

## PHASE 10 — Docker, CI/CD, Monitoring & Deploy

- [ ] 10.1 Put website, backend, and database into Docker containers
- [ ] 10.2 Set up GitHub Actions for auto-test and auto-deploy (CI/CD)
- [ ] 10.3 Add Prometheus + Grafana for monitoring
- [ ] 10.4 Deploy the whole platform to a cloud server
- [ ] 10.5 Final testing of the live platform

**Done when:** The whole platform runs online, auto-deploys, and you can watch its health.

---

## PHASE 11 — Make it a real multi-user product (planned)

> Turn the single-seller tool into a SaaS many sellers can sign up for and use
> with their OWN Telegram bot and channel. Requested after Phase 9.

- [x] 11.1 **Per-user data isolation** ✅ — every account/skin/listing/image belongs
      to the logged-in seller; a seller can only see and manage their OWN data. All
      per-account endpoints go through an `_owned_account()` guard (reads now require
      login too), and `GET /accounts` is filtered by `seller_id`. Foreign access
      returns 404. Verified with a two-user test.
- [x] 11.2 **Bring-your-own bot** ✅ — a **Settings** page where each seller saves
      their own bot token + channel + alert chat id (stored per user; the token is
      write-only — the API never sends it back, only its last 4 chars). Publishing
      posts with the seller's OWN bot + channel, and a **Test connection** button
      checks the setup (getMe/getChat). The chatbot is seller-aware: with
      `CHATBOT_SELLER_ID` set it uses that seller's token and only their accounts,
      so each seller runs their own instance.
- [x] 11.3 **Onboarding guide in the app** ✅ — a bilingual (English + Burmese),
      5-step walkthrough on the Settings page: create a bot with @BotFather, add it
      to your channel as admin, get your chat id from @userinfobot, save + test.
      Clickable Telegram links, a copy button for `/newbot`, and an admin-permission
      tip — so a non-technical seller can follow it alone. (`TelegramGuide.tsx`)
- [x] 11.4 **Full UI redesign** ✅ — dark grey + gold theme across the whole app
      (home, login/signup, dashboard, new-account flow, account editor). Centralised
      in `globals.css` shared classes; no plain-white pages left.

**Done when:** A new seller can sign up, connect their own bot + channel by
following the in-app guide, and manage only their own accounts — on a polished,
gaming-styled UI.

---

## Progress Tracker (Phase Level)

- [ ] Phase 0 — Tools & Setup
- [x] Phase 1 — Database ✅
- [x] Phase 2 — Backend API ✅
- [x] Phase 3 — Website Login & Dashboard ✅
- [x] Phase 4 — Screenshot Upload ✅
- [x] Phase 5 — OCR ✅
- [x] Phase 6 — Read Skins, Recall & Rank (OCR + catalog) ✅
- [x] Phase 7 — AI Listing Generator ✅
- [x] Phase 8 — Telegram Posting ✅ (direct from backend, no n8n)
- [x] Phase 9 — Customer Chatbot ✅ (keyword/skin search, pictures, seller alerts, Available-only)
- [x] Phase 10 — Deploy ✅ (Railway backend + chatbot worker, Neon DB, Vercel frontend; repo-root Dockerfile build, persistent /data volume, CORS locked to the Vercel domain)
- [x] Phase 11 — Multi-user product ✅ (per-user data isolation, bring-your-own bot, in-app onboarding guide, grey+gold UI redesign)
- [x] Phase 12 — Multi-user chatbot ✅ (`backend/app/chatbot_supervisor.py` runs one Telegram bot per seller's saved token; auto start when a seller adds a token, restart on change, stop on removal — one deployment serves every seller)

---

**Minimum usable product = Phases 0 to 5.** After that, you already have something real to show.
