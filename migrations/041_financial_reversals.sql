-- C4: relación formal entre operaciones financieras originales y sus reversos.
CREATE TABLE IF NOT EXISTS financial_operation_reversals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_operation_id INTEGER NOT NULL UNIQUE,
    reversal_operation_id INTEGER NOT NULL UNIQUE,
    reason TEXT NOT NULL,
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (original_operation_id) REFERENCES financial_operations(id),
    FOREIGN KEY (reversal_operation_id) REFERENCES financial_operations(id),
    FOREIGN KEY (created_by) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_financial_reversals_reversal
    ON financial_operation_reversals(reversal_operation_id);
