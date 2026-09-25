-- C4 Bloque B: reglas automáticas de garantía.
-- Las reglas determinan la garantía temporal que el cierre definitivo
-- utilizará. No crean garantías oficiales por sí mismas.

CREATE TABLE IF NOT EXISTS warranty_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    match_terms TEXT NOT NULL DEFAULT '',
    warranty_days INTEGER NOT NULL DEFAULT 0,
    applies_warranty INTEGER NOT NULL DEFAULT 1,
    active INTEGER NOT NULL DEFAULT 1,
    priority INTEGER NOT NULL DEFAULT 100,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CHECK (warranty_days >= 0),
    CHECK (applies_warranty IN (0, 1)),
    CHECK (active IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_warranty_rules_active_priority
    ON warranty_rules(active, priority);

-- Reglas base del negocio. Son editables posteriormente desde Configuración.
INSERT OR IGNORE INTO warranty_rules
    (code, name, match_terms, warranty_days, applies_warranty, active, priority, notes)
VALUES
    ('PANTALLA', 'Cambio de pantalla', 'pantalla,display,lcd,oled', 90, 1, 1, 10,
     'Garantía base para reemplazo de pantalla.'),
    ('BATERIA', 'Cambio de batería', 'bateria,batería', 90, 1, 1, 20,
     'Garantía base para reemplazo de batería.'),
    ('CENTRO_CARGA', 'Centro de carga', 'centro de carga,puerto de carga,conector de carga,charging port', 30, 1, 1, 30,
     'Garantía base para reparación o reemplazo del centro de carga.'),
    ('SOFTWARE', 'Software', 'software,formato,activacion,activación,desbloqueo de software', 7, 1, 1, 40,
     'Garantía base para servicios de software.'),
    ('DIAGNOSTICO', 'Diagnóstico', 'diagnostico,diagnóstico', 0, 0, 1, 90,
     'El diagnóstico por sí solo no genera garantía.');
