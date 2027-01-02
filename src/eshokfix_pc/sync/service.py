from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from eshokfix_pc.enterprise_licensing import (
    EnterpriseLicenseError,
    EnterpriseLicenseManager,
)
from eshokfix_pc.storage.database import Database
from eshokfix_pc.sync.client import LecturaClient

ENTITY_TYPES = {
    "client": "crm.client",
    "supplier": "crm.supplier",
    "inventory_item": "catalog.product",
    "service_order": "service.order",
    "sale": "sales.ticket",
    "purchase": "purchases.order",
    "cash_movement": "cash.movement",
    "cash_cut": "cash.cut",
    "inventory_movement": "catalog.stock",
}


def _now() -> str:
    return datetime.now(UTC).isoformat()


class LecturaSyncService:
    """Durable push/pull coordinator using App Manager's Lectura protocol."""

    def __init__(self, database: Database, license_manager: EnterpriseLicenseManager) -> None:
        self.database = database
        self.license_manager = license_manager

    def _authorized_client(self) -> tuple[LecturaClient, dict[str, Any]]:
        allowed, reason, state = self.license_manager.authorization()
        if not allowed or state is None:
            raise EnterpriseLicenseError(reason)
        client = LecturaClient(state["server_url"], state["activation_token"], state["installation_id"])
        return client, state

    def _mapping(self, entity: str, local_id: str) -> tuple[str, int]:
        with self.database.connect() as db:
            row = db.execute(
                "SELECT remote_id,last_sequence FROM lectura_entity_map WHERE entity=? AND local_id=?",
                (entity, local_id),
            ).fetchone()
            if row:
                return row["remote_id"], int(row["last_sequence"])
            remote_id = str(uuid.uuid4())
            db.execute(
                "INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES(?,?,?,0)",
                (entity, local_id, remote_id),
            )
            return remote_id, 0

    def _snapshot(self, entity: str, local_id: str, queued: dict[str, Any]) -> dict[str, Any]:
        table = {
            "client": "clients", "supplier": "suppliers", "inventory_item": "inventory_items",
            "service_order": "service_orders", "sale": "sales", "purchase": "purchases",
            "cash_movement": "cash_movements", "cash_cut": "cash_cuts",
            "inventory_movement": "inventory_movements",
        }.get(entity)
        if table is None:
            raise ValueError(f"Entidad Lectura no soportada: {entity}")
        with self.database.connect() as db:
            row = db.execute(f"SELECT * FROM {table} WHERE id=?", (local_id,)).fetchone()
            if row is None:
                return {}
            payload: dict[str, Any] = dict(row)
            if entity == "service_order":
                client_local_id = str(payload.get("client_id") or "")
                client = db.execute("SELECT name,phone,whatsapp,email,address,notes,created_at,updated_at FROM clients WHERE id=?", (client_local_id,)).fetchone() if client_local_id else None
                if client is None:
                    raise EnterpriseLicenseError("La orden no tiene un cliente disponible para sincronizar.")
                payload.pop("client_id", None)
                payload["client_remote_id"] = self._mapping("client", client_local_id)[0]
                payload["client"] = dict(client)
                payload["workflow_status"] = payload.get("status") or "RECIBIDO"
                device = db.execute("SELECT brand,model,color,imei,serial,accessories,condition_note,notes FROM devices WHERE id=?", (payload.get("device_id"),)).fetchone() if payload.get("device_id") else None
                payload["device"] = dict(device) if device else {}
                payload["device_id"] = None
                payload["events"] = [dict(x) for x in db.execute("SELECT from_status,to_status,description,created_at,actor FROM order_events WHERE order_id=? ORDER BY created_at,id", (local_id,)).fetchall()]
                payload["payments"] = [dict(x) for x in db.execute("SELECT amount,method,reference,notes,created_at FROM payments WHERE order_id=? ORDER BY created_at,id", (local_id,)).fetchall()]
                payload["evidences"] = [dict(x) for x in db.execute("SELECT file_hash,caption,kind,created_at FROM evidences WHERE order_id=? ORDER BY created_at,id", (local_id,)).fetchall()]
                warranty = db.execute(
                    "SELECT starts_at,ends_at,days,terms,status FROM warranties WHERE order_id=?",
                    (local_id,),
                ).fetchone()
                payload["warranty"] = dict(warranty) if warranty else None
            elif entity == "sale":
                items = [dict(x) for x in db.execute("SELECT item_id,description,quantity,unit_price,line_total FROM sale_items WHERE sale_id=? ORDER BY id", (local_id,)).fetchall()]
                for item in items:
                    if item.get("item_id"):
                        item["item_id"] = self._mapping("inventory_item", str(item["item_id"]))[0]
                payload["items"] = items
            elif entity == "purchase":
                if payload.get("supplier_id"):
                    payload["supplier_id"] = self._mapping("supplier", str(payload["supplier_id"]))[0]
                items = [dict(x) for x in db.execute("SELECT item_id,description,quantity,unit_cost,line_total FROM purchase_items WHERE purchase_id=? ORDER BY id", (local_id,)).fetchall()]
                for item in items:
                    if item.get("item_id"):
                        item["item_id"] = self._mapping("inventory_item", str(item["item_id"]))[0]
                payload["items"] = items
            elif entity == "cash_movement":
                order_id = payload.pop("related_order_id", None)
                sale_id = payload.pop("related_sale_id", None)
                payload["order_remote_id"] = self._mapping("service_order", str(order_id))[0] if order_id else ""
                payload["sale_remote_id"] = self._mapping("sale", str(sale_id))[0] if sale_id else ""
            elif entity == "inventory_movement":
                payload["item_local_id"] = str(payload.get("item_id") or "")
            return payload

    def _push(self, client: LecturaClient) -> tuple[int, int, int]:
        pushed = conflicts = failed = 0
        with self.database.connect() as db:
            rows = db.execute(
                "SELECT event_id,entity,entity_id,operation,payload FROM sync_outbox WHERE sync_state='PENDING' ORDER BY created_at,event_id LIMIT 100"
            ).fetchall()
        for row in rows:
            event_id = row["event_id"]
            entity = row["entity"]
            local_id = str(row["entity_id"])
            entity_type = ENTITY_TYPES.get(entity)
            if entity_type is None:
                with self.database.connect() as db:
                    db.execute(
                        "UPDATE sync_outbox SET sync_state='UNSUPPORTED',last_error=? WHERE event_id=?",
                        ("Entidad pendiente de integrar en Lectura.", event_id),
                    )
                continue
            try:
                action = "delete" if row["operation"] == "DELETE" else "upsert"
                payload = {} if action == "delete" else self._snapshot(
                    entity, local_id, json.loads(row["payload"])
                )
                if action == "upsert" and not payload:
                    with self.database.connect() as db:
                        db.execute(
                            "UPDATE sync_outbox SET sync_state='UNSUPPORTED',last_error=? WHERE event_id=?",
                            ("No se pudo construir el snapshot de sincronización.", event_id),
                        )
                    continue
                if entity == "inventory_movement":
                    product_local_id = str(payload.get("item_local_id") or "")
                    if not product_local_id:
                        raise EnterpriseLicenseError("El movimiento no identifica el producto.")
                    product_remote_id = self._mapping("inventory_item", product_local_id)[0]
                    mapping_entity, mapping_local_id = "inventory_movement", local_id
                else:
                    mapping_entity, mapping_local_id = entity, local_id
                remote_id, base_sequence = self._mapping(mapping_entity, mapping_local_id)
                if entity == "inventory_movement":
                    payload["item_local_id"] = product_local_id
                    payload["product_remote_id"] = product_remote_id
                    payload.pop("id", None)
                    payload.pop("item_id", None)
                    payload.pop("related_order_id", None)
                operation = {
                    "operation_id": event_id,
                    "entity_type": entity_type,
                    "entity_id": remote_id,
                    "action": action,
                    "base_sequence": base_sequence,
                    "payload": payload,
                }
                response = client.push_operation(operation)
                sequence = response.get("sequence")
                if not isinstance(sequence, int) or sequence < 1:
                    raise EnterpriseLicenseError("Lectura devolvió una secuencia inválida.")
                if response.get("conflict") is True:
                    conflicts += 1
                    remote_payload = response.get("remote_payload", {})
                    with self.database.connect() as db:
                        db.execute(
                            "UPDATE sync_outbox SET sync_state='CONFLICT',last_error=? WHERE event_id=?",
                            ("Conflicto de edición remota.", event_id),
                        )
                        db.execute(
                            "INSERT INTO sync_conflicts(id,entity,entity_id,local_payload,remote_payload,detected_at) VALUES(?,?,?,?,?,?)",
                            (
                                str(uuid.uuid4()), entity, local_id,
                                json.dumps(payload, ensure_ascii=False),
                                json.dumps(remote_payload, ensure_ascii=False), _now(),
                            ),
                        )
                else:
                    pushed += 1
                    with self.database.connect() as db:
                        db.execute(
                            "UPDATE lectura_entity_map SET last_sequence=? WHERE entity=? AND local_id=?",
                            (sequence, mapping_entity, mapping_local_id),
                        )
                        db.execute(
                            "UPDATE sync_outbox SET sync_state='SYNCED',last_error=NULL WHERE event_id=?",
                            (event_id,),
                        )
            except (EnterpriseLicenseError, ValueError, KeyError, TypeError, RuntimeError) as error:
                failed += 1
                with self.database.connect() as db:
                    db.execute(
                        "UPDATE sync_outbox SET attempts=attempts+1,last_error=? WHERE event_id=?",
                        (str(error)[:500], event_id),
                    )
                break
        return pushed, conflicts, failed

    def _apply_remote(self, change: dict[str, Any]) -> bool:
        entity_type = str(change.get("entity_type") or "")
        remote_id = str(change.get("entity_id") or "")
        action = str(change.get("action") or "upsert").lower()
        payload = change.get("payload") if isinstance(change.get("payload"), dict) else {}
        entity = next((name for name, kind in ENTITY_TYPES.items() if kind == entity_type), None)
        if entity is None:
            return False
        with self.database.connect() as db:
            if entity == "inventory_movement":
                movement_map = db.execute(
                    "SELECT local_id FROM lectura_entity_map WHERE entity='inventory_movement' AND remote_id=?",
                    (remote_id,),
                ).fetchone()
                local_id = movement_map["local_id"] if movement_map else remote_id
                if action == "delete":
                    movement = db.execute(
                        "SELECT item_id,movement_type,quantity FROM inventory_movements WHERE id=?",
                        (local_id,),
                    ).fetchone()
                    if movement is not None:
                        quantity = float(movement["quantity"])
                        movement_type = str(movement["movement_type"]).upper()
                        delta = -quantity if movement_type == "IN" else quantity
                        db.execute(
                            "UPDATE inventory_items SET stock=MAX(0,stock+?),updated_at=? WHERE id=?",
                            (delta, _now(), movement["item_id"]),
                        )
                        db.execute("DELETE FROM inventory_movements WHERE id=?", (local_id,))
                    db.execute(
                        "INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES('inventory_movement',?,?,?) "
                        "ON CONFLICT(entity,local_id) DO UPDATE SET last_sequence=excluded.last_sequence",
                        (local_id, remote_id, int(change.get("sequence", 0))),
                    )
                    return True
                product_remote_id = str(payload.get("product_remote_id") or "")
                # Older Desktop payloads used the product ID as entity_id.
                if not product_remote_id:
                    product_remote_id = remote_id
                item_map = db.execute(
                    "SELECT local_id FROM lectura_entity_map WHERE entity='inventory_item' AND remote_id=?",
                    (product_remote_id,),
                ).fetchone()
                if item_map is None:
                    return False
                quantity = float(payload.get("quantity") or 0)
                if quantity < 0:
                    return False
                movement_type = str(payload.get("movement_type") or "IN").upper()
                if movement_type not in {"IN", "OUT"}:
                    return False
                db.execute(
                    "INSERT OR IGNORE INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) VALUES(?,?,?,?,?,?)",
                    (local_id, item_map["local_id"], movement_type, quantity,
                     payload.get("reason") or "Lectura", payload.get("created_at") or _now()),
                )
                if db.execute("SELECT changes()").fetchone()[0]:
                    delta = quantity if movement_type == "IN" else -quantity
                    db.execute(
                        "UPDATE inventory_items SET stock=MAX(0,stock+?),updated_at=? WHERE id=?",
                        (delta, _now(), item_map["local_id"]),
                    )
                db.execute(
                    "INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES('inventory_movement',?,?,?) "
                    "ON CONFLICT(entity,local_id) DO UPDATE SET remote_id=excluded.remote_id,last_sequence=excluded.last_sequence",
                    (local_id, remote_id, int(change.get("sequence", 0))),
                )
                return True
            mapping = db.execute("SELECT local_id FROM lectura_entity_map WHERE entity=? AND remote_id=?", (entity, remote_id)).fetchone()
            # Lectura entity IDs are stable UUIDs and can be used as local IDs
            # when no mapping exists. This keeps remote references deterministic.
            local_id = mapping["local_id"] if mapping else remote_id
            if action == "delete":
                table = {
                    "client": "clients",
                    "supplier": "suppliers",
                    "inventory_item": "inventory_items",
                    "service_order": "service_orders",
                    "sale": "sales",
                    "purchase": "purchases",
                    "cash_movement": "cash_movements",
                    "cash_cut": "cash_cuts",
                    "inventory_movement": "inventory_movements",
                }[entity]
                columns = {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}
                if "deleted_at" in columns:
                    db.execute(f"UPDATE {table} SET deleted_at=? WHERE id=?", (_now(), local_id))
                elif entity == "purchase":
                    db.execute("DELETE FROM purchase_payments WHERE purchase_id=?", (local_id,))
                    db.execute("DELETE FROM purchase_items WHERE purchase_id=?", (local_id,))
                    db.execute("DELETE FROM purchases WHERE id=?", (local_id,))
                elif entity == "sale":
                    db.execute("DELETE FROM sale_items WHERE sale_id=?", (local_id,))
                    db.execute("DELETE FROM sales WHERE id=?", (local_id,))
                db.execute("INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES(?,?,?,?) ON CONFLICT(entity,local_id) DO UPDATE SET last_sequence=excluded.last_sequence", (entity,local_id,remote_id,int(change.get("sequence",0))))
                return True
            if entity == "supplier":
                name = str(payload.get("name") or "").strip()
                if not name:
                    return False
                values = {"id":local_id,"name":name,"phone":payload.get("phone"),"whatsapp":payload.get("whatsapp"),"email":payload.get("email"),"address":payload.get("address"),"notes":payload.get("notes"),"created_at":payload.get("created_at") or _now(),"updated_at":payload.get("updated_at") or _now()}
                db.execute("""INSERT INTO suppliers(id,name,phone,whatsapp,email,address,notes,created_at,updated_at) VALUES(:id,:name,:phone,:whatsapp,:email,:address,:notes,:created_at,:updated_at)
                    ON CONFLICT(id) DO UPDATE SET name=excluded.name,phone=excluded.phone,whatsapp=excluded.whatsapp,email=excluded.email,address=excluded.address,notes=excluded.notes,updated_at=excluded.updated_at""", values)
            elif entity == "client":
                required = str(payload.get("name") or "").strip()
                if not required:
                    return False
                values = {"id":local_id,"name":required,"phone":payload.get("phone"),"whatsapp":payload.get("whatsapp"),"email":payload.get("email"),"address":payload.get("address"),"notes":payload.get("notes"),"created_at":payload.get("created_at") or _now(),"updated_at":payload.get("updated_at") or _now()}
                db.execute("""INSERT INTO clients(id,name,phone,whatsapp,email,address,notes,created_at,updated_at) VALUES(:id,:name,:phone,:whatsapp,:email,:address,:notes,:created_at,:updated_at)
                    ON CONFLICT(id) DO UPDATE SET name=excluded.name,phone=excluded.phone,whatsapp=excluded.whatsapp,email=excluded.email,address=excluded.address,notes=excluded.notes,updated_at=excluded.updated_at""", values)
            elif entity == "inventory_item":
                name = str(payload.get("name") or "").strip()
                if not name:
                    return False
                values = {"id":local_id,"sku":payload.get("sku"),"name":name,"category":payload.get("category") or "General","stock":float(payload.get("stock") or 0),"min_stock":float(payload.get("min_stock") or 0),"cost":float(payload.get("cost") or 0),"price":float(payload.get("price") or 0),"wholesale_price":payload.get("wholesale_price"),"location":payload.get("location") or "","created_at":payload.get("created_at") or _now(),"updated_at":payload.get("updated_at") or _now()}
                db.execute("""INSERT INTO inventory_items(id,sku,name,category,stock,min_stock,cost,price,wholesale_price,location,created_at,updated_at) VALUES(:id,:sku,:name,:category,:stock,:min_stock,:cost,:price,:wholesale_price,:location,:created_at,:updated_at)
                    ON CONFLICT(id) DO UPDATE SET sku=excluded.sku,name=excluded.name,category=excluded.category,stock=excluded.stock,min_stock=excluded.min_stock,cost=excluded.cost,price=excluded.price,wholesale_price=excluded.wholesale_price,location=excluded.location,updated_at=excluded.updated_at""", values)
            elif entity == "purchase":
                supplier_remote = str(payload.get("supplier_id") or "")
                supplier_map = db.execute("SELECT local_id FROM lectura_entity_map WHERE entity='supplier' AND remote_id=?", (supplier_remote,)).fetchone() if supplier_remote else None
                if supplier_remote and supplier_map is None:
                    return False
                values = {"id":local_id,"folio":payload.get("folio") or "SYNC-OC-"+local_id[:8],"supplier_id":supplier_map["local_id"] if supplier_map else None,"subtotal":float(payload.get("subtotal") or 0),"discount":float(payload.get("discount") or 0),"total":float(payload.get("total") or 0),"status":payload.get("status") or "RECIBIDA","payment_method":payload.get("payment_method") or "PENDIENTE","amount_paid":float(payload.get("amount_paid") or 0),"notes":payload.get("notes") or "","created_at":payload.get("created_at") or _now(),"updated_at":payload.get("updated_at") or _now()}
                db.execute("""INSERT INTO purchases(id,folio,supplier_id,subtotal,discount,total,status,payment_method,amount_paid,notes,created_at,updated_at) VALUES(:id,:folio,:supplier_id,:subtotal,:discount,:total,:status,:payment_method,:amount_paid,:notes,:created_at,:updated_at)
                    ON CONFLICT(id) DO UPDATE SET subtotal=excluded.subtotal,discount=excluded.discount,total=excluded.total,status=excluded.status,payment_method=excluded.payment_method,amount_paid=excluded.amount_paid,notes=excluded.notes,updated_at=excluded.updated_at""", values)
                # Purchase upserts are snapshots, not deltas.
                # Replace lines to prevent duplicates on retries and edits.
                db.execute("DELETE FROM purchase_items WHERE purchase_id=?", (local_id,))
                for line in payload.get("items", []) if isinstance(payload.get("items"), list) else []:
                    if isinstance(line, dict):
                        item_remote = str(line.get("item_id") or "")
                        item_map = db.execute("SELECT local_id FROM lectura_entity_map WHERE entity='inventory_item' AND remote_id=?", (item_remote,)).fetchone() if item_remote else None
                        if item_remote and item_map is None:
                            return False
                        db.execute("INSERT INTO purchase_items(id,purchase_id,item_id,description,quantity,unit_cost,line_total) VALUES(?,?,?,?,?,?,?)",
                                   (str(uuid.uuid4()),local_id,item_map["local_id"] if item_map else None,line.get("description") or "Artículo",float(line.get("quantity") or 1),float(line.get("unit_cost") or 0),float(line.get("line_total") or 0)))
            elif entity == "service_order":
                client_remote = str(payload.get("client_remote_id") or payload.get("client_id") or "")
                client_map = db.execute("SELECT local_id FROM lectura_entity_map WHERE entity='client' AND remote_id=?", (client_remote,)).fetchone() if client_remote else None
                client_data = payload.get("client")
                if client_map is None and isinstance(client_data, dict):
                    client_name = str(client_data.get("name") or "").strip()
                    if not client_name:
                        return False
                    client_local = str(uuid.uuid4())
                    db.execute("INSERT INTO clients(id,name,phone,whatsapp,email,address,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",
                               (client_local,client_name,client_data.get("phone"),client_data.get("whatsapp"),client_data.get("email"),client_data.get("address"),client_data.get("notes"),client_data.get("created_at") or _now(),client_data.get("updated_at") or _now()))
                    if client_remote:
                        db.execute("INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES('client',?,?,0)", (client_local,client_remote))
                    client_map = {"local_id": client_local}
                if client_map is None:
                    return False
                device_id = None
                device = payload.get("device")
                if isinstance(device, dict) and any(device.values()):
                    existing_device = db.execute("SELECT id FROM devices WHERE client_id=? AND COALESCE(imei,'')=? AND COALESCE(serial,'')=? AND COALESCE(model,'')=? ORDER BY created_at LIMIT 1",
                                                 (client_map["local_id"],device.get("imei") or "",device.get("serial") or "",device.get("model") or "")).fetchone()
                    device_id = existing_device["id"] if existing_device else str(uuid.uuid4())
                    db.execute("INSERT INTO devices(id,client_id,brand,model,color,imei,serial,accessories,condition_note,notes,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET brand=excluded.brand,model=excluded.model,color=excluded.color,imei=excluded.imei,serial=excluded.serial,accessories=excluded.accessories,condition_note=excluded.condition_note,notes=excluded.notes,updated_at=excluded.updated_at",
                               (device_id,client_map["local_id"],device.get("brand"),device.get("model"),device.get("color"),device.get("imei"),device.get("serial"),device.get("accessories"),device.get("condition_note"),device.get("notes"),device.get("created_at") or payload.get("received_at") or _now(),_now()))
                values = {"id":local_id,"folio":payload.get("folio") or "SYNC-"+local_id[:8],"client_id":client_map["local_id"],"device_id":device_id,"status":payload.get("workflow_status") or payload.get("status") or "RECIBIDO","failure_description":payload.get("failure_description") or payload.get("reported_issue") or "Sin descripción","diagnosis":payload.get("diagnosis") or "","technician":payload.get("technician") or "","received_at":payload.get("received_at") or _now(),"estimated_delivery_at":payload.get("estimated_delivery_at"),"delivered_at":payload.get("delivered_at"),"labor":float(payload.get("labor") or 0),"parts_total":float(payload.get("parts_total") or 0),"discount":float(payload.get("discount") or 0),"total":float(payload.get("total") or 0),"paid":float(payload.get("paid") or 0),"deposit":float(payload.get("deposit") or 0),"warranty_days":int(payload.get("warranty_days") or 30),"notes":payload.get("notes") or "","created_at":payload.get("created_at") or _now(),"updated_at":payload.get("updated_at") or _now()}
                db.execute("""INSERT INTO service_orders(id,folio,client_id,device_id,status,failure_description,diagnosis,technician,received_at,estimated_delivery_at,delivered_at,labor,parts_total,discount,total,paid,deposit,warranty_days,notes,created_at,updated_at) VALUES(:id,:folio,:client_id,:device_id,:status,:failure_description,:diagnosis,:technician,:received_at,:estimated_delivery_at,:delivered_at,:labor,:parts_total,:discount,:total,:paid,:deposit,:warranty_days,:notes,:created_at,:updated_at)
                    ON CONFLICT(id) DO UPDATE SET status=excluded.status,diagnosis=excluded.diagnosis,technician=excluded.technician,estimated_delivery_at=excluded.estimated_delivery_at,delivered_at=excluded.delivered_at,labor=excluded.labor,parts_total=excluded.parts_total,discount=excluded.discount,total=excluded.total,paid=excluded.paid,deposit=excluded.deposit,notes=excluded.notes,updated_at=excluded.updated_at""", values)
                # Events, payments and evidence are full snapshots. Replace child
                # rows so repeated remote upserts cannot duplicate them.
                db.execute("DELETE FROM order_events WHERE order_id=?", (local_id,))
                db.execute("DELETE FROM payments WHERE order_id=?", (local_id,))
                db.execute("DELETE FROM evidences WHERE order_id=?", (local_id,))
                db.execute("DELETE FROM warranties WHERE order_id=?", (local_id,))
                for event in payload.get("events", []) if isinstance(payload.get("events"), list) else []:
                    if isinstance(event, dict):
                        db.execute("INSERT INTO order_events(id,order_id,from_status,to_status,description,created_at,actor) VALUES(?,?,?,?,?,?,?)",
                                   (str(uuid.uuid4()),local_id,event.get("from_status"),event.get("to_status") or values["status"],event.get("description") or "",event.get("created_at") or _now(),event.get("actor") or "Lectura"))
                for payment in payload.get("payments", []) if isinstance(payload.get("payments"), list) else []:
                    if isinstance(payment, dict):
                        db.execute("INSERT INTO payments(id,order_id,amount,method,reference,notes,created_at) VALUES(?,?,?,?,?,?,?)",
                                   (str(uuid.uuid4()),local_id,float(payment.get("amount") or 0),payment.get("method") or "OTRO",payment.get("reference") or "",payment.get("notes") or "",payment.get("created_at") or _now()))
                for evidence in payload.get("evidences", []) if isinstance(payload.get("evidences"), list) else []:
                    if isinstance(evidence, dict):
                        file_hash = str(evidence.get("file_hash") or "")
                        # Only metadata and digest are transferred, not the binary.
                        file_path = str(evidence.get("file_path") or ("remote://" + file_hash if file_hash else "remote://unavailable"))
                        db.execute(
                            "INSERT INTO evidences(id,order_id,file_path,file_hash,caption,kind,created_at) VALUES(?,?,?,?,?,?,?)",
                            (str(uuid.uuid4()), local_id, file_path, file_hash or None,
                             evidence.get("caption") or "", evidence.get("kind") or "photo",
                             evidence.get("created_at") or _now()),
                        )
                warranty = payload.get("warranty")
                if isinstance(warranty, dict):
                    starts_at = warranty.get("starts_at") or values["received_at"]
                    ends_at = warranty.get("ends_at") or starts_at
                    days = int(warranty.get("days") or values["warranty_days"])
                    db.execute(
                        "INSERT INTO warranties(id,order_id,starts_at,ends_at,days,terms,status) VALUES(?,?,?,?,?,?,?)",
                        (str(uuid.uuid4()), local_id, starts_at, ends_at, days,
                         warranty.get("terms") or "", warranty.get("status") or "VIGENTE"),
                    )
            elif entity == "sale":
                values = {"id":local_id,"folio":payload.get("folio") or "SYNC-PV-"+local_id[:8],"client_id":None,"subtotal":float(payload.get("subtotal") or 0),"discount":float(payload.get("discount") or 0),"total":float(payload.get("total") or 0),"payment_method":payload.get("payment_method") or "OTRO","amount_paid":float(payload.get("amount_paid") or payload.get("total") or 0),"notes":payload.get("notes") or "","created_at":payload.get("created_at") or _now()}
                db.execute("""INSERT INTO sales(id,folio,client_id,subtotal,discount,total,payment_method,amount_paid,notes,created_at) VALUES(:id,:folio,:client_id,:subtotal,:discount,:total,:payment_method,:amount_paid,:notes,:created_at)
                    ON CONFLICT(id) DO UPDATE SET subtotal=excluded.subtotal,discount=excluded.discount,total=excluded.total,payment_method=excluded.payment_method,amount_paid=excluded.amount_paid,notes=excluded.notes""",values)
                # Sale upserts are snapshots, not deltas.
                # Replace lines to prevent duplicates on retries and edits.
                db.execute("DELETE FROM sale_items WHERE sale_id=?", (local_id,))
                for line in payload.get("items", []) if isinstance(payload.get("items"), list) else []:
                    if isinstance(line, dict):
                        item_remote = str(line.get("item_id") or "")
                        item_map = db.execute("SELECT local_id FROM lectura_entity_map WHERE entity='inventory_item' AND remote_id=?", (item_remote,)).fetchone() if item_remote else None
                        db.execute("INSERT INTO sale_items(id,sale_id,item_id,description,quantity,unit_price,line_total) VALUES(?,?,?,?,?,?,?)",
                                   (str(uuid.uuid4()),local_id,item_map["local_id"] if item_map else None,line.get("description") or "Artículo",float(line.get("quantity") or 1),float(line.get("unit_price") or 0),float(line.get("line_total") or 0)))
            elif entity == "cash_movement":
                order_remote = str(payload.get("order_remote_id") or payload.get("related_order_id") or "")
                sale_remote = str(payload.get("sale_remote_id") or payload.get("related_sale_id") or "")
                order_map = db.execute("SELECT local_id FROM lectura_entity_map WHERE entity='service_order' AND remote_id=?", (order_remote,)).fetchone() if order_remote else None
                sale_map = db.execute("SELECT local_id FROM lectura_entity_map WHERE entity='sale' AND remote_id=?", (sale_remote,)).fetchone() if sale_remote else None
                values = {"id":local_id,"movement_type":payload.get("movement_type") or payload.get("type") or "IN","amount":float(payload.get("amount") or 0),"concept":payload.get("concept") or "Movimiento sincronizado","reference":payload.get("reference") or "","created_at":payload.get("created_at") or _now(),"related_order_id":order_map["local_id"] if order_map else None,"related_sale_id":sale_map["local_id"] if sale_map else None}
                db.execute("""INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at,related_order_id,related_sale_id) VALUES(:id,:movement_type,:amount,:concept,:reference,:created_at,:related_order_id,:related_sale_id)
                    ON CONFLICT(id) DO UPDATE SET movement_type=excluded.movement_type,amount=excluded.amount,concept=excluded.concept,reference=excluded.reference,related_order_id=excluded.related_order_id,related_sale_id=excluded.related_sale_id""", values)
            elif entity == "cash_cut":
                values = {"id":local_id,"opened_at":payload.get("opened_at") or "Inicio de operaciones","closed_at":payload.get("closed_at") or _now(),"expected":float(payload.get("expected") or 0),"counted":float(payload.get("counted") or 0),"difference":float(payload.get("difference") or 0),"notes":payload.get("notes") or ""}
                db.execute("""INSERT INTO cash_cuts(id,opened_at,closed_at,expected,counted,difference,notes) VALUES(:id,:opened_at,:closed_at,:expected,:counted,:difference,:notes)
                    ON CONFLICT(id) DO UPDATE SET expected=excluded.expected,counted=excluded.counted,difference=excluded.difference,notes=excluded.notes""", values)
            else:
                # Complex order, ticket and stock-event payloads are retained in
                # the inbox until their full relationship adapters are applied.
                return False
            db.execute("INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES(?,?,?,?) ON CONFLICT(entity,local_id) DO UPDATE SET remote_id=excluded.remote_id,last_sequence=excluded.last_sequence", (entity,local_id,remote_id,int(change.get("sequence",0))))
            return True

    def _pull(self, client: LecturaClient) -> tuple[int, int]:
        with self.database.connect() as db:
            row = db.execute("SELECT value FROM lectura_sync_state WHERE key='server_cursor'").fetchone()
        cursor = int(row["value"]) if row else 0
        pulled = conflicts = 0
        for _ in range(5):
            response = client.pull_changes(after=cursor, limit=200)
            changes = response.get("changes")
            if not isinstance(changes, list):
                raise EnterpriseLicenseError("Lectura devolvió un lote de cambios inválido.")
            for change in changes:
                if not isinstance(change, dict):
                    raise EnterpriseLicenseError("Lectura devolvió una operación inválida.")
                event_id = str(change.get("operation_id") or change.get("id") or "")
                entity_type = str(change.get("entity_type") or "")
                remote_id = str(change.get("entity_id") or "")
                payload = change.get("payload") if isinstance(change.get("payload"), dict) else {}
                if not event_id or not remote_id:
                    raise EnterpriseLicenseError("Una operación remota no contiene identidad.")
                with self.database.connect() as db:
                    exists = db.execute("SELECT 1 FROM lectura_inbox WHERE event_id=?", (event_id,)).fetchone()
                    if exists:
                        continue
                    local_map = db.execute("SELECT entity,local_id FROM lectura_entity_map WHERE remote_id=?", (remote_id,)).fetchone()
                    entity = next((name for name, kind in ENTITY_TYPES.items() if kind == entity_type), None)
                    if entity is None:
                        db.execute("INSERT INTO sync_inbox(event_id,received_at,applied_at) VALUES(?,?,?)", (event_id,_now(),_now()))
                        continue
                    if local_map:
                        local_id = local_map["local_id"]
                        pending = db.execute("SELECT 1 FROM sync_outbox WHERE entity=? AND entity_id=? AND sync_state IN ('PENDING','CONFLICT') LIMIT 1", (entity,local_id)).fetchone()
                        if pending:
                            conflicts += 1
                            db.execute("INSERT INTO sync_conflicts(id,entity,entity_id,local_payload,remote_payload,detected_at) VALUES(?,?,?,?,?,?)",
                                       (str(uuid.uuid4()),entity,local_id,"{}",json.dumps(payload,ensure_ascii=False),_now()))
                            db.execute("INSERT INTO sync_inbox(event_id,received_at,applied_at) VALUES(?,?,?)",(event_id,_now(),None))
                            continue
                    # Persist the full remote event before applying it locally.
                    db.execute("INSERT INTO lectura_inbox(event_id,sequence,entity_type,remote_entity_id,action,payload,received_at,applied_at) VALUES(?,?,?,?,?,?,?,NULL)",
                               (event_id,int(change.get("sequence",0)),entity_type,remote_id,str(change.get("action") or "upsert"),json.dumps(payload,ensure_ascii=False),_now()))
                if self._apply_remote(change):
                    with self.database.connect() as db:
                        db.execute("UPDATE lectura_inbox SET applied_at=? WHERE event_id=?",(_now(),event_id))
                    pulled += 1
                else:
                    conflicts += 1
                    with self.database.connect() as db:
                        db.execute("INSERT INTO sync_conflicts(id,entity,entity_id,local_payload,remote_payload,detected_at) VALUES(?,?,?,?,?,?)",
                                   (str(uuid.uuid4()),entity_type,remote_id,"{}",json.dumps(payload,ensure_ascii=False),_now()))
            next_cursor = response.get("next_cursor", cursor)
            if not isinstance(next_cursor, int) or next_cursor < cursor:
                raise EnterpriseLicenseError("Lectura devolvió un cursor inválido.")
            with self.database.connect() as db:
                db.execute("INSERT INTO lectura_sync_state(key,value) VALUES('server_cursor',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(str(next_cursor),))
            cursor = next_cursor
            if response.get("has_more") is not True:
                break
        return pulled, conflicts

    def sync_now(self) -> dict[str, int]:
        client, _ = self._authorized_client()
        try:
            pushed, push_conflicts, failed = self._push(client)
            pulled, pull_conflicts = self._pull(client)
            return {"pushed": pushed, "pulled": pulled, "conflicts": push_conflicts + pull_conflicts, "failed": failed}
        finally:
            client.close()
