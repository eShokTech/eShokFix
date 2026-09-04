PRAGMA foreign_keys = ON;

-- ============================================================
-- eShokFix - Migración 003
-- Expansión del expediente de servicio
-- ============================================================

-- ============================================================
-- 1. INFORMACIÓN DE CLIENTE OCASIONAL
-- ============================================================

ALTER TABLE service_orders
ADD COLUMN customer_name TEXT;

ALTER TABLE service_orders
ADD COLUMN customer_phone TEXT;


-- ============================================================
-- 2. IDENTIFICADOR SEGURO PARA QR
-- ============================================================

ALTER TABLE service_orders
ADD COLUMN public_token TEXT;


-- ============================================================
-- 3. OPCIONES DEL EXPEDIENTE
-- ============================================================

ALTER TABLE service_orders
ADD COLUMN include_qr INTEGER NOT NULL DEFAULT 0;


-- ============================================================
-- 4. SEGURIDAD DEL EQUIPO
-- ============================================================

CREATE TABLE IF NOT EXISTS service_order_security (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    service_order_id INTEGER NOT NULL UNIQUE,

    has_credential INTEGER NOT NULL DEFAULT 0,

    credential_type TEXT,

    credential_value TEXT,

    provided_by_customer INTEGER NOT NULL DEFAULT 0,

    notes TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (service_order_id)
        REFERENCES service_orders(id)
        ON DELETE CASCADE
);


-- ============================================================
-- 5. CONDICIÓN DE RECEPCIÓN
-- ============================================================

CREATE TABLE IF NOT EXISTS service_order_condition (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    service_order_id INTEGER NOT NULL UNIQUE,

    notes TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (service_order_id)
        REFERENCES service_orders(id)
        ON DELETE CASCADE
);


-- ============================================================
-- 6. EVIDENCIA FOTOGRÁFICA
-- ============================================================

CREATE TABLE IF NOT EXISTS service_order_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    service_order_id INTEGER NOT NULL,

    file_path TEXT NOT NULL,

    evidence_type TEXT,

    description TEXT,

    created_by INTEGER,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (service_order_id)
        REFERENCES service_orders(id)
        ON DELETE CASCADE
);


CREATE INDEX IF NOT EXISTS idx_service_order_evidence_order
ON service_order_evidence(service_order_id);


-- ============================================================
-- 7. NOTAS DEL EXPEDIENTE
-- ============================================================

CREATE TABLE IF NOT EXISTS service_order_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    service_order_id INTEGER NOT NULL,

    note TEXT NOT NULL,

    created_by INTEGER,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (service_order_id)
        REFERENCES service_orders(id)
        ON DELETE CASCADE
);


CREATE INDEX IF NOT EXISTS idx_service_order_notes_order
ON service_order_notes(service_order_id);


-- ============================================================
-- 8. HISTORIAL DE ESTADOS
-- ============================================================

CREATE TABLE IF NOT EXISTS service_order_status_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    service_order_id INTEGER NOT NULL,

    status TEXT NOT NULL,

    changed_by INTEGER,

    notes TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (service_order_id)
        REFERENCES service_orders(id)
        ON DELETE CASCADE
);


CREATE INDEX IF NOT EXISTS idx_service_order_status_history_order
ON service_order_status_history(service_order_id);


-- ============================================================
-- 9. ÍNDICE PARA IDENTIFICADOR QR
-- ============================================================

CREATE UNIQUE INDEX IF NOT EXISTS idx_service_orders_public_token
ON service_orders(public_token);


-- ============================================================
-- FIN DE MIGRACIÓN 003
-- ============================================================