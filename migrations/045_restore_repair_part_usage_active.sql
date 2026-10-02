-- C4: restaurar el historial activo de piezas después de la reconstrucción de 044.
-- 044 reconstruye repair_part_usage para corregir el CHECK de SUPPLIER.
-- La reconstrucción debe conservar también la columna active introducida en 038.

ALTER TABLE repair_part_usage
    ADD COLUMN active INTEGER NOT NULL DEFAULT 1;

CREATE INDEX IF NOT EXISTS idx_repair_part_usage_active
    ON repair_part_usage(service_order_id, active);
