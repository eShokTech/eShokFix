-- C4/D1 Bloque A: infraestructura financiera base.
-- Estas tablas representan operaciones, pagos y movimientos monetarios.

CREATE TABLE IF NOT EXISTS financial_operations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation_number TEXT NOT NULL UNIQUE,
    operation_type TEXT NOT NULL,
    service_order_id INTEGER,
    client_id INTEGER,
    currency_code TEXT NOT NULL DEFAULT 'MXN',
    subtotal REAL NOT NULL DEFAULT 0,
    discount REAL NOT NULL DEFAULT 0,
    total REAL NOT NULL DEFAULT 0,
    advance_recognized REAL NOT NULL DEFAULT 0,
    final_payment REAL NOT NULL DEFAULT 0,
    total_paid REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'OPEN',
    created_by INTEGER,
    closed_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    closed_at TEXT,

    FOREIGN KEY (service_order_id)
        REFERENCES service_orders(id),
    FOREIGN KEY (client_id)
        REFERENCES clients(id),
    FOREIGN KEY (created_by)
        REFERENCES users(id),
    FOREIGN KEY (closed_by)
        REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_financial_operations_order
    ON financial_operations(service_order_id);
CREATE INDEX IF NOT EXISTS idx_financial_operations_client
    ON financial_operations(client_id);
CREATE INDEX IF NOT EXISTS idx_financial_operations_status
    ON financial_operations(status);
CREATE INDEX IF NOT EXISTS idx_financial_operations_created_at
    ON financial_operations(created_at);

CREATE TABLE IF NOT EXISTS financial_payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    financial_operation_id INTEGER NOT NULL,
    payment_method TEXT NOT NULL,
    currency_code TEXT NOT NULL DEFAULT 'MXN',
    received_amount REAL NOT NULL DEFAULT 0,
    applied_amount REAL NOT NULL DEFAULT 0,
    exchange_rate REAL NOT NULL DEFAULT 1,
    reference TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (financial_operation_id)
        REFERENCES financial_operations(id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_financial_payments_operation
    ON financial_payments(financial_operation_id);
CREATE INDEX IF NOT EXISTS idx_financial_payments_method
    ON financial_payments(payment_method);

CREATE TABLE IF NOT EXISTS cash_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    financial_operation_id INTEGER,
    movement_type TEXT NOT NULL,
    payment_method TEXT,
    currency_code TEXT NOT NULL DEFAULT 'MXN',
    amount REAL NOT NULL DEFAULT 0,
    reference TEXT,
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (financial_operation_id)
        REFERENCES financial_operations(id),
    FOREIGN KEY (created_by)
        REFERENCES users(id)
);

CREATE INDEX IF NOT EXISTS idx_cash_movements_operation
    ON cash_movements(financial_operation_id);
CREATE INDEX IF NOT EXISTS idx_cash_movements_created_at
    ON cash_movements(created_at);
