-- Stable Android installation identity and renewable 30-day authorization lease.
-- This table recognizes a device; commercial license entitlement remains a separate check.
CREATE TABLE IF NOT EXISTS mobile_devices (
    device_id TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    revoked_at TEXT,
    PRIMARY KEY (device_id, user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_mobile_devices_user
ON mobile_devices(user_id, revoked_at, expires_at);
