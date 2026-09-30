-- C4: inventario técnico y consumo definitivo de piezas.
-- No existe reserva de inventario en expediente. La existencia se descuenta
-- únicamente al cierre definitivo del POS Técnico.

CREATE TABLE IF NOT EXISTS inventory_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT NOT NULL DEFAULT '',
    name TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'GENERAL',
    stock REAL NOT NULL DEFAULT 0,
    minimum_stock REAL NOT NULL DEFAULT 0,
    unit_cost REAL NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (stock >= 0),
    CHECK (minimum_stock >= 0),
    CHECK (unit_cost >= 0),
    CHECK (active IN (0, 1))
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_inventory_items_sku
    ON inventory_items(sku)
    WHERE sku <> '';
CREATE INDEX IF NOT EXISTS idx_inventory_items_active
    ON inventory_items(active);
CREATE INDEX IF NOT EXISTS idx_inventory_items_name
    ON inventory_items(name);

CREATE TABLE IF NOT EXISTS inventory_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inventory_item_id INTEGER NOT NULL,
    movement_type TEXT NOT NULL,
    quantity REAL NOT NULL,
    stock_before REAL NOT NULL,
    stock_after REAL NOT NULL,
    reference TEXT,
    service_order_id INTEGER,
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (inventory_item_id) REFERENCES inventory_items(id),
    FOREIGN KEY (service_order_id) REFERENCES service_orders(id),
    CHECK (quantity > 0),
    CHECK (movement_type IN ('ENTRADA', 'SALIDA', 'AJUSTE'))
);

CREATE INDEX IF NOT EXISTS idx_inventory_movements_item
    ON inventory_movements(inventory_item_id);
CREATE INDEX IF NOT EXISTS idx_inventory_movements_order
    ON inventory_movements(service_order_id);

CREATE TABLE IF NOT EXISTS repair_part_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_order_id INTEGER NOT NULL UNIQUE,
    source_type TEXT NOT NULL DEFAULT 'NONE',
    inventory_item_id INTEGER,
    quantity REAL NOT NULL DEFAULT 1,
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (service_order_id) REFERENCES service_orders(id) ON DELETE CASCADE,
    FOREIGN KEY (inventory_item_id) REFERENCES inventory_items(id),
    CHECK (source_type IN ('NONE', 'INVENTORY', 'EXTERNAL')),
    CHECK (quantity > 0),
    CHECK (
        (source_type = 'INVENTORY' AND inventory_item_id IS NOT NULL)
        OR (source_type = 'EXTERNAL' AND inventory_item_id IS NULL)
        OR (source_type = 'NONE' AND inventory_item_id IS NULL)
    )
);

CREATE INDEX IF NOT EXISTS idx_repair_part_usage_item
    ON repair_part_usage(inventory_item_id);
