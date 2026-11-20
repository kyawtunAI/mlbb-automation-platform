# frontend/

The **website / dashboard**, built with **Next.js 16** (App Router) + **Tailwind CSS v4**.

This is what sellers see and use.

## What is built (Phase 3)
- **Home page** (`/`) — welcome page with a button to the dashboard.
- **Dashboard** (`/dashboard`) — lists all accounts, shows summary counts,
  lets you add a new account, and change each account's status.

## Folders
- `src/app/` — the pages (Next.js App Router)
- `src/components/` — reusable UI pieces (table, add form)
- `src/lib/api.ts` — all the functions that talk to the backend API

## Run it
1. Make sure the database and backend API are running (see the project `REPORT.md`).
2. Install packages (first time only):
   ```
   npm install
   ```
3. Start the website:
   ```
   npm run dev
   ```
4. Open **http://localhost:3000**

## Settings
Copy `.env.example` to `.env.local` and set `NEXT_PUBLIC_API_URL`
(the address of the backend API, default `http://127.0.0.1:8000`).

## Still to come
- Login / Signup pages and user authentication (Phase 3, next part).
