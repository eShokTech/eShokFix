-- Cliente / Fidelidad / Promociones
-- Reglas configurables por el taller y aplicación histórica inmutable.

CREATE TABLE IF NOT EXISTS promotions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,

    valid_from TEXT,
    valid_until TEXT,

    benefit_type TEXT NOT NULL,
    benefit_value REAL NOT NULL DEFAULT 0,

    min_purchase_amount REAL NOT NULL DEFAULT 0,
    min_completed_operations INTEGER NOT NULL DEFAULT 0,
    min_total_spend REAL NOT NULL DEFAULT 0,
    max_uses_per_client INTEGER,

    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (created_by) REFERENCES users(id),

    CHECK (benefit_type IN ('PERCENTAGE', 'FIXED')),
    CHECK (benefit_value >= 0),
    CHECK (min_purchase_amount >= 0),
    CHECK (min_completed_operations >= 0),
    CHECK (min_total_spend >= 0),
    CHECK (max_uses_per_client IS NULL OR max_uses_per_client > 0)
);

CREATE INDEX IF NOT EXISTS idx_promotions_active_dates
    ON promotions(active, valid_from, valid_until);

CREATE TABLE IF NOT EXISTS promotion_applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    promotion_id INTEGER NOT NULL,
    client_id INTEGER NOT NULL,
    financial_operation_id INTEGER NOT NULL,

    promotion_name TEXT NOT NULL,
    benefit_type TEXT NOT NULL,
    benefit_value REAL NOT NULL,
    discount_amount REAL NOT NULL DEFAULT 0,

    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (promotion_id) REFERENCES promotions(id),
    FOREIGN KEY (client_id) REFERENCES clients(id),
    FOREIGN KEY (financial_operation_id) REFERENCES financial_operations(id),

    CHECK (benefit_type IN ('PERCENTAGE', 'FIXED')),
    CHECK (benefit_value >= 0),
    CHECK (discount_amount >= 0),

    UNIQUE(financial_operation_id, promotion_id)
);

CREATE INDEX IF NOT EXISTS idx_promotion_applications_client
    ON promotion_applications(client_id, applied_at);

CREATE INDEX IF NOT EXISTS idx_promotion_applications_operation
    ON promotion_applications(financial_operation_id);

CREATE INDEX IF NOT EXISTS idx_promotion_applications_promotion
    ON promotion_applications(promotion_id, applied_at);
