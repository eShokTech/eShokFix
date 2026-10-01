CREATE TABLE IF NOT EXISTS inventory_price_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inventory_item_id INTEGER NOT NULL,
    old_price REAL NOT NULL DEFAULT 0,
    new_price REAL NOT NULL,
    changed_by INTEGER,
    reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (inventory_item_id) REFERENCES inventory_items(id)
);

CREATE INDEX IF NOT EXISTS idx_inventory_price_history_item
    ON inventory_price_history(inventory_item_id, created_at);

CREATE INDEX IF NOT EXISTS idx_inventory_price_history_created
    ON inventory_price_history(created_at);
