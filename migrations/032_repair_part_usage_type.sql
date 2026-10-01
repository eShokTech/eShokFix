-- C4: clasificar el uso técnico de piezas y permitir registrar merma/daño.
-- PART = pieza utilizada en la reparación.
-- SHRINKAGE = pieza de inventario consumida por merma o daño.

ALTER TABLE repair_part_usage
    ADD COLUMN usage_type TEXT NOT NULL DEFAULT 'PART';

CREATE INDEX IF NOT EXISTS idx_repair_part_usage_usage_type
    ON repair_part_usage(usage_type);

-- La merma es un movimiento de inventario válido y debe conservar el
-- mismo historial que ENTRADA, SALIDA y AJUSTE.
CREATE TABLE inventory_movements_c4 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    inventory_item_id INTEGER NOT NULL,
    movement_type TEXT NOT NULL,
    quantity REAL NOT NULL,
    stock_before REAL NOT NULL,
    stock_after REAL NOT NULL,
    reference TEXT,
    service_order_id INTEGER,
    created_by INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (inventory_item_id) REFERENCES inventory_items(id),
    FOREIGN KEY (service_order_id) REFERENCES service_orders(id),
    CHECK (quantity > 0),
    CHECK (movement_type IN ('ENTRADA', 'SALIDA', 'AJUSTE', 'MERMA'))
);

INSERT INTO inventory_movements_c4
    (id, inventory_item_id, movement_type, quantity, stock_before,
     stock_after, reference, service_order_id, created_by, created_at)
SELECT
    id, inventory_item_id, movement_type, quantity, stock_before,
    stock_after, reference, service_order_id, created_by, created_at
FROM inventory_movements;

DROP TABLE inventory_movements;
ALTER TABLE inventory_movements_c4 RENAME TO inventory_movements;

CREATE INDEX IF NOT EXISTS idx_inventory_movements_item
    ON inventory_movements(inventory_item_id);
CREATE INDEX IF NOT EXISTS idx_inventory_movements_order
    ON inventory_movements(service_order_id);
