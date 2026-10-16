-- Opciones comerciales del catálogo y categorías configurables.
ALTER TABLE inventory_items ADD COLUMN description TEXT NOT NULL DEFAULT '';
ALTER TABLE inventory_items ADD COLUMN sale_unit TEXT NOT NULL DEFAULT 'UNIDAD';
ALTER TABLE inventory_items ADD COLUMN requires_inventory INTEGER NOT NULL DEFAULT 1;

CREATE TABLE IF NOT EXISTS inventory_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL COLLATE NOCASE UNIQUE,
    active INTEGER NOT NULL DEFAULT 1,
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT OR IGNORE INTO inventory_categories (name)
VALUES ('GENERAL');

INSERT OR IGNORE INTO inventory_categories (name)
SELECT DISTINCT TRIM(category)
FROM inventory_items
WHERE TRIM(COALESCE(category, '')) <> '';
