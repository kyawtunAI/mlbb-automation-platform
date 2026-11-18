# database/

The **database** files: PostgreSQL + pgvector.

Holds:
- `docker-compose.yml` to run the database
- SQL files to create tables (users, accounts, skins, heroes, images, listings, activity_log)

The database is the **single source of truth**. The chatbot reads only from here.

We build this in **Phase 1** of `STEPS.md`.
