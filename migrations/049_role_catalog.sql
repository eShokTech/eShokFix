CREATE TABLE IF NOT EXISTS roles (
    role_key TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    is_system INTEGER NOT NULL DEFAULT 0,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS role_permissions (
    role_key TEXT NOT NULL,
    permission_key TEXT NOT NULL,
    allowed INTEGER NOT NULL DEFAULT 0 CHECK (allowed IN (0, 1)),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (role_key, permission_key),
    FOREIGN KEY (role_key) REFERENCES roles(role_key) ON DELETE CASCADE
);

INSERT OR IGNORE INTO roles (role_key, name, is_system, active)
VALUES
    ('ADMIN', 'Administrador', 1, 1),
    ('CAJERO', 'Cajero', 1, 1),
    ('TECNICO', 'Técnico', 1, 1),
    ('USER', 'Personal personalizado', 1, 1);

CREATE INDEX IF NOT EXISTS idx_role_permissions_key
ON role_permissions(permission_key);
