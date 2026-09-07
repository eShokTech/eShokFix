-- C1.4: Record operational timestamps from canonical service statuses.
-- LISTO records completion time; ENTREGADO records delivery time.
-- Re-entering LISTO after rework records the new completion time.

CREATE TRIGGER IF NOT EXISTS trg_service_order_completed_at
AFTER UPDATE OF status ON service_orders
WHEN NEW.status = 'LISTO' AND OLD.status <> 'LISTO'
BEGIN
    UPDATE service_orders
    SET completed_at = datetime('now', 'localtime')
    WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS trg_service_order_delivered_at
AFTER UPDATE OF status ON service_orders
WHEN NEW.status = 'ENTREGADO' AND OLD.status <> 'ENTREGADO'
BEGIN
    UPDATE service_orders
    SET delivered_at = datetime('now', 'localtime')
    WHERE id = NEW.id;
END;
