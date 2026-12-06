# Deployment guide — Railway (backend + chatbot) + Neon (database) + Vercel (frontend)

A careful, one-step-at-a-time plan. **Rule: deploy one piece, prove it works,
then move on.** Your local setup keeps working the whole time, and every step is
reversible.

```
   Browser ──> Vercel (Next.js frontend)
                   │  calls the API
                   ▼
            Railway: FastAPI web service  ──>  Neon (PostgreSQL)
                   │  (shares a persistent disk for /uploads)
            Railway: chatbot worker       ──>  Telegram
```

| Piece | Where it runs | Why |
|-------|---------------|-----|
| Database | **Neon** | managed Postgres, free tier, auto backups |
| Backend API (FastAPI) | **Railway web service** | always-on server, enough RAM for OCR |
| Chatbot (long-polling) | **Railway worker** | must run 24/7, separate from the web server |
| Uploads (screenshots) | **Railway persistent volume** | survives restarts (local disk does NOT) |
| Frontend (Next.js) | **Vercel** | the natural home for Next.js |

---

## Phase 1 — Database on Neon
See **`database/NEON_SETUP.md`**. Do this first and verify it locally before
deploying anything. Keep the final `postgresql+psycopg2://…?sslmode=require` URL
handy — Railway needs it.

---

## Phase 0 prep — already done in the code
- `UPLOAD_DIR` is now an **env var**. In Railway, set it to the mounted volume
  path (e.g. `/data/uploads`) so uploaded screenshots survive restarts.
- The frontend API address is already an env var (`NEXT_PUBLIC_API_URL`).

### Generate a production SECRET_KEY (do NOT reuse the dev one)
Run this locally and paste the output into Railway as `SECRET_KEY`:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## Phase 2 + 3 — Deploy the backend web service (Railway)

1. Create a Railway project → **Deploy from GitHub repo** → pick this repo.
2. Set the service **root directory** to `backend`.
3. **Build + start are automatic** — the repo now includes the config:
   - `backend/Procfile` → start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
     (Railway provides `$PORT`; nothing to type).
   - `backend/nixpacks.toml` → installs `libgl1` + `libglib2.0-0` so OCR
     (opencv) doesn't crash with `libGL.so.1` at runtime.
   - `backend/.python-version` → pins Python 3.11.
   - `backend/requirements.txt` → installed automatically.
4. **Add a persistent volume** and mount it at `/data`. Then set `UPLOAD_DIR=/data/uploads`.
5. **Environment variables** (Railway → Variables):

   | Variable | Value |
   |----------|-------|
   | `DATABASE_URL` | your Neon `postgresql+psycopg2://…?sslmode=require` |
   | `SECRET_KEY` | the value you generated above |
   | `UPLOAD_DIR` | `/data/uploads` |
   | `GEMINI_API_KEY` | your Gemini key (or leave blank to use the template) |
   | `GEMINI_MODEL` | `gemini-3.5-flash-lite` |
   | `TELEGRAM_BOT_TOKEN` | shared/default bot token (sellers can also use their own) |
   | `TELEGRAM_CHAT_ID` | default channel (optional) |
   | `TELEGRAM_SELLER_CHAT_ID` | default seller alert id (optional) |
   | `TELEGRAM_SELLER_CONTACT` | default `@username` (optional) |

6. Deploy. ✅ **Gate:** visit `https://<your-backend>.up.railway.app/health` → `{"status":"ok"}`,
   and `/catalog/stats` returns numbers. **The chatbot is not running yet.**
7. ✅ **Uploads gate:** sign up via the deployed API, upload a screenshot, then
   redeploy/restart the service and confirm the image still loads. (If it vanishes,
   the volume/`UPLOAD_DIR` is not wired correctly — fix before going further.)

---

## Phase 4 — Deploy the chatbot as a SECOND Railway service (worker)

1. In the same Railway project, add **another service** from the same repo, root
   directory `backend` again.
2. **Start command:**
   ```
   python -m app.chatbot
   ```
3. Give it the **same environment variables** as the backend (at least
   `DATABASE_URL` + the Telegram vars). Optionally `CHATBOT_SELLER_ID` to scope it
   to one seller.
4. It does **not** need the web port or the uploads volume.

> ⚠️ **CRITICAL — only ONE process may poll a given bot token.**
> Telegram long-polling returns `409 Conflict` if two instances poll the same
> bot. So when this cloud worker goes live, **stop your local chatbot**
> (`python -m app.chatbot` on your laptop). For local testing while the cloud bot
> runs, use a *separate* test bot token locally.

✅ **Gate:** message the bot on Telegram → it replies.

---

## Phase 5 — Deploy the frontend (Vercel)

1. Import the repo on Vercel, set the **root directory** to `frontend`.
2. Environment variable:
   | Variable | Value |
   |----------|-------|
   | `NEXT_PUBLIC_API_URL` | `https://<your-backend>.up.railway.app` |
3. Deploy. ✅ **Gate:** open the site, log in, load the dashboard, upload, and
   generate a listing end-to-end.

### Then tighten security (after it works)
- In `backend/app/main.py`, change CORS `allow_origins=["*"]` to your exact Vercel
  URL(s), e.g. `allow_origins=["https://your-app.vercel.app"]`, and redeploy.

---

## Rollback / safety
- **Database:** set `DATABASE_URL` back to the local Docker value — nothing else changes.
- **Services:** Railway lets you roll back to a previous deploy, or pause a service.
- **Local dev always works:** none of this touches your Docker stack or local `.env`.

## Order summary
1. Neon DB + verify locally (`database/NEON_SETUP.md`)
2. Backend web service on Railway + persistent volume → verify `/health` + uploads
3. Chatbot worker on Railway (stop the local one!) → verify it replies
4. Frontend on Vercel → verify end-to-end
5. Tighten CORS
