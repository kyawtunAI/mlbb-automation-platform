# Moving the database to Neon (cloud PostgreSQL)

This is **Phase 1** of deployment: get the database running in the cloud and
prove the app works against it — *while still running the app locally*. Nothing
is deployed yet, so there is no risk. Your local Docker database stays untouched
as a fallback.

> The app no longer needs any PostgreSQL extension (pgvector was removed), so a
> plain Neon database works with zero special setup.

---

## Step 1 — Create the Neon project

1. Sign up at <https://neon.tech> (free tier is fine).
2. Create a project. Pick a region close to you / your buyers.
3. Create a database named **`mlbb`** (or keep the default and adjust the URL later).
4. On the project dashboard, copy the **connection string**. Use the one labelled
   **"Pooled connection"** (its host contains `-pooler`) — it is best for a web app.

Neon gives you something like:

```
postgresql://mlbb_owner:SECRET@ep-cool-name-123456-pooler.us-east-2.aws.neon.tech/mlbb?sslmode=require
```

---

## Step 2 — Turn it into the URL our app expects

Our backend uses SQLAlchemy + psycopg2, so change the **scheme** from
`postgresql://` to `postgresql+psycopg2://` and keep `?sslmode=require` at the end
(Neon refuses non-SSL connections):

```
postgresql+psycopg2://mlbb_owner:SECRET@ep-cool-name-123456-pooler.us-east-2.aws.neon.tech/mlbb?sslmode=require
```

Keep this string secret — it contains the password. It goes in an env var, never in Git.

---

## Step 3 — Load the tables into Neon (once)

Docker used to create the tables automatically; Neon will not. Load them by hand
**once**, in this order. The easiest way is Neon's web **SQL Editor**: open each
file below, copy its contents, paste into the editor, and run.

1. `database/init/02-schema.sql`   → users, accounts, skins, images, listings
2. `database/init/05-account-recall.sql` → account_recall

**Do NOT load `03-seed.sql`** — that inserts a fake test seller/account you don't
want in the real database.

Prefer the command line? With `psql` installed locally:

```powershell
psql "postgresql://mlbb_owner:SECRET@ep-...-pooler.us-east-2.aws.neon.tech/mlbb?sslmode=require" -f database/init/02-schema.sql
```
```powershell
psql "postgresql://mlbb_owner:SECRET@ep-...-pooler.us-east-2.aws.neon.tech/mlbb?sslmode=require" -f database/init/05-account-recall.sql
```

(The per-user Telegram columns are added automatically by the backend on startup,
so you don't load them by hand.)

Check it worked — you should see **6 tables**:

```powershell
psql "postgresql://...sslmode=require" -c "\dt"
```

---

## Step 4 — Point your LOCAL backend at Neon and test

This is the safety step: run the app you already have, locally, but against Neon.

1. In `backend/.env`, set:
   ```
   DATABASE_URL=postgresql+psycopg2://mlbb_owner:SECRET@ep-...-pooler.us-east-2.aws.neon.tech/mlbb?sslmode=require
   ```
2. Restart the backend.
3. Walk the full flow in the website: **sign up → create an account → upload a
   screenshot → run OCR → generate a listing**, and send the Telegram bot a
   message. (A brand-new Neon DB is empty, so you start by signing up.)

✅ **Gate:** if everything works, the database migration is proven. If anything
is wrong, just set `DATABASE_URL` back to your local Docker value — you've changed
nothing else.

---

## Notes / gotchas

- **Scale to zero:** on the free tier Neon "sleeps" when idle, so the first request
  after a pause can be slow. The backend already uses `pool_pre_ping=True`, which
  quietly reconnects — so you get a slow first request, not an error.
- **Keep the local Docker DB** for day-to-day development. Only your *deployed*
  app needs to point at Neon. Many people keep local = Docker, cloud = Neon.
- **Never commit the Neon URL.** It lives in `backend/.env` locally and in
  Railway's environment variables in the cloud.
