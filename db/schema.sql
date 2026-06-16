CREATE TABLE IF NOT EXISTS holdings (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol         TEXT NOT NULL UNIQUE,
    coingecko_id   TEXT NOT NULL,
    quantity       REAL NOT NULL,
    avg_buy_price  REAL NOT NULL,
    last_updated   TEXT DEFAULT (datetime('now'))
);

INSERT OR IGNORE INTO holdings (symbol, coingecko_id, quantity, avg_buy_price) VALUES
    ('BTC', 'bitcoin',  0.5,  42000.0),
    ('ETH', 'ethereum', 3.0,  2200.0),
    ('SOL', 'solana',   20.0, 95.0);
