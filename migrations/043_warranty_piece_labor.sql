-- C4: reparar la colisión histórica del número 039 y garantizar
-- que las garantías históricas tengan términos separados de mano de obra y pieza.
ALTER TABLE service_order_warranties
    ADD COLUMN labor_warranty_days INTEGER NOT NULL DEFAULT 0;

ALTER TABLE service_order_warranties
    ADD COLUMN piece_warranty_days INTEGER NOT NULL DEFAULT 0;
