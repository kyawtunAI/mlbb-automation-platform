-- =====================================================================
--  SEED DATA: one test seller + one test account.
--  This proves the database works. You can delete this later.
-- =====================================================================

-- A test seller (password_hash is fake here; real hashing comes in Phase 3).
INSERT INTO users (username, email, password_hash, role)
VALUES ('test_seller', 'seller@example.com', 'fake_hash_for_testing', 'seller')
ON CONFLICT (username) DO NOTHING;

-- A test account owned by the test seller.
INSERT INTO accounts (seller_id, title, level, rank, collection_points, skin_count, price, currency, status, notes)
VALUES (
    (SELECT id FROM users WHERE username = 'test_seller'),
    'Mythic account - 120 skins',
    75,
    'Mythic',
    350,
    120,
    250000,
    'MMK',
    'Available',
    'This is a test account to check the database.'
);

-- A couple of test skins for that account.
INSERT INTO skins (account_id, hero_name, skin_name, rarity, verified)
VALUES
    ((SELECT id FROM accounts WHERE title = 'Mythic account - 120 skins' LIMIT 1), 'Gusion', 'Cosmic Gleam', 'Collector', true),
    ((SELECT id FROM accounts WHERE title = 'Mythic account - 120 skins' LIMIT 1), 'Ling',    'Blazing Fury',  'Legend',    true);
