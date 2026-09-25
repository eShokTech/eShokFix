-- C4.1: Official warranty records.
-- A warranty is created only when the service transaction is definitively finalized.
-- POS may prepare warranty data before finalization, but that temporary state is not stored here.

CREATE TABLE IF NOT EXISTS service_order_warranties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_order_id INTEGER NOT NULL,
    warranty_days INTEGER NOT NULL,
    starts_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'CUSTOM',
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (service_order_id)
        REFERENCES service_orders(id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_service_order_warranties_order
    ON service_order_warranties(service_order_id);

CREATE INDEX IF NOT EXISTS idx_service_order_warranties_expires
    ON service_order_warranties(expires_at);
