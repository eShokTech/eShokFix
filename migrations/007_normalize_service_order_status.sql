-- C1.2: Normalize legacy service order status
-- RECIBIDO is now REGISTRADO.

UPDATE service_orders
SET status = 'REGISTRADO'
WHERE status = 'RECIBIDO';

UPDATE service_order_status_history
SET status = 'REGISTRADO'
WHERE status = 'RECIBIDO';
