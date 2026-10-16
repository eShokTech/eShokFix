from datetime import date, datetime

from app.database.database import get_connection
from app.models.notification import Notification
from app.services.service_order_service import get_service_order
from app.services.inventory_service import get_inventory_items

TYPE_WARRANTY_EXPIRING = "WARRANTY_EXPIRING"
TYPE_WARRANTY_EXPIRED = "WARRANTY_EXPIRED"
TYPE_SERVICE_READY = "SERVICE_READY"
TYPE_SERVICE_PENDING = "SERVICE_PENDING"
TYPE_WAITING_EXCEEDED = "WAITING_EXCEEDED"
TYPE_CASH_ATTENTION = "CASH_ATTENTION"
TYPE_INVENTORY_ATTENTION = "INVENTORY_ATTENTION"
TYPE_SERVICE_STATUS = "SERVICE_STATUS"
TYPE_CLIENT_ATTENTION = "CLIENT_ATTENTION"
TYPE_SYSTEM = "SYSTEM"

DEST_WARRANTY = "WARRANTY"
DEST_EXPEDIENTE = "EXPEDIENTE"
DEST_CAJA = "CAJA"
DEST_INVENTARIO = "INVENTARIO"
DEST_CLIENTE = "CLIENTE"
DEST_SERVICIOS = "SERVICIOS"
DEST_SISTEMA = "SISTEMA"

ACTION_OPEN_WARRANTY = "OPEN_WARRANTY"
ACTION_OPEN_EXPEDIENTE = "OPEN_EXPEDIENTE"
ACTION_OPEN_CAJA = "OPEN_CAJA"
ACTION_OPEN_INVENTARIO = "OPEN_INVENTARIO"
ACTION_OPEN_CLIENTE = "OPEN_CLIENTE"
ACTION_OPEN_SERVICIOS = "OPEN_SERVICIOS"
ACTION_OPEN_SYSTEM = "OPEN_SYSTEM"


def _row_to_notification(row) -> Notification:
    return Notification(
        id=row[0], notification_type=row[1] or "", priority=row[2] or "NORMAL",
        event_key=row[3] or "", title=row[4] or "", message=row[5] or "",
        created_at=row[6] or "", read=bool(row[7]), closed=bool(row[8]),
        popup_shown=bool(row[9]), destination=row[10] or "",
        destination_id=row[11], action=row[12] or "",
    )


