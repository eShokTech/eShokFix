-- C4: relacionar cada expediente con una reparación explícita.
ALTER TABLE service_orders ADD COLUMN repair_type_id INTEGER REFERENCES repair_types(id) ON DELETE RESTRICT;
ALTER TABLE service_orders ADD COLUMN repair_variant_id INTEGER REFERENCES repair_type_variants(id) ON DELETE RESTRICT;
CREATE INDEX IF NOT EXISTS idx_service_orders_repair_type ON service_orders(repair_type_id);
CREATE INDEX IF NOT EXISTS idx_service_orders_repair_variant ON service_orders(repair_variant_id);
