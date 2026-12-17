# K-Era MLBB — AI Account Automation for Sellers

An AI-powered platform that helps Mobile Legends (MLBB) account sellers **manage
accounts, auto-generate sales listings, and answer buyers 24/7** — using OCR, a
built-in skin catalog, an LLM, and Telegram bots. Listings and the customer
chatbot are written in Burmese.

**Live demo:** https://mlbbautomation.k-era.dev — API at https://api.mlbbautomation.k-era.dev

---

## What it does

**Seller side**
1. Seller signs up and uploads account screenshots.
2. The backend reads the account automatically — level, rank, peak rank and
   collection points via **OCR**, and which **skins / recall effects the account
   owns** by matching against a built-in catalog (owned items only).
3. An **LLM (Gemini)** writes a Burmese sales listing from those real facts, with
   a built-in template fallback when no API key is set.
4. The seller reviews/edits, approves, and publishes to their Telegram channel —
   listing text + screenshots — straight from the backend.

**Customer side**
- A **Telegram chatbot** answers buyers using the **live database only**.
- It searches the seller's **Available** accounts for the asked-about skin,
  describes the matching account, and sends its screenshots on request.
- Reserved / Sold / draft accounts are never shown (guardrail enforced in code).
- When it can't answer, or a buyer wants to buy, it hands off to the seller and
  relays the chat in the same conversation.

**Multi-user**
- Each seller connects **their own** Telegram bot from the app (Settings →
  Telegram). A supervisor process runs **one chatbot per seller** automatically —
  starting, restarting, and stopping bots as sellers add or change their tokens.

---

## Tech stack

| Area | Technology |
|------|-----------|
| Frontend | Next.js (App Router) + Tailwind CSS — hosted on **Vercel** |
| Backend API | Python + **FastAPI**, SQLAlchemy |
| Database | **PostgreSQL** — **Neon** (cloud) in production, Docker locally |
| OCR / vision | RapidOCR (ONNX) + OpenCV — account text + owned-skin detection |
| Skin / recall data | Built-in catalog, owned-only matching (no external model) |
| AI text | **Gemini** LLM for Burmese listings + chatbot phrasing (template fallback) |
| Messaging | **Telegram Bot API** (stdlib `urllib`) — publishing + customer chatbot |
| Build / hosting | **Docker** image built by **Railway** (backend + chatbot worker) |
| Auth | JWT + bcrypt password hashing |

---

## Architecture (production)

```
   Buyer (Telegram)            Seller (browser)
         │                           │
         ▼                           ▼
   chatbot worker       Vercel — mlbbautomation.k-era.dev
    (Railway)                (Next.js frontend)
         │                           │
         │                           ▼
         └──────▶  FastAPI backend — api.mlbbautomation.k-era.dev
                          (Railway, Docker)
                                     │
                                     ▼
                          PostgreSQL  (Neon, cloud)
```

- A **`Dockerfile`** + **`railway.json`** in **`backend/`** build the backend image
  (Railway's Root Directory for the service is `backend`).
- The **backend** service serves the API and uploaded screenshots (persistent
  Railway volume mounted at `/data`).
- The **chatbot worker** service runs `app.chatbot_supervisor`, which launches one
  Telegram bot per seller.
- The **frontend** on Vercel (custom domain **`mlbbautomation.k-era.dev`**) talks
  to the backend via `NEXT_PUBLIC_API_URL`, which points at the backend's custom
  domain **`api.mlbbautomation.k-era.dev`**; CORS is locked to the frontend domain.

---

## Project structure

```
├── frontend/          # Next.js website / seller dashboard
├── backend/
│   ├── app/           # FastAPI app: auth, OCR, skin/recall readers, listing,
│   │   │              #   chatbot, chatbot_supervisor, Telegram
│   │   └── data/      # skin + recall catalogs
│   ├── scripts/       # dev-only catalog builder
│   ├── Dockerfile     # builds the backend image (used by Railway)
│   └── railway.json   # forces the Dockerfile builder
└── database/          # PostgreSQL schema (init/*.sql) + local docker-compose
```

---

## Run locally

Requires **Docker Desktop**, **Python 3.11**, and **Node.js**. Run each part in
its own terminal, from the project root. (Virtual-env paths below use Windows
`\.venv\Scripts\`; on macOS/Linux use `.venv/bin/`.)

**1. Database** — PostgreSQL in Docker
```bash
docker compose -f database/docker-compose.yml up -d
```

**2. Backend API** — http://127.0.0.1:8000
```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt          # first run only
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

**3. Frontend** — http://localhost:3000
```bash
cd frontend
npm install                                            # first run only
npm run dev
```

**4. Customer chatbot** — optional, Telegram
```bash
cd backend
.venv\Scripts\python -m app.chatbot                    # single bot
```

Copy `backend/.env.example` → `backend/.env` and fill in your values
(`DATABASE_URL`, `SECRET_KEY`, and optionally `GEMINI_API_KEY` and
`TELEGRAM_BOT_TOKEN`). Start the database before the backend.

---

## Status

**Live** — frontend on Vercel, backend + chatbot worker on Railway, database on
Neon. Implemented: login/dashboard, screenshot upload, OCR, owned
skin/recall/rank reading, AI Burmese listing generator, Telegram publishing, and
a multi-user customer chatbot (one bot per seller).
