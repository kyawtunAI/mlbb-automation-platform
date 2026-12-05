# n8n/ — (not used)

This folder was reserved for **workflow automation with n8n**, originally planned
to post approved listings to Telegram.

**We did not use n8n.** In Phase 8 the Telegram posting was built **directly into
the backend** (`backend/app/telegram.py`) using Python's standard library, the same
way the backend already calls the Gemini API. That keeps the posting logic in our
own codebase and means one less service to run.

n8n would only be worth adding later if we wanted:
- drag-and-drop workflows editable without touching code, or
- fanning one listing out to many platforms at once (Telegram + Discord + email…).

See **Phase 8** in `STEPS.md` / `REPORT.md` for how posting actually works.
