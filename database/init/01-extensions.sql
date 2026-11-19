-- Turn ON the pgvector add-on.
-- This gives PostgreSQL the power to store and search image "vectors"
-- (used later for skin recognition in Phase 6).

CREATE EXTENSION IF NOT EXISTS vector;
