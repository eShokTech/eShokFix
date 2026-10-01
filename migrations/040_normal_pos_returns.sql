-- D1: devoluciones de productos del POS Normal.
CREATE TABLE IF NOT EXISTS normal_sale_returns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_financial_operation_id INTEGER NOT NULL,
    return_financial_operation_id INTEGER NOT NULL,
    client_id INTEGER,
    reason TEXT NOT NULL DEFAULT '',
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (original_financial_operation_id) REFERENCES financial_operations(id),
    FOREIGN KEY (return_financial_operation_id) REFERENCES financial_operations(id),
    FOREIGN KEY (client_id) REFERENCES clients(id)
);

CREATE TABLE IF NOT EXISTS normal_sale_return_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    return_id INTEGER NOT NULL,
    original_sale_item_id INTEGER NOT NULL,
    inventory_item_id INTEGER NOT NULL,
    sku TEXT NOT NULL DEFAULT '',
    product_name TEXT NOT NULL,
    quantity REAL NOT NULL,
    unit_price REAL NOT NULL,
    line_total REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (return_id) REFERENCES normal_sale_returns(id) ON DELETE CASCADE,
    FOREIGN KEY (original_sale_item_id) REFERENCES normal_sale_items(id),
    FOREIGN KEY (inventory_item_id) REFERENCES inventory_items(id),
    CHECK (quantity > 0),
    CHECK (unit_price >= 0),
    CHECK (line_total >= 0)
);

CREATE INDEX IF NOT EXISTS idx_normal_sale_returns_original
    ON normal_sale_returns(original_financial_operation_id);
CREATE INDEX IF NOT EXISTS idx_normal_sale_return_items_return
    ON normal_sale_return_items(return_id);
CREATE INDEX IF NOT EXISTS idx_normal_sale_return_items_sale_item
    ON normal_sale_return_items(original_sale_item_id);