def create_notification(notification_type, priority, event_key, title, message,
                        destination, destination_id=None, action=""):
    connection = get_connection()
    try:
        existing = connection.execute(
            """SELECT id, notification_type, priority, event_key, title, message,
               created_at, read, closed, popup_shown, destination,
               destination_id, action FROM notifications WHERE event_key = ? LIMIT 1""",
            (event_key,),
        ).fetchone()
        if existing:
            return _row_to_notification(existing), False

        cursor = connection.execute(
            """INSERT INTO notifications (
                notification_type, priority, event_key, title, message,
                destination, destination_id, action
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (notification_type, priority, event_key, title.strip(), message.strip(),
             destination, destination_id, action),
        )
        connection.commit()
        row = connection.execute(
            """SELECT id, notification_type, priority, event_key, title, message,
               created_at, read, closed, popup_shown, destination,
               destination_id, action FROM notifications WHERE id = ?""",
            (cursor.lastrowid,),
        ).fetchone()
        if row is None:
            raise RuntimeError("La notificación fue creada pero no pudo recuperarse.")
        return _row_to_notification(row), True
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_notifications(include_closed=True):
    connection = get_connection()
    try:
        query = """SELECT id, notification_type, priority, event_key, title, message,
                   created_at, read, closed, popup_shown, destination,
                   destination_id, action FROM notifications"""
        if not include_closed:
            query += " WHERE closed = 0"
        query += " ORDER BY id DESC"
        return [_row_to_notification(row) for row in connection.execute(query).fetchall()]
    finally:
        connection.close()


def get_unread_count():
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT COUNT(*) FROM notifications WHERE read = 0 AND closed = 0"
        ).fetchone()
        return int(row[0] or 0)
    finally:
        connection.close()


def get_pending_popups():
    connection = get_connection()
    try:
        rows = connection.execute(
            """SELECT id, notification_type, priority, event_key, title, message,
               created_at, read, closed, popup_shown, destination,
               destination_id, action FROM notifications
               WHERE popup_shown = 0 AND closed = 0
               ORDER BY CASE UPPER(priority)
                   WHEN 'CRITICAL' THEN 0
                   WHEN 'HIGH' THEN 1
                   WHEN 'NORMAL' THEN 2
                   ELSE 3
               END, id ASC"""
        ).fetchall()
        return [_row_to_notification(row) for row in rows]
    finally:
        connection.close()


def mark_read(notification_id):
    connection = get_connection()
    try:
        connection.execute("UPDATE notifications SET read = 1 WHERE id = ?", (notification_id,))
        connection.commit()
    finally:
        connection.close()


def mark_closed(notification_id):
    connection = get_connection()
    try:
        connection.execute(
            "UPDATE notifications SET closed = 1, read = 1 WHERE id = ?",
            (notification_id,),
        )
        connection.commit()
    finally:
        connection.close()


def delete_notification(notification_id):
    connection = get_connection()
    try:
        connection.execute(
            "DELETE FROM notifications WHERE id = ?",
            (notification_id,),
        )
        connection.commit()
    finally:
        connection.close()


def mark_popup_shown(notification_id):
    connection = get_connection()
    try:
        connection.execute(
            "UPDATE notifications SET popup_shown = 1 WHERE id = ?",
            (notification_id,),
        )
        connection.commit()
    finally:
        connection.close()


def _parse_expiration(value):
    try:
        return datetime.fromisoformat(value).date()
    except (TypeError, ValueError):
        return None


def sync_warranty_notifications(today=None):
    today = today or date.today()
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT id, service_order_id, expires_at FROM service_order_warranties "
            "WHERE warranty_days > 0 ORDER BY id ASC"
        ).fetchall()
    finally:
        connection.close()

    created = []
    for warranty_id, order_id, expires_at in rows:
        expiration = _parse_expiration(expires_at)
        if expiration is None:
            continue
        days_remaining = (expiration - today).days
        order = get_service_order(order_id)
        folio = order.folio if order else str(order_id)

        if days_remaining <= 0:
            notification, was_created = create_notification(
                TYPE_WARRANTY_EXPIRED, "HIGH",
                f"warranty:{warranty_id}:expired",
                "Garantía vencida",
                f"La garantía del expediente {folio} ha llegado a su final.",
                DEST_WARRANTY, warranty_id, ACTION_OPEN_WARRANTY,
            )
        elif days_remaining <= 5:
            notification, was_created = create_notification(
                TYPE_WARRANTY_EXPIRING, "NORMAL",
                f"warranty:{warranty_id}:expiring:{expiration.isoformat()}",
                "Garantía a punto de terminar",
                f"Tienes 1 garantía a punto de terminar. El expediente {folio} vence en "
                f"{days_remaining} día{'' if days_remaining == 1 else 's'}.",
                DEST_WARRANTY, warranty_id, ACTION_OPEN_WARRANTY,
            )
        else:
            continue

        if was_created:
            created.append(notification)
    return created


# Política de avisos:
# - CRITICAL: producto agotado, aparece primero al iniciar.
# - HIGH: garantía vencida.
# - NORMAL: garantía por vencer o stock bajo. Toast al detectar el evento/estado.
# - SERVICE_READY / WAITING_EXCEEDED / CASH_ATTENTION / SERVICE_STATUS /
#   CLIENT_ATTENTION / SYSTEM: solo deben crearse cuando ocurra su condición real
#   (cambio de estado, umbral excedido o error accionable), nunca por cada refresco.
# Los toasts se ordenan por prioridad; todos quedan guardados en el centro.


def sync_inventory_notifications():
    """Actualiza un único aviso persistente de inventario en cada inicio."""
    items = [
        item for item in get_inventory_items(active_only=True)
        if item.requires_inventory
    ]
    low_items = [
        item for item in items
        if item.stock <= 5
        or (item.minimum_stock > 0 and item.stock <= item.minimum_stock)
    ]
    event_key = "inventory:attention:startup"

    connection = get_connection()
    try:
        existing = connection.execute(
            "SELECT id FROM notifications WHERE event_key = ? LIMIT 1",
            (event_key,),
        ).fetchone()

        if not low_items:
            connection.execute(
                """UPDATE notifications
                   SET closed = 1, read = 1, popup_shown = 1
                   WHERE event_key = ? AND closed = 0""",
                (event_key,),
            )
            connection.commit()
            return []

        out_of_stock = [item for item in low_items if item.stock <= 0]
        low_stock = [item for item in low_items if item.stock > 0]
        priority = "CRITICAL" if out_of_stock else "NORMAL"
        title = "Productos sin existencia" if out_of_stock else "Inventario bajo"

        summary = []
        if out_of_stock:
            summary.append(f"{len(out_of_stock)} sin existencia")
        if low_stock:
            summary.append(f"{len(low_stock)} con stock bajo")
        names = [f"{item.name} ({item.stock:g})" for item in low_items[:5]]
        extra = f" y {len(low_items) - 5} más" if len(low_items) > 5 else ""
        message = (
            f"{'; '.join(summary)}. Revisa: {', '.join(names)}{extra}. "
            "El aviso seguirá disponible en Notificaciones."
        )
        now = datetime.now().isoformat(timespec="seconds")

        if existing:
            notification_id = int(existing[0])
            connection.execute(
                """UPDATE notifications
                   SET priority = ?, title = ?, message = ?, created_at = ?,
                       read = 0, closed = 0, popup_shown = 0,
                       destination = ?, destination_id = NULL, action = ?
                   WHERE id = ?""",
                (
                    priority, title, message, now, DEST_INVENTARIO,
                    ACTION_OPEN_INVENTARIO, notification_id,
                ),
            )
            connection.commit()
            row = connection.execute(
                """SELECT id, notification_type, priority, event_key, title, message,
                   created_at, read, closed, popup_shown, destination,
                   destination_id, action FROM notifications WHERE id = ?""",
                (notification_id,),
            ).fetchone()
            return [_row_to_notification(row)] if row else []
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    notification, _created = create_notification(
        TYPE_INVENTORY_ATTENTION,
        priority,
        event_key,
        title,
        message,
        DEST_INVENTARIO,
        None,
        ACTION_OPEN_INVENTARIO,
    )
    return [notification]

def sync_system_notifications(today=None):
    created = sync_warranty_notifications(today)
    created.extend(sync_inventory_notifications())
    return created
