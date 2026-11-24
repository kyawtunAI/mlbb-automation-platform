-- =====================================================================
--  Phase 6 — Skin Recognition: the REFERENCE skin library.
--
--  This table is our "memory" of known skins. Each row is ONE reference
--  picture of a known skin, plus its AI fingerprint (embedding).
--
--  When a seller uploads a skin screenshot, we make its fingerprint and
--  ask this table: "which saved skin is closest?" — that is our guess.
--
--  Growing the library = just INSERT more rows here. No retraining ever.
-- =====================================================================

CREATE TABLE IF NOT EXISTS skin_library (
    id         SERIAL PRIMARY KEY,
    skin_name  TEXT NOT NULL,            -- e.g. "Lightborn Granger"
    hero_name  TEXT,                     -- e.g. "Granger"
    rarity     TEXT,                     -- e.g. 'Epic', 'Legend', 'Collector'
    file_path  TEXT NOT NULL,            -- where the reference image is saved
    embedding  vector(512) NOT NULL,     -- the AI fingerprint (512 numbers)
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- We search this table by "closest fingerprint". While the library is small
-- (a few hundred rows), an exact search is fast and simple, so we do NOT add
-- a special pgvector index yet. We can add an ivfflat/hnsw index later when
-- the library grows large.
