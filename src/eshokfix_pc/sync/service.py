from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from eshokfix_pc.enterprise_licensing import EnterpriseLicenseError, EnterpriseLicenseManager
from eshokfix_pc.storage.database import Database
from eshokfix_pc.sync.client import LecturaClient

ENTITY_TYPES = {
    "client": "crm.client",
    "inventory_item": "catalog.product",
    "service_order": "service.order",
    "sale": "sales.ticket",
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
            "client": "clients", "inventory_item": "inventory_items",
            "service_order": "service_orders", "sale": "sales",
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
                if client_local_id:
                    payload["client_id"] = self._mapping("client", client_local_id)[0]
                device = db.execute("SELECT brand,model,color,imei,serial,accessories,condition_note,notes FROM devices WHERE id=?", (payload.get("device_id"),)).fetchone() if payload.get("device_id") else None
                payload["device"] = dict(device) if device else {}
                payload["device_id"] = None
                payload["events"] = [dict(x) for x in db.execute("SELECT from_status,to_status,description,created_at,actor FROM order_events WHERE order_id=? ORDER BY created_at,id", (local_id,)).fetchall()]
                payload["payments"] = [dict(x) for x in db.execute("SELECT amount,method,reference,notes,created_at FROM payments WHERE order_id=? ORDER BY created_at,id", (local_id,)).fetchall()]
                payload["evidences"] = [dict(x) for x in db.execute("SELECT file_hash,caption,kind,created_at FROM evidences WHERE order_id=? ORDER BY created_at,id", (local_id,)).fetchall()]
            elif entity == "sale":
                items = [dict(x) for x in db.execute("SELECT item_id,description,quantity,unit_price,line_total FROM sale_items WHERE sale_id=? ORDER BY id", (local_id,)).fetchall()]
                for item in items:
                    if item.get("item_id"):
                        item["item_id"] = self._mapping("inventory_item", str(item["item_id"]))[0]
                payload["items"] = items
            elif entity == "cash_movement":
                for field, mapped_entity in (("related_order_id", "service_order"), ("related_sale_id", "sale")):
                    if payload.get(field):
                        payload[field] = self._mapping(mapped_entity, str(payload[field]))[0]
            elif entity == "inventory_movement" and payload.get("item_id"):
                payload["item_id"] = self._mapping("inventory_item", str(payload["item_id"]))[0]
            return payload

    def _push(self, client: LecturaClient) -> tuple[int, int, int]:
        pushed = conflicts = failed = 0
        with self.database.connect() as db:
            rows = db.execute(
                "SELECT event_id,entity,entity_id,operation,payload FROM sync_outbox WHERE sync_state='PENDING' ORDER BY created_at,event_id LIMIT 100"
            ).fetchall()
        for row in rows:
            event_id, entity, local_id = row["event_id"], row["entity"], row["entity_id"]
            entity_type = ENTITY_TYPES.get(entity)
            if entity_type is None:
                with self.database.connect() as db:
                    db.execute("UPDATE sync_outbox SET sync_state='UNSUPPORTED',last_error=? WHERE event_id=?", ("Entidad pendiente de integrar en Lectura.", event_id))
                continue
            try:
                remote_id, base_sequence = self._mapping(entity, local_id)
                operation = {
                    "operation_id": event_id,
                    "entity_type": entity_type,
                    "entity_id": remote_id,
                    "action": "delete" if row["operation"] == "DELETE" else "upsert",
                    "base_sequence": base_sequence,
                    "payload": self._snapshot(entity, local_id, json.loads(row["payload"])),
                }
                response = client.push_operation(operation)
                sequence = response.get("sequence")
                if not isinstance(sequence, int) or sequence < 1:
                    raise EnterpriseLicenseError("Lectura devolvió una secuencia inválida.")
                if response.get("conflict") is True:
                    conflicts += 1
                    remote_payload = response.get("remote_payload", {})
                    with self.database.connect() as db:
                        db.execute("UPDATE sync_outbox SET sync_state='CONFLICT',last_error=? WHERE event_id=?", ("Conflicto de edición remota.", event_id))
                        db.execute("INSERT INTO sync_conflicts(id,entity,entity_id,local_payload,remote_payload,detected_at) VALUES(?,?,?,?,?,?)",
                                   (str(uuid.uuid4()), entity, local_id, json.dumps(operation["payload"], ensure_ascii=False), json.dumps(remote_payload, ensure_ascii=False), _now()))
                else:
                    pushed += 1
                    with self.database.connect() as db:
                        db.execute("UPDATE lectura_entity_map SET last_sequence=? WHERE entity=? AND local_id=?", (sequence, entity, local_id))
                        db.execute("UPDATE sync_outbox SET sync_state='SYNCED',last_error=NULL WHERE event_id=?", (event_id,))
            except Exception as error:
                failed += 1
                with self.database.connect() as db:
                    db.execute("UPDATE sync_outbox SET attempts=attempts+1,last_error=? WHERE event_id=?", (str(error)[:500], event_id))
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
            mapping = db.execute("SELECT local_id FROM lectura_entity_map WHERE entity=? AND remote_id=?", (entity, remote_id)).fetchone()
            local_id = mapping["local_id"] if mapping else str(uuid.uuid4())
            if action == "delete":
                table = {"client":"clients","inventory_item":"inventory_items","service_order":"service_orders","sale":"sales","cash_movement":"cash_movements","cash_cut":"cash_cuts","inventory_movement":"inventory_movements"}[entity]
                if "deleted_at" in {row["name"] for row in db.execute(f"PRAGMA table_info({table})")}:
                    db.execute(f"UPDATE {table} SET deleted_at=? WHERE id=?", (_now(), local_id))
                db.execute("INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES(?,?,?,?) ON CONFLICT(entity,local_id) DO UPDATE SET last_sequence=excluded.last_sequence", (entity,local_id,remote_id,int(change.get("sequence",0))))
                return True
            if entity == "client":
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
            elif entity == "cash_movement":
                values = {"id":local_id,"movement_type":payload.get("movement_type") or payload.get("type") or "IN","amount":float(payload.get("amount") or 0),"concept":payload.get("concept") or "Movimiento sincronizado","reference":payload.get("reference") or "","created_at":payload.get("created_at") or _now()}
                db.execute("""INSERT INTO cash_movements(id,movement_type,amount,concept,reference,created_at) VALUES(:id,:movement_type,:amount,:concept,:reference,:created_at)
                    ON CONFLICT(id) DO UPDATE SET movement_type=excluded.movement_type,amount=excluded.amount,concept=excluded.concept,reference=excluded.reference""", values)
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
