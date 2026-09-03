-- eShokFix
-- Migración 001
-- Estructura inicial

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT,
    whatsapp TEXT,
    email TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    brand TEXT NOT NULL,
    model TEXT NOT NULL,
    imei TEXT,
    imei2 TEXT,
    serial_number TEXT,
    color TEXT,
    password_note TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (client_id)
        REFERENCES clients(id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS service_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    folio TEXT NOT NULL UNIQUE,
    client_id INTEGER NOT NULL,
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

    FOREIGN KEY (client_id)
        REFERENCES clients(id),

    FOREIGN KEY (device_id)
        REFERENCES devices(id)
);

CREATE INDEX IF NOT EXISTS idx_clients_name
    ON clients(name);

CREATE INDEX IF NOT EXISTS idx_clients_phone
    ON clients(phone);

CREATE INDEX IF NOT EXISTS idx_devices_imei
    ON devices(imei);

CREATE INDEX IF NOT EXISTS idx_devices_serial
    ON devices(serial_number);

CREATE INDEX IF NOT EXISTS idx_orders_folio
    ON service_orders(folio);

CREATE INDEX IF NOT EXISTS idx_orders_status
    ON service_orders(status);

INSERT OR IGNORE INTO app_settings (key, value)
VALUES ('app_version', '0.1.0');

INSERT OR IGNORE INTO app_settings (key, value)
VALUES ('business_name', 'eShokFix');