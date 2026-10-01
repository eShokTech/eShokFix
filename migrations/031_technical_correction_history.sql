-- C4: historial inmutable de correcciones administrativas de POS Técnico.
-- Cada corrección conserva el estado anterior, el nuevo estado, usuario,
-- fecha/hora y motivo sin sobrescribir el evento original.

CREATE TABLE IF NOT EXISTS repair_technical_correction_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    technical_operation_id INTEGER NOT NULL,
    changed_by INTEGER NOT NULL,
    reason TEXT NOT NULL,
    old_value TEXT NOT NULL,
    new_value TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (technical_operation_id)
        REFERENCES repair_technical_operations(id) ON DELETE RESTRICT,
    FOREIGN KEY (changed_by)
        REFERENCES users(id) ON DELETE RESTRICT,
    CHECK (length(trim(reason)) > 0)
);

CREATE INDEX IF NOT EXISTS idx_repair_technical_correction_operation
    ON repair_technical_correction_history(technical_operation_id);

CREATE INDEX IF NOT EXISTS idx_repair_technical_correction_changed_by
    ON repair_technical_correction_history(changed_by);

CREATE INDEX IF NOT EXISTS idx_repair_technical_correction_created_at
    ON repair_technical_correction_history(created_at);
