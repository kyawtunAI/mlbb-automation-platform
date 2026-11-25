-- =====================================================================
--  Phase 6 — Recall effects that an account owns.
--  One row = one recall effect the seller confirmed for an account.
--  We keep a sample image so buyers can SEE what the effect looks like.
-- =====================================================================

CREATE TABLE IF NOT EXISTS account_recall (
    id          SERIAL PRIMARY KEY,
    account_id  INT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    effect_name TEXT NOT NULL,
    tier        TEXT,                     -- e.g. 'Epic'
    image_url   TEXT,                     -- e.g. /recall-images/fire_crown.png
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_account_recall_account ON account_recall(account_id);
