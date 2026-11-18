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

## Quick Summary (updated as we go)

| Phase | Status | Notes |
|-------|--------|-------|
| Phase 0 — Tools & Setup | ✅ Done | On GitHub (kyawtunAI, private). Postman/VS Code optional for later |
| Phase 1 — Database | ⬜ Not started | |
| Phase 2 — Backend API | ⬜ Not started | |
| Phase 3 — Website Login & Dashboard | ⬜ Not started | |
| Phase 4 — Screenshot Upload | ⬜ Not started | |
| Phase 5 — OCR | ⬜ Not started | |
| Phase 6 — Skin Recognition | ⬜ Not started | |
| Phase 7 — AI Listing Generator | ⬜ Not started | |
| Phase 8 — Telegram with n8n | ⬜ Not started | |
| Phase 9 — Customer Chatbot | ⬜ Not started | |
| Phase 10 — Docker, CI/CD, Deploy | ⬜ Not started | |

Status key: ⬜ Not started · 🟨 In progress · ✅ Done
