# MLBB Account Automation Platform

An AI-powered platform to help MLBB account sellers **manage accounts, automate sales listings, and talk to customers** — using Computer Vision, OCR, an AI chatbot, and workflow automation.

---

## What it does

**Seller side**
1. Seller uploads account screenshots.
2. AI reads the account info (OCR) and detects skins (Computer Vision).
3. AI writes a Burmese sales listing.
4. Seller reviews and approves.
5. The listing is posted to Telegram automatically.

**Customer side**
- An AI chatbot answers customer questions using the **live database only**.
- It checks stock, gives account info, and recommends available accounts.
- It never shows Reserved or Sold accounts as Available.

---

## Project Structure

```
Portfolio Project 2/
├── frontend/            # Next.js website / dashboard (Phase 3)
├── backend/             # Python + FastAPI API — includes OCR, skin/recall
│   │                    #   reading, AI listing, and Telegram posting
│   ├── app/             # application code + data/ (catalogs, badge lists)
│   └── scripts/         # dev-only tools (e.g. rebuild the reference CSV)
├── database/            # PostgreSQL + pgvector (Phase 1)
├── uploads/             # Local image storage (dev only, gitignored)
├── docs/                # Documentation
├── STEPS.md             # Master step-by-step checklist
└── REPORT.md            # Progress report (what we built and why)
```

---

## Tech Stack

| Technology | Purpose |
|------------|---------|
| Next.js | Web dashboard |
| Python + FastAPI | Backend API |
| OpenCV | Image processing |
| CLIP / DINOv2 | Skin recognition |
| OCR (RapidOCR) | Read account info |
| PostgreSQL + pgvector | Database & image search |
| ~~n8n~~ | *(planned for workflow automation; replaced by direct backend posting in Phase 8)* |
| LLM (Gemini) | Chatbot & listing generator |
| Telegram Bot API | Publishing listings & customer communication (called directly from the backend) |
| Docker | Deployment |
| GitHub Actions | CI/CD |
| Prometheus + Grafana | Monitoring |

---

## Running the app (local development)

The app has **3 parts** and they must start **in this order**. Open **Docker
Desktop** first and wait until its whale icon stops animating (the engine is
ready), then run each command below in its **own** terminal and leave it running.

**1. Database** (PostgreSQL in Docker — port 5433)
```powershell
docker compose -f "C:\Users\kyawt\Desktop\Portfolio Project 2\database\docker-compose.yml" up -d
```

**2. Backend API** (FastAPI — port 8000)
```powershell
cd "C:\Users\kyawt\Desktop\Portfolio Project 2\backend"; .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**3. Frontend website** (Next.js — port 3000)
```powershell
cd "C:\Users\kyawt\Desktop\Portfolio Project 2\frontend"; npm run dev
```

Then open **http://localhost:3000** in your browser.

**4. Customer chatbot** (optional — Telegram, Phase 9)
```powershell
cd "C:\Users\kyawt\Desktop\Portfolio Project 2\backend"; .\.venv\Scripts\python.exe -m app.chatbot
```
Needs the database running and `TELEGRAM_BOT_TOKEN` in `backend/.env`. It
long-polls Telegram, so no public URL is needed — just message the bot to chat.

**Notes**
- The **database must be running before the backend** — otherwise the backend
  can't connect to it and exits.
- Keep the backend and frontend terminals open while you use the app; closing
  them stops the servers.
- To stop everything: close the backend + frontend terminals, then stop the
  database with
  `docker compose -f "...\database\docker-compose.yml" down` (your data stays
  safe in the Docker volume).
- First run needs setup once: `pip install -r backend/requirements.txt` into
  `backend/.venv`, `npm install` in `frontend/`, and the secrets in
  `backend/.env` (copy from `backend/.env.example`).

---

## How to follow this project

1. Open **`STEPS.md`** — this is the full plan, step by step.
2. Build the next unchecked step.
3. Write what you did in **`REPORT.md`**.
4. Tick the box in `STEPS.md`.
5. Repeat.

**Current status:** Phases 1–9 done (database, backend API, website login/dashboard,
screenshot upload, OCR, skin/recall/rank reading, AI Burmese listing generator,
Telegram publishing, and the AI customer chatbot). Next: Phase 10 — Docker, CI/CD,
monitoring, and deploy.
