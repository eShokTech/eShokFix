-- C4: múltiples reparaciones dentro de un mismo expediente.
-- La reparación existente se convierte en el primer item del expediente.
-- Se conserva service_orders como cabecera y se agregan items para detalle.
CREATE TABLE IF NOT EXISTS repair_order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_order_id INTEGER NOT NULL,
    position INTEGER NOT NULL DEFAULT 1,
    repair_type_id INTEGER,
    repair_variant_id INTEGER,
    description TEXT NOT NULL DEFAULT '',
    sale_amount REAL NOT NULL DEFAULT 0,
    warranty_days INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (service_order_id) REFERENCES service_orders(id) ON DELETE CASCADE,
    CHECK (position > 0),
    CHECK (sale_amount >= 0),
    CHECK (warranty_days >= 0),
    UNIQUE(service_order_id, position)
);

CREATE INDEX IF NOT EXISTS idx_repair_order_items_order
    ON repair_order_items(service_order_id);

CREATE INDEX IF NOT EXISTS idx_repair_order_items_type_variant
    ON repair_order_items(repair_type_id, repair_variant_id);

ALTER TABLE repair_technical_costs
    ADD COLUMN repair_item_id INTEGER;

ALTER TABLE repair_part_usage
    ADD COLUMN repair_item_id INTEGER;

-- Backfill: cada expediente histórico obtiene exactamente una reparación.
INSERT INTO repair_order_items (
    service_order_id,
    position,
    repair_type_id,
    repair_variant_id,
    description,
    sale_amount,
    warranty_days
)
SELECT
    so.id,
    1,
    so.repair_type_id,
    so.repair_variant_id,
    so.failure_description,
    COALESCE(so.price, 0),
    COALESCE(so.warranty_days, 0)
FROM service_orders so
WHERE NOT EXISTS (
    SELECT 1
    FROM repair_order_items roi
    WHERE roi.service_order_id = so.id
);

UPDATE repair_technical_costs
SET repair_item_id = (
    SELECT roi.id
    FROM repair_order_items roi
    JOIN repair_technical_operations rto
      ON rto.service_order_id = roi.service_order_id
    WHERE rto.id = repair_technical_costs.technical_operation_id
      AND roi.position = 1
)
WHERE repair_item_id IS NULL;

UPDATE repair_part_usage
SET repair_item_id = (
    SELECT roi.id
    FROM repair_order_items roi
    WHERE roi.service_order_id = repair_part_usage.service_order_id
      AND roi.position = 1
)
WHERE repair_item_id IS NULL;
