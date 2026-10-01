-- D1: productos vendibles y líneas históricas de POS Normal.
ALTER TABLE inventory_items
    ADD COLUMN sale_price REAL NOT NULL DEFAULT 0;

CREATE INDEX IF NOT EXISTS idx_inventory_items_sale_price
    ON inventory_items(sale_price);

CREATE TABLE IF NOT EXISTS normal_sale_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    financial_operation_id INTEGER NOT NULL,
    inventory_item_id INTEGER NOT NULL,
    sku TEXT NOT NULL DEFAULT '',
    product_name TEXT NOT NULL,
    quantity REAL NOT NULL,
    unit_price REAL NOT NULL,
    unit_cost REAL NOT NULL DEFAULT 0,
    line_total REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (financial_operation_id) REFERENCES financial_operations(id) ON DELETE CASCADE,
    FOREIGN KEY (inventory_item_id) REFERENCES inventory_items(id),
    CHECK (quantity > 0),
    CHECK (unit_price >= 0),
    CHECK (unit_cost >= 0),
    CHECK (line_total >= 0)
);

CREATE INDEX IF NOT EXISTS idx_normal_sale_items_operation
    ON normal_sale_items(financial_operation_id);

CREATE INDEX IF NOT EXISTS idx_normal_sale_items_inventory
    ON normal_sale_items(inventory_item_id);
