-- Persistent primitives for offline-first synchronization.
-- These tables store delivery state only. Business records are applied by
-- domain services after validation; transport retries must never duplicate an event.

CREATE TABLE IF NOT EXISTS sync_outbox (
    event_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    operation TEXT NOT NULL CHECK (operation IN ('upsert', 'delete')),
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    delivered_at TEXT,
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    last_error TEXT,
    CHECK (length(trim(event_id)) > 0),
    CHECK (length(trim(device_id)) > 0),
    CHECK (length(trim(entity_type)) > 0),
    CHECK (length(trim(entity_id)) > 0)
);

CREATE INDEX IF NOT EXISTS idx_sync_outbox_pending
    ON sync_outbox(device_id, delivered_at, created_at);

CREATE TABLE IF NOT EXISTS sync_inbox (
    event_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    result_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS sync_checkpoints (
    device_id TEXT PRIMARY KEY,
    last_server_cursor TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
