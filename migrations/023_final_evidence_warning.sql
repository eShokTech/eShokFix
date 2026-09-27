-- C3: marca permanente cuando un expediente fue entregado sin evidencia final.
-- La marca pertenece al cierre, no a la existencia posterior de fotografías.
-- Una vez establecida en 1 no debe eliminarse aunque posteriormente se agregue evidencia.

ALTER TABLE service_orders
ADD COLUMN final_evidence_missing INTEGER NOT NULL DEFAULT 0;

CREATE INDEX IF NOT EXISTS idx_service_orders_final_evidence_missing
    ON service_orders(final_evidence_missing);
