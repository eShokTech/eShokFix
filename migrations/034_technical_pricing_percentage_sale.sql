-- C4: ampliar los métodos de rentabilidad de POS Técnico.
-- La tabla 027 fue creada antes de incorporar PERCENTAGE_SALE.
PRAGMA foreign_keys = OFF;

CREATE TABLE repair_technical_operations_new (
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
    CHECK (pricing_method IN (
        'DIRECT_COST',
        'FIXED_PROFIT',
        'PERCENTAGE_PROFIT',
        'PERCENTAGE_SALE'
    )),
    CHECK (status IN ('OPEN', 'CLOSED')),
    CHECK (profit_value >= 0)
);

INSERT INTO repair_technical_operations_new (
    id, service_order_id, technician_user_id, pricing_method,
    profit_value, direct_cost_total, profit_amount, result_amount,
    status, notes, created_by, created_at, updated_by, updated_at, closed_at
)
SELECT
    id, service_order_id, technician_user_id, pricing_method,
    profit_value, direct_cost_total, profit_amount, result_amount,
    status, notes, created_by, created_at, updated_by, updated_at, closed_at
FROM repair_technical_operations;

DROP TABLE repair_technical_operations;
ALTER TABLE repair_technical_operations_new RENAME TO repair_technical_operations;

CREATE INDEX IF NOT EXISTS idx_repair_technical_operations_status
    ON repair_technical_operations(status);

PRAGMA foreign_keys = ON;
