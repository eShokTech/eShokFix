from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from eshokfix_pc.domain.workflow import can_transition
from eshokfix_pc.storage.database import Database
from eshokfix_pc.sync.outbox import Outbox


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def uid() -> str:
    return str(uuid.uuid4())


class WorkshopService:
    def __init__(self, database: Database) -> None:
        self.database = database
        self.outbox = Outbox(database)

    def list_rows(self, table: str, search: str = "", limit: int = 500) -> list[dict[str, Any]]:
        allowed = {
            "clients": ("name", "phone", "email"),
            "service_orders": ("folio", "failure_description", "status", "technician"),
            "inventory_items": ("sku", "name", "category"),
            "sales": ("folio", "payment_method", "notes"),
            "cash_movements": ("concept", "reference", "movement_type"),
            "warranties": ("status", "terms"),
            "users": ("username", "display_name", "role"),
            "settings": ("key", "value"),
            "sync_outbox": ("entity", "entity_id", "operation", "sync_state", "last_error"),
        }
        if table not in allowed:
            raise ValueError("unsupported table")
        fields = allowed[table]
        with self.database.connect() as db:
            if search.strip():
                where = " OR ".join(f"CAST({field} AS TEXT) LIKE ?" for field in fields)
                args = [f"%{search.strip()}%"] * len(fields)
                rows = db.execute(f"SELECT * FROM {table} WHERE {where} ORDER BY rowid DESC LIMIT ?", (*args, limit)).fetchall()
            else:
                rows = db.execute(f"SELECT * FROM {table} ORDER BY rowid DESC LIMIT ?", (limit,)).fetchall()
        return [dict(row) for row in rows]

    def create_client(self, data: dict[str, Any]) -> str:
        name = str(data.get("name", "")).strip()
        if not name:
            raise ValueError("El nombre del cliente es obligatorio.")
        client_id, stamp = uid(), now()
        record = {"id": client_id, "name": name, "phone": data.get("phone", ""), "whatsapp": data.get("whatsapp", ""), "email": data.get("email", ""), "address": data.get("address", ""), "notes": data.get("notes", ""), "created_at": stamp, "updated_at": stamp}
        with self.database.connect() as db:
            db.execute("INSERT INTO clients(id,name,phone,whatsapp,email,address,notes,created_at,updated_at) VALUES(:id,:name,:phone,:whatsapp,:email,:address,:notes,:created_at,:updated_at)", record)
        self.outbox.enqueue("client", client_id, "CREATE", record)
        return client_id

    def create_inventory_item(self, data: dict[str, Any]) -> str:
        name = str(data.get("name", "")).strip()
        if not name:
            raise ValueError("El nombre del producto es obligatorio.")
        item_id, stamp = uid(), now()
        record = {"id": item_id, "sku": data.get("sku") or None, "name": name, "category": data.get("category", "General"), "stock": float(data.get("stock", 0)), "min_stock": float(data.get("min_stock", 0)), "cost": float(data.get("cost", 0)), "price": float(data.get("price", 0)), "wholesale_price": data.get("wholesale_price"), "location": data.get("location", ""), "created_at": stamp, "updated_at": stamp}
        if record["stock"] < 0 or record["price"] < 0 or record["cost"] < 0:
            raise ValueError("Existencia y precios no pueden ser negativos.")
        with self.database.connect() as db:
            db.execute("INSERT INTO inventory_items(id,sku,name,category,stock,min_stock,cost,price,wholesale_price,location,created_at,updated_at) VALUES(:id,:sku,:name,:category,:stock,:min_stock,:cost,:price,:wholesale_price,:location,:created_at,:updated_at)", record)
        self.outbox.enqueue("inventory_item", item_id, "CREATE", record)
        return item_id

    def create_order(self, data: dict[str, Any]) -> str:
        client_id = str(data.get("client_id", "")).strip()
        failure = str(data.get("failure_description", "")).strip()
        if not client_id or not failure:
            raise ValueError("Selecciona un cliente y describe la falla.")
        order_id, stamp = uid(), now()
        with self.database.connect() as db:
            client = db.execute("SELECT id FROM clients WHERE id=? AND deleted_at IS NULL", (client_id,)).fetchone()
            if client is None:
                raise ValueError("El cliente seleccionado ya no existe.")
            seq = db.execute("SELECT COUNT(*) + 1 FROM service_orders").fetchone()[0]
            folio = f"EF-{datetime.now().strftime('%y%m')}-{seq:05d}"
            record = {"id": order_id, "folio": folio, "client_id": client_id, "device_id": data.get("device_id"), "status": "RECIBIDO", "failure_description": failure, "diagnosis": data.get("diagnosis", ""), "technician": data.get("technician", ""), "received_at": stamp, "estimated_delivery_at": data.get("estimated_delivery_at"), "labor": float(data.get("labor", 0)), "parts_total": float(data.get("parts_total", 0)), "discount": float(data.get("discount", 0)), "total": float(data.get("total", data.get("labor", 0))), "paid": float(data.get("paid", 0)), "deposit": float(data.get("deposit", 0)), "warranty_days": int(data.get("warranty_days", 30)), "notes": data.get("notes", ""), "created_at": stamp, "updated_at": stamp}
            db.execute("INSERT INTO service_orders(id,folio,client_id,device_id,status,failure_description,diagnosis,technician,received_at,estimated_delivery_at,labor,parts_total,discount,total,paid,deposit,warranty_days,notes,created_at,updated_at) VALUES(:id,:folio,:client_id,:device_id,:status,:failure_description,:diagnosis,:technician,:received_at,:estimated_delivery_at,:labor,:parts_total,:discount,:total,:paid,:deposit,:warranty_days,:notes,:created_at,:updated_at)", record)
            db.execute("INSERT INTO order_events(id,order_id,from_status,to_status,description,created_at) VALUES(?,?,?,?,?,?)", (uid(), order_id, None, "RECIBIDO", "Equipo recibido", stamp))
        self.outbox.enqueue("service_order", order_id, "CREATE", record)
        return order_id

    def transition_order(self, order_id: str, target: str, actor: str = "Administrador", description: str = "") -> None:
        stamp = now()
        with self.database.connect() as db:
            row = db.execute("SELECT status FROM service_orders WHERE id=?", (order_id,)).fetchone()
            if row is None:
                raise ValueError("No se encontró la orden.")
            current = row["status"]
            if not can_transition(current, target):
                raise ValueError(f"No se permite cambiar de {current} a {target}.")
            db.execute("UPDATE service_orders SET status=?,updated_at=?,version=version+1 WHERE id=?", (target, stamp, order_id))
            db.execute("INSERT INTO order_events(id,order_id,from_status,to_status,description,created_at,actor) VALUES(?,?,?,?,?,?,?)", (uid(), order_id, current, target, description, stamp, actor))
        self.outbox.enqueue("service_order", order_id, "EVENT", {"from_status": current, "to_status": target, "description": description, "actor": actor, "created_at": stamp})

    def dashboard(self) -> dict[str, Any]:
        with self.database.connect() as db:
            orders = db.execute("SELECT COUNT(*) total, SUM(CASE WHEN status NOT IN ('ENTREGADO','CANCELADO') THEN 1 ELSE 0 END) active, SUM(CASE WHEN status='LISTO' THEN 1 ELSE 0 END) ready FROM service_orders WHERE deleted_at IS NULL").fetchone()
            clients = db.execute("SELECT COUNT(*) FROM clients WHERE deleted_at IS NULL").fetchone()[0]
            stock = db.execute("SELECT COUNT(*) FROM inventory_items WHERE stock<=min_stock AND deleted_at IS NULL").fetchone()[0]
            sales = db.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE date(created_at)=date('now','localtime')").fetchone()[0]
            recent = db.execute("SELECT o.folio,o.status,o.failure_description,c.name client FROM service_orders o JOIN clients c ON c.id=o.client_id ORDER BY o.created_at DESC LIMIT 8").fetchall()
        return {"orders_total": orders["total"] or 0, "orders_active": orders["active"] or 0, "orders_ready": orders["ready"] or 0, "clients": clients, "low_stock": stock, "sales_today": float(sales or 0), "recent": [dict(row) for row in recent]}
