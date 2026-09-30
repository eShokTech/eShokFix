-- C4: operación técnica real de una reparación.
-- Una reparación puede utilizar múltiples piezas y cantidades.
-- Los costos directos y datos técnicos pertenecen a la reparación,
-- no al cobro público.

CREATE TABLE IF NOT EXISTS repair_technical_operations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_order_id INTEGER NOT NULL UNIQUE,
    technician_user_id INTEGER,
    pricing_method TEXT NOT NULL DEFAULT 'DIRECT_COST',
    profit_value REAL NOT NULL DEFAULT 0,
    direct_cost_total REAL NOT NULL DEFAULT 0,
    profit_amount REAL NOT NULL DEFAULT 0,
    result_amount REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'OPEN',
    notes TEXT NOT NULL DEFAULT '',
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by INTEGER,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at TEXT,
    FOREIGN KEY (service_order_id) REFERENCES service_orders(id) ON DELETE CASCADE,
    FOREIGN KEY (technician_user_id) REFERENCES users(id),
    FOREIGN KEY (created_by) REFERENCES users(id),
    FOREIGN KEY (updated_by) REFERENCES users(id),
    CHECK (pricing_method IN ('DIRECT_COST', 'FIXED_PROFIT', 'PERCENTAGE_PROFIT')),
    CHECK (status IN ('OPEN', 'CLOSED')),
    CHECK (profit_value >= 0)
);

CREATE INDEX IF NOT EXISTS idx_repair_technical_operations_status
    ON repair_technical_operations(status);

CREATE TABLE IF NOT EXISTS repair_technical_costs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    technical_operation_id INTEGER NOT NULL,
    concept_type TEXT NOT NULL DEFAULT 'OTHER',
    label TEXT NOT NULL,
    amount REAL NOT NULL DEFAULT 0,
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (technical_operation_id) REFERENCES repair_technical_operations(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id),
    CHECK (amount >= 0)
);

CREATE INDEX IF NOT EXISTS idx_repair_technical_costs_operation
    ON repair_technical_costs(technical_operation_id);

-- 026 permitía solo una pieza por reparación. Se reemplaza esa unicidad
-- para conservar el histórico y permitir múltiples usos.
CREATE TABLE IF NOT EXISTS repair_part_usage_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_order_id INTEGER NOT NULL,
    source_type TEXT NOT NULL DEFAULT 'NONE',
    inventory_item_id INTEGER,
    quantity REAL NOT NULL DEFAULT 1,
    provider_name TEXT NOT NULL DEFAULT '',
    unit_cost REAL NOT NULL DEFAULT 0,
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (service_order_id) REFERENCES service_orders(id) ON DELETE CASCADE,
    FOREIGN KEY (inventory_item_id) REFERENCES inventory_items(id),
    FOREIGN KEY (created_by) REFERENCES users(id),
    CHECK (source_type IN ('NONE', 'INVENTORY', 'EXTERNAL')),
    CHECK (quantity > 0),
    CHECK (unit_cost >= 0),
    CHECK (
        (source_type = 'INVENTORY' AND inventory_item_id IS NOT NULL)
        OR (source_type = 'EXTERNAL' AND inventory_item_id IS NULL)
        OR (source_type = 'NONE' AND inventory_item_id IS NULL)
    )
);

INSERT INTO repair_part_usage_new
    (service_order_id, source_type, inventory_item_id, quantity, provider_name, unit_cost, created_by, created_at)
SELECT
    r.service_order_id,
    r.source_type,
    r.inventory_item_id,
    r.quantity,
    '',
    COALESCE(i.unit_cost, 0),
    r.created_by,
    r.created_at
FROM repair_part_usage r
LEFT JOIN inventory_items i ON i.id = r.inventory_item_id;

DROP TABLE repair_part_usage;
ALTER TABLE repair_part_usage_new RENAME TO repair_part_usage;

CREATE INDEX IF NOT EXISTS idx_repair_part_usage_order
    ON repair_part_usage(service_order_id);
CREATE INDEX IF NOT EXISTS idx_repair_part_usage_item
    ON repair_part_usage(inventory_item_id);
