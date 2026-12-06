-- =====================================================================
--  MLBB Account Automation Platform — Database Tables (Schema)
--  Simple explanation is written above each table.
-- =====================================================================


-- ---------------------------------------------------------------------
-- USERS: the sellers and admins who log in to the dashboard.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    username      TEXT UNIQUE NOT NULL,
    email         TEXT UNIQUE,
    password_hash TEXT NOT NULL,              -- we store a scrambled password, never the real one
    role          TEXT NOT NULL DEFAULT 'seller'  -- 'seller' or 'admin'
                  CHECK (role IN ('seller', 'admin')),
    -- Phase 11.2: each seller connects their OWN Telegram bot + channel.
    telegram_bot_token      TEXT,            -- from @BotFather (secret)
    telegram_channel_id     TEXT,            -- where listings post: @channel or -100…
    telegram_seller_chat_id TEXT,            -- seller's own chat id for buyer alerts
    telegram_contact        TEXT,            -- seller's own @username (buyers contact)
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- ---------------------------------------------------------------------
-- ACCOUNTS: one row = one MLBB account for sale.
-- The "status" column is very important for the chatbot.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS accounts (
    id                SERIAL PRIMARY KEY,
    seller_id         INT REFERENCES users(id) ON DELETE SET NULL,
    title             TEXT,                   -- short name, e.g. "Mythic 500 stars, 120 skins"
    level             INT,                    -- account level
    rank              TEXT,                   -- current rank
    highest_rank      TEXT,                   -- highest/peak rank ever reached
    collector_level   TEXT,                   -- e.g. 'Exalted Collector III'
    collection_points INT,                    -- collection / collector points
    skin_count        INT DEFAULT 0,          -- how many skins this account OWNS
    total_skins       INT,                    -- total skins released (e.g. 1165)
    price             NUMERIC(12,2),          -- price amount
    currency          TEXT NOT NULL DEFAULT 'MMK',
    status            TEXT NOT NULL DEFAULT 'Available'
                      CHECK (status IN ('Available', 'Reserved', 'Sold')),
    is_draft          BOOLEAN NOT NULL DEFAULT false,  -- true = being created, hidden from the dashboard
    notes             TEXT,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- ---------------------------------------------------------------------
-- HEROES: which heroes an account owns (one row per hero per account).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS heroes (
    id         SERIAL PRIMARY KEY,
    account_id INT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    hero_name  TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- ---------------------------------------------------------------------
-- SKINS: which skins an account owns (one row per skin per account).
-- "verified" = the seller confirmed the AI's detection.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS skins (
    id         SERIAL PRIMARY KEY,
    account_id INT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    hero_name  TEXT,
    skin_name  TEXT NOT NULL,
    rarity     TEXT,                          -- e.g. 'Elite', 'Epic', 'Legend', 'Collector'
    verified   BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- ---------------------------------------------------------------------
-- IMAGES: the uploaded screenshots for each account.
-- "embedding" is the image's AI vector (filled in Phase 6 for skin search).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS images (
    id         SERIAL PRIMARY KEY,
    account_id INT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    file_path  TEXT NOT NULL,                 -- where the screenshot is saved
    image_type TEXT,                          -- e.g. 'profile', 'skins', 'rank'
    embedding  vector(512),                   -- AI vector (empty for now; used in Phase 6)
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- ---------------------------------------------------------------------
-- LISTINGS: the AI-written sales text for an account (Burmese, etc.).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS listings (
    id          SERIAL PRIMARY KEY,
    account_id  INT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    language    TEXT NOT NULL DEFAULT 'my',   -- 'my' = Burmese
    content     TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft', 'approved', 'posted')),
    approved_by INT REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- ---------------------------------------------------------------------
-- ACTIVITY_LOG: a history of actions (who did what and when).
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS activity_log (
    id         SERIAL PRIMARY KEY,
    user_id    INT REFERENCES users(id) ON DELETE SET NULL,
    account_id INT REFERENCES accounts(id) ON DELETE SET NULL,
    action     TEXT NOT NULL,                 -- e.g. 'created_account', 'posted_to_telegram'
    details    TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);


-- ---------------------------------------------------------------------
-- INDEXES: make common searches fast.
-- ---------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_accounts_status   ON accounts(status);
CREATE INDEX IF NOT EXISTS idx_skins_account      ON skins(account_id);
CREATE INDEX IF NOT EXISTS idx_skins_rarity       ON skins(rarity);
CREATE INDEX IF NOT EXISTS idx_heroes_account     ON heroes(account_id);
CREATE INDEX IF NOT EXISTS idx_images_account     ON images(account_id);
CREATE INDEX IF NOT EXISTS idx_listings_account   ON listings(account_id);

-- Note: the special pgvector index for image search is added in Phase 6,
-- after we have real image data to build it on.
