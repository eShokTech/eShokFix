-- C4: cortes de caja y relación inmutable con movimientos.
CREATE TABLE IF NOT EXISTS cash_cuts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cut_type TEXT NOT NULL DEFAULT 'MANUAL',
    started_at TEXT,
    ended_at TEXT NOT NULL,
    created_by INTEGER,
    notes TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_cash_cuts_ended_at
    ON cash_cuts(ended_at);

CREATE TABLE IF NOT EXISTS cash_cut_movements (
    cut_id INTEGER NOT NULL,
    cash_movement_id INTEGER NOT NULL UNIQUE,
    PRIMARY KEY (cut_id, cash_movement_id),
    FOREIGN KEY (cut_id) REFERENCES cash_cuts(id) ON DELETE CASCADE,
    FOREIGN KEY (cash_movement_id) REFERENCES cash_movements(id) ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_cash_cut_movements_cut
    ON cash_cut_movements(cut_id);

CREATE TABLE IF NOT EXISTS cash_cut_pending_technical (
    cut_id INTEGER NOT NULL,
    service_order_id INTEGER NOT NULL,
    PRIMARY KEY (cut_id, service_order_id),
    FOREIGN KEY (cut_id) REFERENCES cash_cuts(id) ON DELETE CASCADE,
    FOREIGN KEY (service_order_id) REFERENCES service_orders(id) ON DELETE RESTRICT
);
