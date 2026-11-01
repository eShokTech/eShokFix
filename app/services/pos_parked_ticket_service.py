import json
from datetime import datetime

from app.database.database import get_connection


def _clean_cart(cart):
    clean = []
    for line in list(cart or []):
        item_id = int(line.get("inventory_item_id") or 0)
        quantity = round(float(line.get("quantity") or 0), 3)
        if item_id <= 0 or quantity <= 0:
            raise ValueError("El ticket contiene un producto o cantidad no válida.")
        clean.append({"inventory_item_id": item_id, "quantity": quantity})
    if not clean:
        raise ValueError("No hay productos para guardar como pendiente.")
    return clean


def save_parked_ticket(cart, *, ticket_name="", client_id=None, created_by=None):
    clean = _clean_cart(cart)
    name = " ".join((ticket_name or "").strip().split()) or "Ticket pendiente"
    if len(name) > 80:
        raise ValueError("El nombre del ticket no puede superar 80 caracteres.")
    now = datetime.now().isoformat(timespec="seconds")
    connection = get_connection()
    try:
        cursor = connection.execute(
            """INSERT INTO pos_parked_tickets
               (ticket_name, client_id, cart_json, created_by, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, client_id, json.dumps(clean, ensure_ascii=False), created_by, now, now),
        )
        ticket_id = int(cursor.lastrowid)
        connection.commit()
        return ticket_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def list_parked_tickets():
    connection = get_connection()
    try:
        rows = connection.execute(
            """SELECT p.id, p.ticket_name, p.client_id, p.cart_json,
                      p.created_at, p.updated_at, COALESCE(c.name, '')
               FROM pos_parked_tickets p
               LEFT JOIN clients c ON c.id = p.client_id
               ORDER BY p.updated_at DESC, p.id DESC"""
        ).fetchall()
        result = []
        for row in rows:
            try:
                cart = _clean_cart(json.loads(row[3] or "[]"))
            except (ValueError, TypeError, json.JSONDecodeError):
                cart = []
            result.append({
                "id": int(row[0]), "ticket_name": row[1] or "Ticket pendiente",
                "client_id": row[2], "cart": cart, "created_at": row[4] or "",
                "updated_at": row[5] or "", "client_name": row[6] or "",
                "item_count": len(cart),
            })
        return result
    finally:
        connection.close()


def get_parked_ticket(ticket_id):
    return next((item for item in list_parked_tickets() if item["id"] == int(ticket_id)), None)


def delete_parked_ticket(ticket_id):
    connection = get_connection()
    try:
        cursor = connection.execute("DELETE FROM pos_parked_tickets WHERE id = ?", (int(ticket_id),))
        if cursor.rowcount != 1:
            raise ValueError("El ticket pendiente ya no existe.")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
