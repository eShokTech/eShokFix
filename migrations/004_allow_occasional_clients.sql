PRAGMA foreign_keys = OFF;

-- ============================================================
-- eShokFix - Migración 004
-- Permitir expedientes sin cliente registrado
-- ============================================================

CREATE TABLE service_orders_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    folio TEXT NOT NULL UNIQUE,

    client_id INTEGER,
    device_id INTEGER NOT NULL,

    failure_description TEXT,
    diagnosis TEXT,
    technician TEXT,

    status TEXT NOT NULL DEFAULT 'RECIBIDO',

    price REAL NOT NULL DEFAULT 0,
    advance REAL NOT NULL DEFAULT 0,
    balance REAL NOT NULL DEFAULT 0,

    payment_method TEXT,

    received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estimated_delivery_at TEXT,
    completed_at TEXT,
    delivered_at TEXT,

    notes TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    customer_name TEXT,
    customer_phone TEXT,

    public_token TEXT,
    include_qr INTEGER NOT NULL DEFAULT 0,

    FOREIGN KEY (client_id)
        REFERENCES clients(id),

    FOREIGN KEY (device_id)
        REFERENCES devices(id)
);


INSERT INTO service_orders_new (
    id,
    folio,
    client_id,
    device_id,
    failure_description,
    diagnosis,
    technician,
    status,
    price,
    advance,
    balance,
    payment_method,
    received_at,
    estimated_delivery_at,
    completed_at,
    delivered_at,
    notes,
    created_at,
    updated_at,
    customer_name,
    customer_phone,
    public_token,
    include_qr
)
SELECT
    id,
    folio,
    client_id,
    device_id,
    failure_description,
    diagnosis,
    technician,
    status,
    price,
    advance,
    balance,
    payment_method,
    received_at,
    estimated_delivery_at,
    completed_at,
    delivered_at,
    notes,
    created_at,
    updated_at,
    customer_name,
    customer_phone,
    public_token,
    include_qr
FROM service_orders;


DROP TABLE service_orders;

ALTER TABLE service_orders_new
RENAME TO service_orders;


CREATE INDEX IF NOT EXISTS idx_orders_folio
ON service_orders(folio);

CREATE INDEX IF NOT EXISTS idx_orders_status
ON service_orders(status);

CREATE UNIQUE INDEX IF NOT EXISTS idx_service_orders_public_token
ON service_orders(public_token);

PRAGMA foreign_keys = ON;

-- ============================================================
-- FIN DE MIGRACIÓN 004
-- ============================================================