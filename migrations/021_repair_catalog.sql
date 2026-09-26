-- C4: catálogo explícito de reparaciones y variantes.
-- La garantía pertenece al tipo de reparación, no a texto libre.

CREATE TABLE IF NOT EXISTS repair_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    has_variants INTEGER NOT NULL DEFAULT 0,
    warranty_days INTEGER NOT NULL DEFAULT 0,
    applies_warranty INTEGER NOT NULL DEFAULT 1,
    active INTEGER NOT NULL DEFAULT 1,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (has_variants IN (0, 1)),
    CHECK (warranty_days >= 0),
    CHECK (applies_warranty IN (0, 1)),
    CHECK (active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS repair_type_variants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    repair_type_id INTEGER NOT NULL,
    code TEXT NOT NULL,
    name TEXT NOT NULL,
    warranty_days INTEGER NOT NULL DEFAULT 0,
    applies_warranty INTEGER NOT NULL DEFAULT 1,
    active INTEGER NOT NULL DEFAULT 1,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (repair_type_id, code),
    FOREIGN KEY (repair_type_id) REFERENCES repair_types(id) ON DELETE RESTRICT,
    CHECK (warranty_days >= 0),
    CHECK (applies_warranty IN (0, 1)),
    CHECK (active IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_repair_types_active
    ON repair_types(active);
CREATE INDEX IF NOT EXISTS idx_repair_type_variants_type_active
    ON repair_type_variants(repair_type_id, active);

INSERT OR IGNORE INTO repair_types
    (code, name, has_variants, warranty_days, applies_warranty, active, notes)
VALUES
    ('CAMBIO_PANTALLA', 'Cambio de pantalla', 0, 90, 1, 1, 'Reparación base.'),
    ('CAMBIO_BATERIA', 'Cambio de batería', 0, 90, 1, 1, 'Reparación base.'),
    ('CENTRO_CARGA', 'Cambio de centro de carga', 1, 30, 1, 1, 'Reparación con variantes.'),
    ('DIAGNOSTICO', 'Diagnóstico', 0, 0, 0, 1, 'No genera garantía.'),
    ('SOFTWARE', 'Software', 0, 7, 1, 1, 'Reparación base.');

INSERT OR IGNORE INTO repair_type_variants
    (repair_type_id, code, name, warranty_days, applies_warranty, active, notes)
SELECT id, 'TIPO_C', 'Tipo C', 30, 1, 1, 'Variante de centro de carga.'
FROM repair_types WHERE code = 'CENTRO_CARGA';

INSERT OR IGNORE INTO repair_type_variants
    (repair_type_id, code, name, warranty_days, applies_warranty, active, notes)
SELECT id, 'V8', 'V8', 30, 1, 1, 'Variante de centro de carga.'
FROM repair_types WHERE code = 'CENTRO_CARGA';

INSERT OR IGNORE INTO repair_type_variants
    (repair_type_id, code, name, warranty_days, applies_warranty, active, notes)
SELECT id, 'PIEZA_COMPLETA', 'Pieza completa', 30, 1, 1, 'Variante de centro de carga.'
FROM repair_types WHERE code = 'CENTRO_CARGA';

INSERT OR IGNORE INTO repair_type_variants
    (repair_type_id, code, name, warranty_days, applies_warranty, active, notes)
SELECT id, 'PIN_CARGA', 'Pin de carga', 30, 1, 1, 'Variante de centro de carga.'
FROM repair_types WHERE code = 'CENTRO_CARGA';
