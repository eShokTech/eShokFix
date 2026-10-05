-- Fidelidad: condiciones de elegibilidad y aplicaciones históricas.
-- Las promociones conservan su propio apartado y sus propios beneficios.

CREATE TABLE IF NOT EXISTS fidelity_applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    financial_operation_id INTEGER NOT NULL,
    benefit_type TEXT NOT NULL,
    benefit_value REAL NOT NULL,
    discount_amount REAL NOT NULL DEFAULT 0,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (client_id) REFERENCES clients(id),
    FOREIGN KEY (financial_operation_id) REFERENCES financial_operations(id),

    CHECK (benefit_type IN ('PERCENTAGE', 'FIXED')),
    CHECK (benefit_value >= 0),
    CHECK (discount_amount >= 0),
    UNIQUE(financial_operation_id)
);

CREATE INDEX IF NOT EXISTS idx_fidelity_applications_client
    ON fidelity_applications(client_id, applied_at);
