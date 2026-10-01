-- C4: conservar historial de costos y piezas de operaciones técnicas.
-- Los registros activos representan el estado vigente de la operación.
-- Los registros inactivos se conservan como histórico.

ALTER TABLE repair_technical_costs
    ADD COLUMN active INTEGER NOT NULL DEFAULT 1;

ALTER TABLE repair_part_usage
    ADD COLUMN active INTEGER NOT NULL DEFAULT 1;

CREATE INDEX IF NOT EXISTS idx_repair_technical_costs_active
    ON repair_technical_costs(technical_operation_id, active);

CREATE INDEX IF NOT EXISTS idx_repair_part_usage_active
    ON repair_part_usage(service_order_id, active);
