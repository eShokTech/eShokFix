-- C4: reparar instalaciones donde la migración 042 ya quedó registrada
-- antes de que se incorporara SUPPLIER al CHECK de repair_part_usage.
-- La reconstrucción es deliberadamente idempotente respecto al esquema actual.

PRAGMA foreign_keys = OFF;

CREATE TABLE repair_part_usage_supplier_fix (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_order_id INTEGER NOT NULL,
    source_type TEXT NOT NULL DEFAULT 'NONE',
    inventory_item_id INTEGER,
    quantity REAL NOT NULL DEFAULT 1,
    provider_name TEXT NOT NULL DEFAULT '',
    unit_cost REAL NOT NULL DEFAULT 0,
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    piece_name TEXT NOT NULL DEFAULT '',
    usage_type TEXT NOT NULL DEFAULT 'PART',
    repair_item_id INTEGER,
    FOREIGN KEY (service_order_id) REFERENCES service_orders(id) ON DELETE CASCADE,
    FOREIGN KEY (inventory_item_id) REFERENCES inventory_items(id),
    FOREIGN KEY (created_by) REFERENCES users(id),
    CHECK (source_type IN ('NONE', 'INVENTORY', 'EXTERNAL', 'SUPPLIER')),
    CHECK (quantity > 0),
    CHECK (unit_cost >= 0),
    CHECK (
        (source_type = 'INVENTORY' AND inventory_item_id IS NOT NULL)
        OR (source_type IN ('EXTERNAL', 'SUPPLIER') AND inventory_item_id IS NULL)
        OR (source_type = 'NONE' AND inventory_item_id IS NULL)
    )
);

INSERT INTO repair_part_usage_supplier_fix (
    id, service_order_id, source_type, inventory_item_id, quantity,
    provider_name, unit_cost, created_by, created_at, piece_name,
    usage_type, repair_item_id
)
SELECT
    id, service_order_id, source_type, inventory_item_id, quantity,
    provider_name, unit_cost, created_by, created_at, piece_name,
    usage_type, repair_item_id
FROM repair_part_usage;

DROP TABLE repair_part_usage;
ALTER TABLE repair_part_usage_supplier_fix RENAME TO repair_part_usage;

CREATE INDEX IF NOT EXISTS idx_repair_part_usage_order
    ON repair_part_usage(service_order_id);
CREATE INDEX IF NOT EXISTS idx_repair_part_usage_item
    ON repair_part_usage(inventory_item_id);
CREATE INDEX IF NOT EXISTS idx_repair_part_usage_usage_type
    ON repair_part_usage(usage_type);

PRAGMA foreign_keys = ON;
