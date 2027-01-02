from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from eshokfix_pc.domain.workflow import can_transition
from eshokfix_pc.storage.database import Database


def now() -> str:
    return datetime.now(UTC).isoformat()


def uid() -> str:
    return str(uuid.uuid4())


class WorkshopService:
    def __init__(self, database: Database) -> None:
        self.database = database

    def _queue_in_db(self, db, entity: str, entity_id: str, operation: str, payload: dict[str, Any]) -> None:
        db.execute(
            "INSERT INTO sync_outbox(event_id,entity,entity_id,operation,payload,created_at) VALUES(?,?,?,?,?,?)",
            (uid(), entity, entity_id, operation, json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True), now()),
        )

    def list_rows(self, table: str, search: str = "", limit: int = 500) -> list[dict[str, Any]]:
        allowed = {
            "clients": ("name", "phone", "email"),
            "suppliers": ("name", "phone", "email"),
            "purchases": ("folio", "status", "payment_method", "notes"),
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
            self._queue_in_db(db, "client", client_id, "CREATE", record)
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
            self._queue_in_db(db, "inventory_item", item_id, "CREATE", record)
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
            self._queue_in_db(db, "service_order", order_id, "CREATE", record)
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
            self._queue_in_db(db, "service_order", order_id, "EVENT", {"from_status": current, "to_status": target, "description": description, "actor": actor, "created_at": stamp})


    def create_supplier(self, data: dict[str, Any]) -> str:
        name = str(data.get('name', '')).strip()
        if not name:
            raise ValueError('El nombre del proveedor es obligatorio.')
        supplier_id, stamp = uid(), now()
        record = {'id':supplier_id,'name':name,'phone':data.get('phone',''),'whatsapp':data.get('whatsapp',''),'email':data.get('email',''),'address':data.get('address',''),'notes':data.get('notes',''),'created_at':stamp,'updated_at':stamp}
        with self.database.connect() as db:
            db.execute('INSERT INTO suppliers(id,name,phone,whatsapp,email,address,notes,created_at,updated_at) VALUES(:id,:name,:phone,:whatsapp,:email,:address,:notes,:created_at,:updated_at)', record)
            self._queue_in_db(db, 'supplier', supplier_id, 'CREATE', record)
        return supplier_id

    def create_purchase(self, supplier_id: str, item_id: str, quantity: float, unit_cost: float, payment_method: str = 'PENDIENTE', notes: str = '') -> str:
        if quantity <= 0 or unit_cost < 0:
            raise ValueError('Revisa cantidad y costo de compra.')
        purchase_id, stamp = uid(), now()
        with self.database.connect() as db:
            supplier = db.execute('SELECT id FROM suppliers WHERE id=? AND deleted_at IS NULL', (supplier_id,)).fetchone()
            item = db.execute('SELECT id,name FROM inventory_items WHERE id=? AND deleted_at IS NULL', (item_id,)).fetchone()
            if supplier is None or item is None:
                raise ValueError('Selecciona un proveedor y un producto válidos.')
            subtotal = quantity * unit_cost
            folio = 'OC-' + datetime.now().strftime('%y%m') + '-' + str(db.execute('SELECT COUNT(*)+1 FROM purchases').fetchone()[0]).zfill(5)
            paid = subtotal if payment_method != 'PENDIENTE' else 0
            db.execute('INSERT INTO purchases(id,folio,supplier_id,subtotal,discount,total,status,payment_method,amount_paid,notes,created_at,updated_at) VALUES(?,?,?,?,?,? ,?,?,?,?,?,?)', (purchase_id,folio,supplier_id,subtotal,0,subtotal,'RECIBIDA',payment_method,paid,notes,stamp,stamp))
            db.execute('INSERT INTO purchase_items(id,purchase_id,item_id,description,quantity,unit_cost,line_total) VALUES(?,?,?,?,?,?,?)', (uid(),purchase_id,item_id,item['name'],quantity,unit_cost,subtotal))
            movement_id = uid()
            db.execute('UPDATE inventory_items SET stock=stock+?,cost=?,updated_at=?,version=version+1 WHERE id=?', (quantity,unit_cost,stamp,item_id))
            db.execute('INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) VALUES(?,?,?,?,?,?)', (movement_id,item_id,'IN',quantity,'Compra ' + folio,stamp))
            self._queue_in_db(db, 'purchase', purchase_id, 'CREATE', {'folio':folio,'supplier_id':supplier_id,'subtotal':subtotal,'total':subtotal,'status':'RECIBIDA','payment_method':payment_method,'amount_paid':paid,'notes':notes})
            self._queue_in_db(db, 'inventory_movement', movement_id, 'CREATE', {'item_id':item_id,'movement_type':'IN','quantity':quantity,'reason':'Compra ' + folio,'created_at':stamp})
            if paid > 0:
                cash_id = uid()
                db.execute('INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at) VALUES(?,?,?,?,?,?)', (cash_id,'OUT',subtotal,'Compra ' + folio,payment_method,stamp))
                self._queue_in_db(db, 'cash_movement', cash_id, 'CREATE', {'movement_type':'OUT','amount':subtotal,'concept':'Compra ' + folio,'reference':payment_method,'created_at':stamp})
        return purchase_id
    def create_sale(self, item_id: str, quantity: float, unit_price: float, payment_method: str, discount: float = 0, notes: str = "") -> str:
        if quantity <= 0 or unit_price < 0 or discount < 0:
            raise ValueError("Revisa cantidad, precio y descuento.")
        sale_id, stamp = uid(), now()
        with self.database.connect() as db:
            item = db.execute("SELECT id,name,stock FROM inventory_items WHERE id=? AND deleted_at IS NULL", (item_id,)).fetchone()
            if item is None:
                raise ValueError("No se encontró el producto.")
            if item["stock"] < quantity:
                raise ValueError("Existencia insuficiente.")
            subtotal = quantity * unit_price
            total = subtotal - discount
            if total < 0:
                raise ValueError("El descuento no puede superar el subtotal.")
            folio = f"PV-{datetime.now().strftime('%y%m')}-{db.execute('SELECT COUNT(*)+1 FROM sales').fetchone()[0]:05d}"
            db.execute("INSERT INTO sales(id,folio,subtotal,discount,total,payment_method,amount_paid,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?)", (sale_id,folio,subtotal,discount,total,payment_method,total,notes,stamp))
            db.execute("INSERT INTO sale_items(id,sale_id,item_id,description,quantity,unit_price,line_total) VALUES(?,?,?,?,?,?,?)", (uid(),sale_id,item_id,item["name"],quantity,unit_price,subtotal))
            db.execute("UPDATE inventory_items SET stock=stock-?,updated_at=?,version=version+1 WHERE id=?", (quantity,stamp,item_id))
            movement_id = uid()
            db.execute("INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) VALUES(?,?,?,?,?,?)", (movement_id,item_id,"OUT",quantity,f"Venta {folio}",stamp))
            cash_id = uid()
            db.execute("INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at,related_sale_id) VALUES(?,?,?,?,?,?,?)", (cash_id,"IN",total,f"Venta POS {folio}",payment_method,stamp,sale_id))
            self._queue_in_db(db, "sale", sale_id, "CREATE", {"folio":folio,"subtotal":subtotal,"discount":discount,"total":total,"payment_method":payment_method,"amount_paid":total})
            self._queue_in_db(db, "inventory_movement", movement_id, "CREATE", {"item_id":item_id,"movement_type":"OUT","quantity":quantity,"reason":f"Venta {folio}","created_at":stamp})
            self._queue_in_db(db, "cash_movement", cash_id, "CREATE", {"movement_type":"IN","amount":total,"concept":f"Venta POS {folio}","reference":payment_method,"related_sale_id":sale_id,"created_at":stamp})
        return sale_id

    def add_cash_movement(self, income: bool, amount: float, concept: str, reference: str = "") -> str:
        if amount <= 0 or not concept.strip():
            raise ValueError("Captura un concepto y un importe mayor a cero.")
        movement_id, stamp = uid(), now()
        record = {"id":movement_id,"movement_type":"IN" if income else "OUT","amount":amount,"concept":concept.strip(),"reference":reference.strip(),"created_at":stamp}
        with self.database.connect() as db:
            db.execute("INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at) VALUES(:id,:movement_type,:amount,:concept,:reference,:created_at)",record)
            self._queue_in_db(db, "cash_movement", movement_id, "CREATE", record)
        return movement_id

    def close_cash_cut(self, counted: float, notes: str = "") -> str:
        cut_id, stamp = uid(), now()
        with self.database.connect() as db:
            last = db.execute("SELECT MAX(closed_at) FROM cash_cuts").fetchone()[0]
            if last:
                summary = db.execute("SELECT COALESCE(SUM(CASE WHEN movement_type='IN' THEN amount ELSE -amount END),0) FROM cash_movements WHERE created_at>?",(last,)).fetchone()[0]
            else:
                summary = db.execute("SELECT COALESCE(SUM(CASE WHEN movement_type='IN' THEN amount ELSE -amount END),0) FROM cash_movements").fetchone()[0]
            difference = counted - float(summary or 0)
            db.execute("INSERT INTO cash_cuts(id,opened_at,closed_at,expected,counted,difference,notes) VALUES(?,?,?,?,?,?,?)",(cut_id,last or "Inicio de operaciones",stamp,float(summary or 0),counted,difference,notes))
            self._queue_in_db(db, "cash_cut", cut_id, "CREATE", {"opened_at":last or "Inicio de operaciones","closed_at":stamp,"expected":float(summary or 0),"counted":counted,"difference":difference,"notes":notes})
        return cut_id

    def dashboard(self) -> dict[str, Any]:
        with self.database.connect() as db:
            orders = db.execute("SELECT COUNT(*) total, SUM(CASE WHEN status NOT IN ('ENTREGADO','CANCELADO') THEN 1 ELSE 0 END) active, SUM(CASE WHEN status='LISTO' THEN 1 ELSE 0 END) ready FROM service_orders WHERE deleted_at IS NULL").fetchone()
            clients = db.execute("SELECT COUNT(*) FROM clients WHERE deleted_at IS NULL").fetchone()[0]
            stock = db.execute("SELECT COUNT(*) FROM inventory_items WHERE stock<=min_stock AND deleted_at IS NULL").fetchone()[0]
            sales = db.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE date(created_at)=date('now','localtime')").fetchone()[0]
            recent = db.execute("SELECT o.folio,o.status,o.failure_description,c.name client FROM service_orders o JOIN clients c ON c.id=o.client_id ORDER BY o.created_at DESC LIMIT 8").fetchall()
        return {"orders_total": orders["total"] or 0, "orders_active": orders["active"] or 0, "orders_ready": orders["ready"] or 0, "clients": clients, "low_stock": stock, "sales_today": float(sales or 0), "recent": [dict(row) for row in recent]}
