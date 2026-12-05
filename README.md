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

## How to follow this project

1. Open **`STEPS.md`** — this is the full plan, step by step.
2. Build the next unchecked step.
3. Write what you did in **`REPORT.md`**.
4. Tick the box in `STEPS.md`.
5. Repeat.

**Current status:** Phases 1–8 done (database, backend API, website login/dashboard,
screenshot upload, OCR, skin/recall/rank reading, AI Burmese listing generator, and
Telegram publishing). Next: Phase 9 — AI customer chatbot.
