-- C3: Warranty configuration per service order.
-- The warranty countdown will be anchored to delivery in C4.

ALTER TABLE service_orders
ADD COLUMN warranty_days INTEGER NOT NULL DEFAULT 0;
