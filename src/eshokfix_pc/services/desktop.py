from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, ClassVar

from eshokfix_pc.storage.database import Database


def stamp() -> str:
    return datetime.now(UTC).isoformat()


def ident() -> str:
    return str(uuid.uuid4())


class DesktopService:
    """Desktop-first business workflows, aligned to eShokFix Mobile concepts."""

    TABLES: ClassVar[dict[str, tuple[str, ...]]] = {
        "clients": ("name", "phone", "whatsapp", "email", "address", "notes"),
        "devices": ("client_id", "device_type", "brand", "model", "color", "imei", "serial", "accessories", "condition_note", "notes"),
        "suppliers": ("name", "phone", "whatsapp", "email", "address", "notes"),
        "inventory_items": ("sku", "barcode", "name", "category", "stock", "min_stock", "cost", "price", "wholesale_price", "location"),
        "service_orders": ("folio", "client_id", "device_id", "status", "failure_description", "diagnosis", "technician", "estimated_delivery_at", "labor", "parts_total", "discount", "total", "paid", "warranty_days", "notes"),
        "sales": ("folio", "client_id", "subtotal", "discount", "total", "payment_method", "amount_paid", "notes", "created_at"),
        "purchases": ("folio", "supplier_id", "subtotal", "discount", "total", "status", "payment_method", "amount_paid", "notes", "created_at"),
        "cash_movements": ("movement_type", "amount", "concept", "reference", "created_at"),
        "warranties": ("order_id", "status", "starts_at", "ends_at", "days", "terms"),
        "users": ("username", "display_name", "role", "active", "created_at"),
        "settings": ("key", "value"),
        "cash_cuts": ("opened_at", "closed_at", "expected", "counted", "difference", "notes"),
        "quotations": ("folio", "client_id", "status", "subtotal", "discount", "total", "valid_until", "notes", "created_at"),
    }

    SEARCH: ClassVar[dict[str, tuple[str, ...]]] = {
        "clients": ("name", "phone", "whatsapp", "email"),
        "devices": ("brand", "model", "imei", "serial", "device_type"),
        "suppliers": ("name", "phone", "email"),
        "inventory_items": ("sku", "barcode", "name", "category", "location"),
        "service_orders": ("folio", "failure_description", "diagnosis", "technician", "status"),
        "sales": ("folio", "payment_method", "notes"),
        "purchases": ("folio", "status", "payment_method", "notes"),
        "cash_movements": ("concept", "reference", "movement_type"),
        "warranties": ("status", "terms"),
        "users": ("username", "display_name", "role"),
        "settings": ("key", "value"),
        "cash_cuts": ("notes", "closed_at"),
        "quotations": ("folio", "status", "notes"),
    }

    def __init__(self, database: Database) -> None:
        self.database = database

    def _queue(self, db, entity: str, entity_id: str, operation: str, payload: dict[str, Any]) -> None:
        db.execute(
            "INSERT INTO sync_outbox(event_id,entity,entity_id,operation,payload,created_at) VALUES(?,?,?,?,?,?)",
            (ident(), entity, entity_id, operation, json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True), stamp()),
        )

    def list_rows(self, table: str, search: str = "", limit: int = 1000) -> list[dict[str, Any]]:
        if table not in self.TABLES:
            raise ValueError("Módulo no disponible.")
        fields = self.SEARCH.get(table, self.TABLES[table])
        sql = f"SELECT * FROM {table}"
        args: list[Any] = []
        if search.strip():
            sql += " WHERE " + " OR ".join(f"CAST({field} AS TEXT) LIKE ?" for field in fields)
            args.extend([f"%{search.strip()}%"] * len(fields))
        if table in {"clients", "suppliers", "inventory_items", "service_orders", "devices"}:
            sql += (" AND " if " WHERE " in sql else " WHERE ") + "deleted_at IS NULL"
        sql += " ORDER BY rowid DESC LIMIT ?"
        args.append(limit)
        with self.database.connect() as db:
            return [dict(r) for r in db.execute(sql, args).fetchall()]

    def save_record(self, table: str, data: dict[str, Any], record_id: str | None = None) -> str:
        if table not in self.TABLES:
            raise ValueError("No se permite modificar este módulo.")
        fields = self.TABLES[table]
        values = {key: data.get(key) for key in fields}
        if table == "inventory_items":
            values["sku"] = str(values.get("sku") or "").strip() or None
            values["barcode"] = str(values.get("barcode") or "").strip() or None
            values["category"] = str(values.get("category") or "General").strip() or "General"
            values["location"] = str(values.get("location") or "").strip()
        if table in {"clients", "suppliers"} and not str(values.get("name") or "").strip():
            raise ValueError("El nombre es obligatorio.")
        if table == "inventory_items":
            if not str(values.get("name") or "").strip():
                raise ValueError("El nombre del artículo es obligatorio.")
            for key in ("stock", "min_stock", "cost", "price"):
                values[key] = float(values.get(key) or 0)
                if values[key] < 0:
                    raise ValueError("Existencias y precios no pueden ser negativos.")
            if values.get("wholesale_price") in ("", None):
                values["wholesale_price"] = None
            else:
                values["wholesale_price"] = float(values["wholesale_price"])
        if table == "settings":
            values["key"] = str(values.get("key") or "").strip()
            if not values["key"]:
                raise ValueError("La clave de configuración es obligatoria.")
        if table == "users" and not str(values.get("username") or "").strip():
            raise ValueError("El usuario es obligatorio.")
        current = stamp()
        with self.database.connect() as db:
            if record_id:
                if table == "inventory_items":
                    previous=db.execute("SELECT price FROM inventory_items WHERE id=?",(record_id,)).fetchone()
                    if previous and round(float(previous["price"] or 0),2)!=round(float(values.get("price") or 0),2):
                        db.execute("INSERT INTO inventory_price_history(id,inventory_item_id,old_price,new_price,changed_at) VALUES(?,?,?,?,?)",(ident(),record_id,float(previous["price"] or 0),float(values.get("price") or 0),current))
                update_fields = [key for key in fields if key != "created_at"]
                assignments = ", ".join(f"{key}=:{key}" for key in update_fields)
                values["id"] = record_id
                if table == "settings":
                    db.execute("UPDATE settings SET value=:value WHERE key=:key", values)
                else:
                    db.execute(f"UPDATE {table} SET {assignments} WHERE id=:id", values)
                self._queue(db, table.rstrip("s"), record_id, "UPDATE", values)
                return record_id
            new_id = ident()
            if table == "settings":
                db.execute("INSERT INTO settings(key,value) VALUES(:key,:value) ON CONFLICT(key) DO UPDATE SET value=excluded.value", values)
                new_id = values["key"]
            else:
                columns = list(fields)
                if table == "users":
                    values["id"], values["created_at"] = new_id, current
                    columns = ["id", *columns]
                elif table in {"clients", "suppliers", "inventory_items", "devices"}:
                    values["id"], values["created_at"], values["updated_at"] = new_id, current, current
                    columns = ["id", *columns, "created_at", "updated_at"]
                else:
                    values["id"] = new_id
                    columns = ["id", *columns]
                db.execute(f"INSERT INTO {table}({','.join(columns)}) VALUES({','.join(':'+c for c in columns)})", values)
            self._queue(db, table.rstrip("s"), new_id, "CREATE", values)
            return new_id

    def delete_record(self, table: str, record_id: str) -> None:
        if table not in self.TABLES or table in {"settings", "users"}:
            raise ValueError("La eliminación de este registro requiere una operación administrativa.")
        with self.database.connect() as db:
            if table in {"clients", "suppliers", "inventory_items", "service_orders", "devices"}:
                db.execute(f"UPDATE {table} SET deleted_at=?,updated_at=? WHERE id=?", (stamp(), stamp(), record_id))
            else:
                db.execute(f"DELETE FROM {table} WHERE id=?", (record_id,))
            self._queue(db, table.rstrip("s"), record_id, "DELETE", {"id": record_id})

    def supplier_catalog_items(self, supplier_id: str) -> list[dict[str, Any]]:
        with self.database.connect() as db:
            return [
                dict(row)
                for row in db.execute(
                    """SELECT * FROM supplier_catalog_items
                       WHERE supplier_id=? AND active=1 ORDER BY name COLLATE NOCASE""",
                    (supplier_id,),
                ).fetchall()
            ]

    def save_supplier_catalog_item(self, supplier_id: str, data: dict[str, Any]) -> str:
        name = str(data.get("name") or "").strip()
        category = str(data.get("category") or "Refacciones").strip() or "Refacciones"
        markup_type = str(data.get("markup_type") or "PERCENT").upper()
        stock = float(data.get("stock") or 0)
        cost = float(data.get("cost") or 0)
        markup_value = float(data.get("markup_value") or 0)
        if not name:
            raise ValueError("El nombre del artículo es obligatorio.")
        if min(stock, cost, markup_value) < 0:
            raise ValueError("Existencia, costo e incremento no pueden ser negativos.")
        if markup_type not in {"PERCENT", "FIXED"}:
            raise ValueError("Tipo de incremento no válido.")
        current = stamp()
        item_id = ident()
        with self.database.connect() as db:
            if not db.execute(
                "SELECT id FROM suppliers WHERE id=? AND deleted_at IS NULL", (supplier_id,)
            ).fetchone():
                raise ValueError("No se encontró el proveedor.")
            db.execute(
                """INSERT INTO supplier_catalog_items
                   (id,supplier_id,name,barcode,sku,category,stock,cost,markup_type,markup_value,active,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,1,?)""",
                (item_id, supplier_id, name, str(data.get("barcode") or "").strip(),
                 str(data.get("sku") or "").strip(), category, stock, cost,
                 markup_type, markup_value, current),
            )
        return item_id

    def create_device(self, data: dict[str, Any]) -> str:
        return self.save_record("devices", data)

    def create_order(self, data: dict[str, Any]) -> str:
        client_id = str(data.get("client_id") or "")
        failure = str(data.get("failure_description") or "").strip()
        if not client_id or not failure:
            raise ValueError("Selecciona un cliente y describe la falla.")
        order_id, current = ident(), stamp()
        with self.database.connect() as db:
            client = db.execute("SELECT id FROM clients WHERE id=? AND deleted_at IS NULL", (client_id,)).fetchone()
            if not client:
                raise ValueError("El cliente ya no existe.")
            seq = db.execute("SELECT COUNT(*)+1 FROM service_orders").fetchone()[0]
            folio = f"EF-{datetime.now().strftime('%y%m')}-{seq:05d}"
            total = float(data.get("total") or data.get("labor") or 0)
            record = {"id": order_id, "folio": folio, "client_id": client_id, "device_id": data.get("device_id"), "status": "REGISTRADO", "failure_description": failure, "diagnosis": data.get("diagnosis", ""), "technician": data.get("technician", ""), "received_at": current, "estimated_delivery_at": data.get("estimated_delivery_at"), "labor": float(data.get("labor") or 0), "parts_total": 0, "discount": float(data.get("discount") or 0), "total": total, "paid": 0, "deposit": 0, "warranty_days": int(data.get("warranty_days") or 30), "notes": data.get("notes", ""), "created_at": current, "updated_at": current}
            db.execute("""INSERT INTO service_orders(id,folio,client_id,device_id,status,failure_description,diagnosis,technician,received_at,estimated_delivery_at,labor,parts_total,discount,total,paid,deposit,warranty_days,notes,created_at,updated_at)
              VALUES(:id,:folio,:client_id,:device_id,:status,:failure_description,:diagnosis,:technician,:received_at,:estimated_delivery_at,:labor,:parts_total,:discount,:total,:paid,:deposit,:warranty_days,:notes,:created_at,:updated_at)""", record)
            db.execute("INSERT INTO order_events(id,order_id,from_status,to_status,description,created_at) VALUES(?,?,?,?,?,?)", (ident(), order_id, None, "REGISTRADO", "Equipo recibido", current))
            self._queue(db, "service_order", order_id, "CREATE", record)
        return order_id

    def transition_order(self, order_id: str, target: str, description: str = "") -> None:
        aliases = {"RECIBIDO": "REGISTRADO", "ESPERA_AUTORIZACION": "ESPERANDO_AUTORIZACION", "REPARACION": "EN_REPARACION"}
        target = aliases.get(target, target)
        transitions = {"REGISTRADO":{"DIAGNOSTICO","EN_REPARACION","CANCELADO"}, "DIAGNOSTICO":{"ESPERANDO_AUTORIZACION","EN_REPARACION","NO_REPARABLE","CANCELADO"}, "ESPERANDO_AUTORIZACION":{"EN_REPARACION","CANCELADO"}, "EN_REPARACION":{"LISTO","CANCELADO"}, "LISTO":{"EN_REPARACION","ENTREGADO"}, "NO_REPARABLE":{"ENTREGADO"}, "ENTREGADO":set(), "CANCELADO":set()}
        current_time = stamp()
        with self.database.connect() as db:
            row = db.execute("SELECT status FROM service_orders WHERE id=?", (order_id,)).fetchone()
            if not row:
                raise ValueError("No se encontró la orden.")
            old = aliases.get(row["status"], row["status"])
            if target != old and target not in transitions.get(old, set()):
                raise ValueError(f"No se permite cambiar de {old} a {target}.")
            db.execute("UPDATE service_orders SET status=?,updated_at=?,version=version+1 WHERE id=?", (target,current_time,order_id))
            db.execute("INSERT INTO order_events(id,order_id,from_status,to_status,description,created_at) VALUES(?,?,?,?,?,?)", (ident(),order_id,old,target,description or "Cambio de estado",current_time))
            self._queue(db,"service_order",order_id,"EVENT",{"from_status":old,"to_status":target,"description":description,"created_at":current_time})

    def add_order_part(self, order_id: str, item_id: str, quantity: float) -> None:
        if quantity <= 0: raise ValueError("La cantidad debe ser mayor a cero.")
        current = stamp()
        with self.database.connect() as db:
            order = db.execute("SELECT id FROM service_orders WHERE id=?", (order_id,)).fetchone()
            item = db.execute("SELECT * FROM inventory_items WHERE id=? AND deleted_at IS NULL", (item_id,)).fetchone()
            if not order or not item: raise ValueError("Orden o artículo no encontrado.")
            if float(item["stock"]) < quantity: raise ValueError("Existencia insuficiente.")
            line_total = float(item["price"]) * quantity
            db.execute("INSERT INTO order_parts(id,order_id,item_id,description,quantity,unit_price,line_total) VALUES(?,?,?,?,?,?,?)", (ident(),order_id,item_id,item["name"],quantity,item["price"],line_total))
            db.execute("UPDATE inventory_items SET stock=stock-?,updated_at=? WHERE id=?", (quantity,current,item_id))
            db.execute("INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,related_order_id,created_at) VALUES(?,?,?,?,?,?,?)", (ident(),item_id,"OUT",quantity,"Refacción orden "+order_id,order_id,current))
            db.execute("UPDATE service_orders SET parts_total=parts_total+?,total=total+?,updated_at=? WHERE id=?", (line_total,line_total,current,order_id))
            self._queue(db,"service_order",order_id,"UPDATE",{"parts_total_delta":line_total,"item_id":item_id,"quantity":quantity})

    def record_order_payment(self, order_id: str, amount: float, method: str, reference: str = "") -> None:
        if amount <= 0: raise ValueError("El pago debe ser mayor a cero.")
        current = stamp()
        with self.database.connect() as db:
            order = db.execute("SELECT folio,total,paid FROM service_orders WHERE id=?", (order_id,)).fetchone()
            if not order: raise ValueError("Orden no encontrada.")
            if amount > float(order["total"])-float(order["paid"])+0.00001: raise ValueError("El pago supera el saldo pendiente.")
            db.execute("INSERT INTO payments(id,order_id,amount,method,reference,created_at) VALUES(?,?,?,?,?,?)", (ident(),order_id,amount,method,reference,current))
            db.execute("UPDATE service_orders SET paid=paid+?,updated_at=? WHERE id=?", (amount,current,order_id))
            db.execute("INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at,related_order_id) VALUES(?,?,?,?,?,?,?)", (ident(),"IN",amount,"Pago orden "+order["folio"],reference or method,current,order_id))
            self._queue(db,"service_order",order_id,"PAYMENT",{"amount":amount,"method":method,"reference":reference,"created_at":current})

    def create_sale_cart(self, items: list[dict[str, Any]], payment_method: str, discount: float = 0, client_id: str | None = None, notes: str = "") -> str:
        if not items: raise ValueError("Agrega al menos un producto.")
        sale_id, current = ident(), stamp()
        with self.database.connect() as db:
            prepared=[]; subtotal=0.0; requested={}
            for line in items:
                item=db.execute("SELECT id,name,stock,price,wholesale_price FROM inventory_items WHERE id=? AND deleted_at IS NULL",(line["item_id"],)).fetchone()
                qty=float(line["quantity"]); price=float(line.get("unit_price", item["price"] if item else 0))
                if not item or qty<=0 or price<0: raise ValueError("Producto inexistente o datos de venta no válidos.")
                requested[item["id"]]=requested.get(item["id"],0.0)+qty
                if requested[item["id"]]>float(item["stock"])+0.000001: raise ValueError("Existencia insuficiente para la cantidad total del carrito.")
                total=round(qty*price,2); subtotal+=total
                prepared.append((item,qty,price,total))
            total=round(subtotal-float(discount),2)
            if discount<0 or total<0: raise ValueError("Descuento inválido.")
            folio=f"PV-{datetime.now().strftime('%y%m')}-{db.execute('SELECT COUNT(*)+1 FROM sales').fetchone()[0]:05d}"
            db.execute("INSERT INTO sales(id,folio,client_id,subtotal,discount,total,payment_method,amount_paid,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(sale_id,folio,client_id,subtotal,discount,total,payment_method,total,notes,current))
            for item,qty,price,line_total in prepared:
                db.execute("INSERT INTO sale_items(id,sale_id,item_id,description,quantity,unit_price,line_total) VALUES(?,?,?,?,?,?,?)",(ident(),sale_id,item["id"],item["name"],qty,price,line_total))
                db.execute("UPDATE inventory_items SET stock=stock-?,updated_at=? WHERE id=?",(qty,current,item["id"]))
                db.execute("INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) VALUES(?,?,?,?,?,?)",(ident(),item["id"],"OUT",qty,"Venta "+folio,current))
            db.execute("INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at,related_sale_id) VALUES(?,?,?,?,?,?,?)", (ident(),"IN",total,"Venta POS "+folio,payment_method,current,sale_id))
            self._queue(db,"sale",sale_id,"CREATE",{"folio":folio,"client_id":client_id,"subtotal":subtotal,"discount":discount,"total":total,"payment_method":payment_method,"items":[{"item_id":i["id"],"quantity":q,"unit_price":p,"line_total":t} for i,q,p,t in prepared]})
        return sale_id


    def adjust_inventory(self, item_id: str, delta: float, reason: str) -> None:
        if not delta or not reason.strip(): raise ValueError("Indica una cantidad distinta de cero y el motivo del ajuste.")
        current=stamp()
        with self.database.connect() as db:
            row=db.execute("SELECT stock FROM inventory_items WHERE id=? AND deleted_at IS NULL",(item_id,)).fetchone()
            if not row: raise ValueError("Artículo no encontrado.")
            new_stock=float(row["stock"])+delta
            if new_stock<0: raise ValueError("No puedes dejar existencias negativas.")
            kind="IN" if delta>0 else "OUT"
            db.execute("UPDATE inventory_items SET stock=?,updated_at=?,version=version+1 WHERE id=?",(new_stock,current,item_id))
            db.execute("INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) VALUES(?,?,?,?,?,?)",(ident(),item_id,kind,abs(delta),reason.strip(),current))
            self._queue(db,"inventory_item",item_id,"UPDATE",{"stock":new_stock,"movement_type":kind,"quantity":abs(delta),"reason":reason.strip()})

    def inventory_price_history(self, item_id: str) -> list[dict[str, Any]]:
        with self.database.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM inventory_price_history WHERE inventory_item_id=? ORDER BY changed_at DESC",(item_id,)).fetchall()]

    def sale_items(self, sale_id: str) -> list[dict[str, Any]]:
        with self.database.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM sale_items WHERE sale_id=? ORDER BY rowid",(sale_id,)).fetchall()]

    def return_sale_item(self, sale_id: str, sale_item_id: str, quantity: float, reason: str, refund_method: str = "EFECTIVO") -> None:
        if quantity<=0 or not reason.strip(): raise ValueError("Indica una cantidad y el motivo de devolución.")
        if refund_method not in {"EFECTIVO","TARJETA","TRANSFERENCIA","OTRO"}: raise ValueError("Método de reembolso no válido.")
        current=stamp()
        with self.database.connect() as db:
            row=db.execute("""SELECT si.*,s.folio,s.subtotal,s.total sale_total,s.amount_paid,i.stock
                FROM sale_items si JOIN sales s ON s.id=si.sale_id LEFT JOIN inventory_items i ON i.id=si.item_id
                WHERE si.id=? AND si.sale_id=?""",(sale_item_id,sale_id)).fetchone()
            if not row: raise ValueError("No se encontró la partida de venta.")
            ordered=float(row["quantity"]);returned=float(row["returned_quantity"] or 0)
            if quantity>ordered-returned+0.000001: raise ValueError("La cantidad supera lo que queda disponible para devolución.")
            subtotal=float(row["subtotal"] or 0);sale_total=float(row["sale_total"] or 0)
            amount=round(quantity*float(row["unit_price"])*(sale_total/subtotal if subtotal>0 else 0),2)
            return_id=ident()
            db.execute("INSERT INTO sale_returns(id,sale_id,amount,reason,created_at) VALUES(?,?,?,?,?)",(return_id,sale_id,amount,reason.strip(),current))
            db.execute("INSERT INTO sale_return_items(id,return_id,sale_item_id,item_id,quantity,amount) VALUES(?,?,?,?,?,?)",(ident(),return_id,sale_item_id,row["item_id"],quantity,amount))
            db.execute("UPDATE sale_items SET returned_quantity=returned_quantity+? WHERE id=?",(quantity,sale_item_id))
            if row["item_id"]:
                db.execute("UPDATE inventory_items SET stock=stock+?,updated_at=? WHERE id=?",(quantity,current,row["item_id"]))
                db.execute("INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) VALUES(?,?,?,?,?,?)",(ident(),row["item_id"],"IN",quantity,"Devolución venta "+row["folio"],current))
            new_total=max(0.0,round(sale_total-amount,2));paid=max(0.0,round(float(row["amount_paid"] or 0)-amount,2))
            status="RETURNED" if new_total<=0.00001 else "PARTIALLY_RETURNED"
            db.execute("UPDATE sales SET total=?,amount_paid=?,status=? WHERE id=?",(new_total,paid,status,sale_id))
            if amount>0:
                db.execute("INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at,payment_method,related_sale_id) VALUES(?,?,?,?,?,?,?,?)",(ident(),"OUT",amount,"Reembolso venta "+row["folio"],refund_method,current,refund_method,sale_id))
            self._queue(db,"sale",sale_id,"RETURN_ITEM",{"return_id":return_id,"sale_item_id":sale_item_id,"quantity":quantity,"amount":amount,"reason":reason.strip(),"refund_method":refund_method,"status":status})

    def create_purchase_cart(self, supplier_id: str, items: list[dict[str, Any]], payment_method: str = "PENDIENTE", notes: str = "", receive_immediately: bool = True) -> str:
        if not items:
            raise ValueError("Agrega al menos un artículo a la compra.")
        purchase_id, current = ident(), stamp()
        with self.database.connect() as db:
            supplier = db.execute("SELECT id FROM suppliers WHERE id=? AND deleted_at IS NULL", (supplier_id,)).fetchone()
            if not supplier:
                raise ValueError("Selecciona un proveedor válido.")
            prepared=[]; subtotal=0.0
            for line in items:
                item=db.execute("SELECT id,name FROM inventory_items WHERE id=? AND deleted_at IS NULL",(line["item_id"],)).fetchone()
                quantity=float(line["quantity"]); unit_cost=float(line["unit_cost"])
                if not item or quantity<=0 or unit_cost<0:
                    raise ValueError("Revisa los artículos, cantidades y costos.")
                line_total=round(quantity*unit_cost,2); subtotal+=line_total
                prepared.append((item,quantity,unit_cost,line_total))
            subtotal=round(subtotal,2)
            paid=subtotal if payment_method!="PENDIENTE" else 0.0
            folio=f"CP-{datetime.now().strftime('%y%m')}-{db.execute('SELECT COUNT(*)+1 FROM purchases').fetchone()[0]:05d}"
            db.execute("INSERT INTO purchases(id,folio,supplier_id,subtotal,discount,total,status,payment_method,amount_paid,paid,notes,created_at,updated_at,received_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (purchase_id,folio,supplier_id,subtotal,0,subtotal,"RECIBIDA" if receive_immediately else "PEDIDO",payment_method,paid,paid,notes,current,current,current if receive_immediately else None))
            for item,quantity,unit_cost,line_total in prepared:
                db.execute("INSERT INTO purchase_items(id,purchase_id,item_id,description,quantity,unit_cost,line_total,received_quantity) VALUES(?,?,?,?,?,?,?,?)",
                    (ident(),purchase_id,item["id"],item["name"],quantity,unit_cost,line_total,quantity if receive_immediately else 0))
                if receive_immediately:
                    db.execute("UPDATE inventory_items SET stock=stock+?,cost=?,updated_at=?,version=version+1 WHERE id=?",(quantity,unit_cost,current,item["id"]))
                    db.execute("INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) VALUES(?,?,?,?,?,?)",(ident(),item["id"],"IN",quantity,"Compra "+folio,current))
            if paid>0:
                db.execute("INSERT INTO purchase_payments(id,purchase_id,amount,method,created_at) VALUES(?,?,?,?,?)",(ident(),purchase_id,paid,payment_method,current))
                db.execute("INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at,payment_method,related_purchase_id) VALUES(?,?,?,?,?,?,?,?)",(ident(),"OUT",paid,"Pago compra "+folio,payment_method,current,payment_method,purchase_id))
            self._queue(db,"purchase",purchase_id,"CREATE",{"folio":folio,"supplier_id":supplier_id,"subtotal":subtotal,"total":subtotal,"paid":paid,"amount_paid":paid,"status":"RECIBIDA" if receive_immediately else "PEDIDO","receive_immediately":receive_immediately,"payment_method":payment_method,"notes":notes,"items":[{"item_id":item["id"],"quantity":quantity,"unit_cost":unit_cost,"line_total":line_total} for item,quantity,unit_cost,line_total in prepared]})
        return purchase_id

    def create_purchase(self, supplier_id: str, item_id: str, quantity: float, unit_cost: float, payment_method: str = "PENDIENTE", notes: str = "") -> str:
        return self.create_purchase_cart(supplier_id,[{"item_id":item_id,"quantity":quantity,"unit_cost":unit_cost}],payment_method,notes)

    def record_purchase_payment(self, purchase_id: str, amount: float, method: str, reference: str = "") -> None:
        if amount <= 0:
            raise ValueError("El abono debe ser mayor a cero.")
        if method not in {"EFECTIVO", "TARJETA", "TRANSFERENCIA", "OTRO"}:
            raise ValueError("Método de pago no válido.")
        current = stamp()
        with self.database.connect() as db:
            purchase = db.execute(
                "SELECT folio,total,amount_paid,paid FROM purchases WHERE id=?",
                (purchase_id,),
            ).fetchone()
            if not purchase:
                raise ValueError("No se encontró la compra.")
            paid = max(float(purchase["amount_paid"] or 0), float(purchase["paid"] or 0))
            balance = max(0.0, float(purchase["total"] or 0) - paid)
            if amount > balance + 0.000001:
                raise ValueError("El abono supera el saldo pendiente de la compra.")
            new_paid = round(paid + amount, 2)
            db.execute(
                "UPDATE purchases SET amount_paid=?,paid=?,payment_method=?,updated_at=? WHERE id=?",
                (new_paid, new_paid, method, current, purchase_id),
            )
            db.execute(
                "INSERT INTO purchase_payments(id,purchase_id,amount,method,reference,created_at) VALUES(?,?,?,?,?,?)",
                (ident(), purchase_id, amount, method, reference.strip(), current),
            )
            db.execute(
                "INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at,payment_method,related_purchase_id) VALUES(?,?,?,?,?,?,?,?)",
                (ident(), "OUT", amount, "Abono compra " + purchase["folio"], reference.strip() or method, current, method, purchase_id),
            )
            self._queue(
                db,
                "purchase",
                purchase_id,
                "PAYMENT",
                {"amount": amount, "method": method, "reference": reference.strip(), "amount_paid": new_paid},
            )

    def purchase_items(self, purchase_id: str) -> list[dict[str, Any]]:
        with self.database.connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM purchase_items WHERE purchase_id=? ORDER BY rowid",(purchase_id,)).fetchall()]

    def receive_purchase_item(self, purchase_id: str, purchase_item_id: str, quantity: float) -> None:
        if quantity<=0: raise ValueError("La cantidad recibida debe ser mayor a cero.")
        current=stamp()
        with self.database.connect() as db:
            row=db.execute("""SELECT pi.*,p.folio,p.status purchase_status,i.stock FROM purchase_items pi
                JOIN purchases p ON p.id=pi.purchase_id JOIN inventory_items i ON i.id=pi.item_id
                WHERE pi.id=? AND pi.purchase_id=?""",(purchase_item_id,purchase_id)).fetchone()
            if not row: raise ValueError("No se encontró la partida de compra.")
            if row["purchase_status"]=="CANCELADA": raise ValueError("La compra está cancelada.")
            ordered=float(row["quantity"]);received=float(row["received_quantity"] or 0)
            if quantity>ordered-received+0.000001: raise ValueError("La cantidad supera lo pendiente por recibir.")
            db.execute("UPDATE purchase_items SET received_quantity=received_quantity+? WHERE id=?",(quantity,purchase_item_id))
            db.execute("UPDATE inventory_items SET stock=stock+?,updated_at=? WHERE id=?",(quantity,current,row["item_id"]))
            db.execute("INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) VALUES(?,?,?,?,?,?)",(ident(),row["item_id"],"IN",quantity,"Recepción de compra "+row["folio"],current))
            pending=db.execute("SELECT COUNT(*) FROM purchase_items WHERE purchase_id=? AND received_quantity<quantity-0.000001",(purchase_id,)).fetchone()[0]
            status="RECIBIDA" if pending==0 else "RECIBIDA_PARCIAL"
            db.execute("UPDATE purchases SET status=?,received_at=?,updated_at=? WHERE id=?",(status,current,current,purchase_id))
            self._queue(db,"purchase",purchase_id,"RECEIVE_ITEMS",{"purchase_item_id":purchase_item_id,"item_id":row["item_id"],"quantity":quantity,"status":status})

    def return_purchase_item(self, purchase_id: str, purchase_item_id: str, quantity: float, reason: str) -> None:
        if quantity<=0 or not reason.strip(): raise ValueError("Indica la cantidad y el motivo de devolución.")
        current=stamp()
        with self.database.connect() as db:
            row=db.execute("""SELECT pi.*,p.folio,p.total purchase_total,p.amount_paid,p.paid,i.stock
                FROM purchase_items pi JOIN purchases p ON p.id=pi.purchase_id
                JOIN inventory_items i ON i.id=pi.item_id WHERE pi.id=? AND pi.purchase_id=?""",(purchase_item_id,purchase_id)).fetchone()
            if not row:raise ValueError("No se encontró la partida de compra.")
            received=float(row["received_quantity"] or 0);returned=float(row["returned_quantity"] or 0)
            if quantity>received-returned+0.000001:raise ValueError("La cantidad supera lo recibido y disponible para devolver.")
            if float(row["stock"])<quantity:raise ValueError("No hay existencias suficientes para devolver al proveedor.")
            amount=round(quantity*float(row["unit_cost"]),2);old_total=float(row["purchase_total"]);paid=max(float(row["amount_paid"] or row["paid"] or 0),float(row["paid"] or 0))
            new_total=max(0.0,round(old_total-amount,2));cash_refund=min(paid,amount);new_paid=max(0.0,round(paid-cash_refund,2))
            return_id=ident()
            db.execute("INSERT INTO purchase_returns(id,purchase_id,amount,reason,created_at) VALUES(?,?,?,?,?)",(return_id,purchase_id,amount,reason.strip(),current))
            db.execute("INSERT INTO purchase_return_items(id,return_id,purchase_item_id,item_id,quantity,amount) VALUES(?,?,?,?,?,?)",(ident(),return_id,purchase_item_id,row["item_id"],quantity,amount))
            db.execute("UPDATE purchase_items SET returned_quantity=returned_quantity+? WHERE id=?",(quantity,purchase_item_id))
            db.execute("UPDATE inventory_items SET stock=stock-?,updated_at=? WHERE id=?",(quantity,current,row["item_id"]))
            db.execute("INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) VALUES(?,?,?,?,?,?)",(ident(),row["item_id"],"OUT",quantity,"Devolución proveedor "+row["folio"],current))
            db.execute("UPDATE purchases SET total=?,amount_paid=?,paid=?,updated_at=? WHERE id=?",(new_total,new_paid,new_paid,current,purchase_id))
            if cash_refund>0:
                db.execute("INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at,related_purchase_id) VALUES(?,?,?,?,?,?,?)",(ident(),"IN",cash_refund,"Reembolso proveedor "+row["folio"],reason.strip(),current,purchase_id))
            self._queue(db,"purchase",purchase_id,"RETURN_ITEM",{"return_id":return_id,"purchase_item_id":purchase_item_id,"quantity":quantity,"amount":amount,"cash_refund":cash_refund,"reason":reason.strip()})

    def add_cash_movement(self, income: bool, amount: float, concept: str, reference: str = "") -> str:
        if amount <= 0 or not concept.strip():
            raise ValueError("Captura un concepto y un importe mayor a cero.")
        movement_id, current = ident(), stamp()
        kind = "IN" if income else "OUT"
        with self.database.connect() as db:
            db.execute("INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at) VALUES(?,?,?,?,?,?)",(movement_id,kind,amount,concept.strip(),reference.strip(),current))
            self._queue(db,"cash_movement",movement_id,"CREATE",{"movement_type":kind,"amount":amount,"concept":concept.strip(),"reference":reference.strip(),"created_at":current})
        return movement_id

    def close_cash_cut(self, counted: float, notes: str = "") -> str:
        cut_id,current=ident(),stamp()
        expected=self.cash_summary()["balance"]
        with self.database.connect() as db:
            previous=db.execute("SELECT closed_at FROM cash_cuts ORDER BY closed_at DESC LIMIT 1").fetchone()
            opened=previous["closed_at"] if previous else "Inicio de operaciones"
            if previous:
                row=db.execute("SELECT COALESCE(SUM(CASE WHEN movement_type='IN' THEN amount ELSE -amount END),0) FROM cash_movements WHERE created_at>?",(opened,)).fetchone()
                expected=float(row[0] or 0)
            db.execute("INSERT INTO cash_cuts(id,opened_at,closed_at,expected,counted,difference,notes) VALUES(?,?,?,?,?,?,?)",(cut_id,opened,current,expected,counted,counted-expected,notes))
            self._queue(db,"cash_cut",cut_id,"CREATE",{"opened_at":opened,"closed_at":current,"expected":expected,"counted":counted,"difference":counted-expected,"notes":notes})
        return cut_id


    def update_order(self, order_id: str, data: dict[str, Any]) -> None:
        with self.database.connect() as db:
            row=db.execute("SELECT parts_total FROM service_orders WHERE id=?",(order_id,)).fetchone()
            if not row: raise ValueError("No se encontró la orden.")
            labor=float(data.get("labor") or 0); discount=float(data.get("discount") or 0)
            parts=float(row["parts_total"] or 0); total=labor+parts-discount
            if min(labor,discount,total)<0: raise ValueError("Importes de orden no válidos.")
            current=stamp()
            db.execute("UPDATE service_orders SET diagnosis=?,technician=?,labor=?,discount=?,total=?,warranty_days=?,estimated_delivery_at=?,notes=?,updated_at=?,version=version+1 WHERE id=?",
                (data.get("diagnosis",""),data.get("technician",""),labor,discount,total,int(data.get("warranty_days") or 0),data.get("estimated_delivery_at"),data.get("notes",""),current,order_id))
            self._queue(db,"service_order",order_id,"UPDATE",{"diagnosis":data.get("diagnosis",""),"technician":data.get("technician",""),"labor":labor,"discount":discount,"total":total,"warranty_days":int(data.get("warranty_days") or 0),"estimated_delivery_at":data.get("estimated_delivery_at"),"notes":data.get("notes","")})

    def add_evidence(self, order_id: str, file_path: str, caption: str, kind: str = "document") -> str:
        import hashlib
        from pathlib import Path
        path=Path(file_path)
        if not path.is_file(): raise ValueError("No se encontró el archivo seleccionado.")
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        evidence_id=ident(); current=stamp()
        with self.database.connect() as db:
            if not db.execute("SELECT id FROM service_orders WHERE id=?",(order_id,)).fetchone(): raise ValueError("No se encontró la orden.")
            db.execute("INSERT INTO evidences(id,order_id,file_path,file_hash,caption,kind,created_at) VALUES(?,?,?,?,?,?,?)",(evidence_id,order_id,str(path.resolve()),digest,caption,kind,current))
            self._queue(db,"evidence",evidence_id,"CREATE",{"order_id":order_id,"file_hash":digest,"caption":caption,"kind":kind,"file_name":path.name,"created_at":current})
        return evidence_id

    def order_details(self, order_id: str) -> dict[str, Any]:
        with self.database.connect() as db:
            order=db.execute("SELECT o.*,c.name client_name,c.phone client_phone,d.brand,d.model,d.imei,d.serial FROM service_orders o JOIN clients c ON c.id=o.client_id LEFT JOIN devices d ON d.id=o.device_id WHERE o.id=?",(order_id,)).fetchone()
            if not order: raise ValueError("No se encontró la orden.")
            events=db.execute("SELECT * FROM order_events WHERE order_id=? ORDER BY created_at",(order_id,)).fetchall()
            payments=db.execute("SELECT * FROM payments WHERE order_id=? ORDER BY created_at",(order_id,)).fetchall()
            parts=db.execute("SELECT * FROM order_parts WHERE order_id=?",(order_id,)).fetchall()
            evidence=db.execute("SELECT * FROM evidences WHERE order_id=? ORDER BY created_at",(order_id,)).fetchall()
            warranty=db.execute("SELECT * FROM warranties WHERE order_id=?",(order_id,)).fetchone()
        return {"order":dict(order),"events":[dict(x) for x in events],"payments":[dict(x) for x in payments],"parts":[dict(x) for x in parts],"evidence":[dict(x) for x in evidence],"warranty":dict(warranty) if warranty else None}

    def dashboard(self) -> dict[str, Any]:
        with self.database.connect() as db:
            orders=db.execute("SELECT COUNT(*) total,SUM(CASE WHEN status NOT IN ('ENTREGADO','CANCELADO') THEN 1 ELSE 0 END) active,SUM(CASE WHEN status='LISTO' THEN 1 ELSE 0 END) ready FROM service_orders WHERE deleted_at IS NULL").fetchone()
            clients=db.execute("SELECT COUNT(*) FROM clients WHERE deleted_at IS NULL").fetchone()[0]
            low=db.execute("SELECT COUNT(*) FROM inventory_items WHERE stock<=min_stock AND deleted_at IS NULL").fetchone()[0]
            sales=db.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE date(created_at)=date('now','localtime')").fetchone()[0]
            purchases=db.execute("SELECT COALESCE(SUM(total),0) FROM purchases WHERE date(created_at)=date('now','localtime')").fetchone()[0]
            cash=db.execute("SELECT COALESCE(SUM(CASE WHEN movement_type='IN' THEN amount ELSE -amount END),0) FROM cash_movements").fetchone()[0]
            recent=db.execute("SELECT o.id,o.folio,o.status,o.failure_description,c.name client FROM service_orders o JOIN clients c ON c.id=o.client_id WHERE o.deleted_at IS NULL ORDER BY o.created_at DESC LIMIT 10").fetchall()
        return {"orders_total":orders["total"] or 0,"orders_active":orders["active"] or 0,"orders_ready":orders["ready"] or 0,"clients":clients,"low_stock":low,"sales_today":float(sales or 0),"purchases_today":float(purchases or 0),"cash_balance":float(cash or 0),"recent":[dict(r) for r in recent]}

    def report(self, kind: str) -> list[dict[str, Any]]:
        queries = {
            "Ventas": "SELECT folio,total,discount,payment_method,created_at FROM sales ORDER BY created_at DESC",
            "Compras": "SELECT folio,total,amount_paid,status,created_at FROM purchases ORDER BY created_at DESC",
            "Órdenes": "SELECT folio,status,total,paid,technician,created_at FROM service_orders WHERE deleted_at IS NULL ORDER BY created_at DESC",
            "Inventario bajo": "SELECT sku,name,stock,min_stock,cost,price FROM inventory_items WHERE stock<=min_stock AND deleted_at IS NULL ORDER BY name",
            "Clientes": "SELECT c.name,c.phone,COUNT(o.id) orders,COALESCE(SUM(o.total),0) billed FROM clients c LEFT JOIN service_orders o ON o.client_id=c.id WHERE c.deleted_at IS NULL GROUP BY c.id ORDER BY c.name",
        }
        with self.database.connect() as db:
            return [dict(r) for r in db.execute(queries[kind]).fetchall()]

    def cash_summary(self) -> dict[str, float]:
        with self.database.connect() as db:
            rows=db.execute("SELECT movement_type,COALESCE(SUM(amount),0) amount FROM cash_movements GROUP BY movement_type").fetchall()
        values={r["movement_type"]:float(r["amount"] or 0) for r in rows}
        return {"income":values.get("IN",0),"expense":values.get("OUT",0),"balance":values.get("IN",0)-values.get("OUT",0)}

    def create_quotation(self, client_id: str | None, items: list[dict[str, Any]], discount: float = 0, valid_days: int = 15, notes: str = "") -> str:
        if not items: raise ValueError("Agrega al menos un concepto a la cotización.")
        if discount<0 or valid_days<1: raise ValueError("Descuento o vigencia no válidos.")
        quote_id,current=ident(),stamp()
        with self.database.connect() as db:
            prepared=[];subtotal=0.0
            for line in items:
                description=str(line.get("description") or "").strip();quantity=float(line.get("quantity") or 0);price=float(line.get("unit_price") or 0)
                if not description or quantity<=0 or price<0: raise ValueError("Cada concepto necesita descripción, cantidad y precio válidos.")
                total=round(quantity*price,2);subtotal+=total;prepared.append((line.get("item_id"),description,quantity,price,total))
            subtotal=round(subtotal,2);total=round(subtotal-discount,2)
            if total<0:raise ValueError("El descuento no puede superar el subtotal.")
            folio=f"COT-{datetime.now().strftime('%y%m')}-{db.execute('SELECT COUNT(*)+1 FROM quotations').fetchone()[0]:05d}"
            valid=(datetime.now(UTC)+timedelta(days=valid_days)).date().isoformat()
            db.execute("INSERT INTO quotations(id,folio,client_id,status,subtotal,discount,total,valid_until,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(quote_id,folio,client_id,"PENDIENTE",subtotal,discount,total,valid,notes,current))
            for item_id,description,quantity,price,line_total in prepared:
                db.execute("INSERT INTO quotation_items(id,quotation_id,item_id,description,quantity,unit_price,line_total) VALUES(?,?,?,?,?,?,?)",(ident(),quote_id,item_id,description,quantity,price,line_total))
            self._queue(db,"quotation",quote_id,"CREATE",{"folio":folio,"client_id":client_id,"subtotal":subtotal,"discount":discount,"total":total,"valid_until":valid,"notes":notes,"items":[{"item_id":i,"description":d,"quantity":q,"unit_price":p,"line_total":t} for i,d,q,p,t in prepared]})
        return quote_id

    def quotation_details(self, quote_id: str) -> dict[str, Any]:
        with self.database.connect() as db:
            quote=db.execute("SELECT q.*,c.name client_name,c.phone client_phone FROM quotations q LEFT JOIN clients c ON c.id=q.client_id WHERE q.id=?",(quote_id,)).fetchone()
            if not quote:raise ValueError("Cotización no encontrada.")
            items=db.execute("SELECT * FROM quotation_items WHERE quotation_id=?",(quote_id,)).fetchall()
        return {"quote":dict(quote),"items":[dict(x) for x in items]}

    def create_warranty(self, order_id: str, days: int, terms: str) -> str:
        if days < 0:
            raise ValueError("La vigencia no puede ser negativa.")
        start = datetime.now(UTC)
        end = start + timedelta(days=days)
        with self.database.connect() as db:
            existing = db.execute(
                "SELECT id FROM warranties WHERE order_id=?", (order_id,)
            ).fetchone()
            warranty_id = str(existing["id"]) if existing else ident()
            db.execute(
                """INSERT INTO warranties(id,order_id,starts_at,ends_at,days,terms,status)
                   VALUES(?,?,?,?,?,?,?)
                   ON CONFLICT(order_id) DO UPDATE SET
                     starts_at=excluded.starts_at,ends_at=excluded.ends_at,
                     days=excluded.days,terms=excluded.terms,status='VIGENTE'""",
                (warranty_id, order_id, start.isoformat(), end.isoformat(), days, terms, "VIGENTE"),
            )
            self._queue(
                db,
                "warranty",
                warranty_id,
                "UPDATE" if existing else "CREATE",
                {"order_id": order_id, "starts_at": start.isoformat(), "ends_at": end.isoformat(),
                 "days": days, "terms": terms, "status": "VIGENTE"},
            )
        return warranty_id
