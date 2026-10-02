-- C4.2: Separate historical labor and piece warranty terms.
-- Existing warranty_days remains the labor/service warranty for compatibility.
ALTER TABLE service_order_warranties ADD COLUMN labor_warranty_days INTEGER NOT NULL DEFAULT 0;
ALTER TABLE service_order_warranties ADD COLUMN piece_warranty_days INTEGER NOT NULL DEFAULT 0;
