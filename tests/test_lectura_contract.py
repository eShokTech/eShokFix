from __future__ import annotations

from eshokfix_pc.storage.database import Database
from eshokfix_pc.sync.service import LecturaSyncService


class _UnusedLicenseManager:
    pass


def _service(tmp_path) -> LecturaSyncService:
    return LecturaSyncService(Database(tmp_path / "lectura.sqlite3"), _UnusedLicenseManager())


def test_service_order_snapshot_uses_mobile_client_contract(tmp_path) -> None:
    service = _service(tmp_path)
    with service.database.connect() as db:
        db.execute(
            "INSERT INTO clients(id,name,phone,created_at,updated_at) VALUES(?,?,?,?,?)",
            ("client-local", "Cliente", "8991234567", "2027-01-01T00:00:00+00:00", "2027-01-01T00:00:00+00:00"),
        )
        db.execute(
            """INSERT INTO service_orders
               (id,folio,client_id,status,failure_description,received_at,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?,?)""",
            ("order-local", "OS-001", "client-local", "RECIBIDO", "No enciende",
             "2027-01-01T00:00:00+00:00", "2027-01-01T00:00:00+00:00", "2027-01-01T00:00:00+00:00"),
        )

    payload = service._snapshot("service_order", "order-local", {})

    assert payload["client_remote_id"]
    assert payload["client"]["name"] == "Cliente"
    assert "client_id" not in payload
    assert payload["workflow_status"] == "RECIBIDO"


def test_remote_service_order_can_create_and_map_its_client(tmp_path) -> None:
    service = _service(tmp_path)
    applied = service._apply_remote({
        "sequence": 1,
        "operation_id": "remote-operation-1",
        "entity_type": "service.order",
        "entity_id": "remote-order-1",
        "action": "upsert",
        "payload": {
            "folio": "OS-MOBILE-1",
            "client_remote_id": "remote-client-1",
            "client": {"name": "Cliente Mobile", "phone": "8990000000"},
            "device": {"brand": "Samsung", "model": "A26"},
            "workflow_status": "RECIBIDO",
            "failure_description": "Pantalla dañada",
        },
    })

    assert applied is True
    with service.database.connect() as db:
        client = db.execute("SELECT * FROM clients WHERE name=?", ("Cliente Mobile",)).fetchone()
        order = db.execute("SELECT * FROM service_orders WHERE folio=?", ("OS-MOBILE-1",)).fetchone()
        mapping = db.execute(
            "SELECT remote_id FROM lectura_entity_map WHERE entity='client' AND local_id=?",
            (client["id"],),
        ).fetchone()
    assert client is not None
    assert order is not None
    assert order["client_id"] == client["id"]
    assert mapping["remote_id"] == "remote-client-1"


def test_remote_cash_movement_restores_mobile_relationship_fields(tmp_path) -> None:
    service = _service(tmp_path)
    with service.database.connect() as db:
        db.execute(
            "INSERT INTO clients(id,name,created_at,updated_at) VALUES(?,?,?,?)",
            ("client-1", "Cliente", "2027-01-01", "2027-01-01"),
        )
        db.execute(
            """INSERT INTO service_orders
               (id,folio,client_id,status,failure_description,received_at,created_at,updated_at)
               VALUES(?,?,?,?,?,?,?,?)""",
            ("order-1", "OS-1", "client-1", "RECIBIDO", "Falla", "2027-01-01", "2027-01-01", "2027-01-01"),
        )
        db.execute(
            "INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES(?,?,?,?)",
            ("service_order", "order-1", "remote-order-1", 1),
        )

    applied = service._apply_remote({
        "sequence": 2,
        "operation_id": "remote-cash-1",
        "entity_type": "cash.movement",
        "entity_id": "remote-cash-1",
        "action": "upsert",
        "payload": {
            "movement_type": "IN",
            "amount": 250,
            "concept": "Anticipo",
            "order_remote_id": "remote-order-1",
        },
    })

    assert applied is True
    with service.database.connect() as db:
        movement = db.execute("SELECT * FROM cash_movements WHERE id='remote-cash-1'").fetchone()
    assert movement is not None
    assert movement["related_order_id"] == "order-1"



def test_remote_sale_and_purchase_snapshots_replace_existing_lines(tmp_path) -> None:
    service = _service(tmp_path)

    sale_base = {
        "sequence": 1,
        "operation_id": "sale-operation-1",
        "entity_type": "sales.ticket",
        "entity_id": "remote-sale-1",
        "action": "upsert",
    }
    purchase_base = {
        "sequence": 1,
        "operation_id": "purchase-operation-1",
        "entity_type": "purchases.order",
        "entity_id": "remote-purchase-1",
        "action": "upsert",
    }

    for description in ("Primera línea", "Línea actualizada"):
        service._apply_remote({
            **sale_base,
            "payload": {
                "folio": "PV-REMOTE-1",
                "subtotal": 100,
                "total": 100,
                "payment_method": "EFECTIVO",
                "amount_paid": 100,
                "items": [{
                    "description": description,
                    "quantity": 1,
                    "unit_price": 100,
                    "line_total": 100,
                }],
            },
        })
        service._apply_remote({
            **purchase_base,
            "payload": {
                "folio": "OC-REMOTE-1",
                "subtotal": 80,
                "total": 80,
                "items": [{
                    "description": description,
                    "quantity": 1,
                    "unit_cost": 80,
                    "line_total": 80,
                }],
            },
        })

    with service.database.connect() as db:
        sale_lines = db.execute(
            "SELECT description FROM sale_items WHERE sale_id='remote-sale-1'"
        ).fetchall()
        purchase_lines = db.execute(
            "SELECT description FROM purchase_items WHERE purchase_id='remote-purchase-1'"
        ).fetchall()

    assert [row["description"] for row in sale_lines] == ["Línea actualizada"]
    assert [row["description"] for row in purchase_lines] == ["Línea actualizada"]


def test_remote_supplier_delete_uses_soft_delete(tmp_path) -> None:
    service = _service(tmp_path)
    with service.database.connect() as db:
        db.execute(
            "INSERT INTO suppliers(id,name,created_at,updated_at) VALUES(?,?,?,?)",
            ("supplier-local", "Proveedor", "2027-01-01", "2027-01-01"),
        )
        db.execute(
            "INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES(?,?,?,?)",
            ("supplier", "supplier-local", "remote-supplier-1", 1),
        )

    applied = service._apply_remote({
        "sequence": 2,
        "operation_id": "supplier-delete-1",
        "entity_type": "crm.supplier",
        "entity_id": "remote-supplier-1",
        "action": "delete",
        "payload": {},
    })

    assert applied is True
    with service.database.connect() as db:
        supplier = db.execute(
            "SELECT deleted_at FROM suppliers WHERE id='supplier-local'"
        ).fetchone()
        mapping = db.execute(
            "SELECT last_sequence FROM lectura_entity_map WHERE entity='supplier' AND local_id='supplier-local'"
        ).fetchone()
    assert supplier["deleted_at"] is not None
    assert mapping["last_sequence"] == 2


def test_remote_purchase_delete_removes_child_rows_and_purchase(tmp_path) -> None:
    service = _service(tmp_path)
    with service.database.connect() as db:
        db.execute(
            "INSERT INTO purchases(id,folio,subtotal,total,created_at,updated_at) VALUES(?,?,?,?,?,?)",
            ("purchase-local", "OC-LOCAL-1", 50, 50, "2027-01-01", "2027-01-01"),
        )
        db.execute(
            "INSERT INTO purchase_items(id,purchase_id,description,quantity,unit_cost,line_total) VALUES(?,?,?,?,?,?)",
            ("purchase-line-1", "purchase-local", "Pieza", 1, 50, 50),
        )
        db.execute(
            "INSERT INTO purchase_payments(id,purchase_id,amount,method,created_at) VALUES(?,?,?,?,?)",
            ("purchase-payment-1", "purchase-local", 50, "EFECTIVO", "2027-01-01"),
        )
        db.execute(
            "INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES(?,?,?,?)",
            ("purchase", "purchase-local", "remote-purchase-delete", 1),
        )

    applied = service._apply_remote({
        "sequence": 2,
        "operation_id": "purchase-delete-1",
        "entity_type": "purchases.order",
        "entity_id": "remote-purchase-delete",
        "action": "delete",
        "payload": {},
    })

    assert applied is True
    with service.database.connect() as db:
        purchase = db.execute(
            "SELECT id FROM purchases WHERE id='purchase-local'"
        ).fetchone()
        lines = db.execute(
            "SELECT id FROM purchase_items WHERE purchase_id='purchase-local'"
        ).fetchall()
        payments = db.execute(
            "SELECT id FROM purchase_payments WHERE purchase_id='purchase-local'"
        ).fetchall()
    assert purchase is None
    assert lines == []
    assert payments == []


class _CapturingLecturaClient:
    def __init__(self) -> None:
        self.operations: list[dict] = []

    def push_operation(self, operation: dict) -> dict:
        self.operations.append(operation)
        return {"sequence": 7}


def test_remote_stock_movement_uses_movement_identity_and_applies_once(tmp_path) -> None:
    service = _service(tmp_path)
    with service.database.connect() as db:
        db.execute(
            "INSERT INTO inventory_items(id,name,stock,created_at,updated_at) VALUES(?,?,?,?,?)",
            ("item-local", "Pantalla", 10, "2027-01-01", "2027-01-01"),
        )
        db.execute(
            "INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES(?,?,?,?)",
            ("inventory_item", "item-local", "remote-product-1", 3),
        )

    change = {
        "sequence": 4,
        "operation_id": "stock-operation-1",
        "entity_type": "catalog.stock",
        "entity_id": "remote-stock-movement-1",
        "action": "upsert",
        "payload": {
            "product_remote_id": "remote-product-1",
            "movement_type": "IN",
            "quantity": 5,
            "reason": "Recepción",
            "created_at": "2027-01-01",
        },
    }
    assert service._apply_remote(change) is True
    assert service._apply_remote(change) is True

    with service.database.connect() as db:
        item = db.execute(
            "SELECT stock FROM inventory_items WHERE id='item-local'"
        ).fetchone()
        movements = db.execute(
            "SELECT id FROM inventory_movements WHERE id='remote-stock-movement-1'"
        ).fetchall()
        mapping = db.execute(
            "SELECT remote_id,last_sequence FROM lectura_entity_map "
            "WHERE entity='inventory_movement' AND local_id='remote-stock-movement-1'"
        ).fetchone()

    assert item["stock"] == 15
    assert len(movements) == 1
    assert mapping["remote_id"] == "remote-stock-movement-1"
    assert mapping["last_sequence"] == 4


def test_outbound_stock_movement_has_own_remote_id_and_product_reference(tmp_path) -> None:
    service = _service(tmp_path)
    with service.database.connect() as db:
        db.execute(
            "INSERT INTO inventory_items(id,name,stock,created_at,updated_at) VALUES(?,?,?,?,?)",
            ("item-local", "Batería", 4, "2027-01-01", "2027-01-01"),
        )
        db.execute(
            "INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) "
            "VALUES(?,?,?,?,?,?)",
            ("movement-local", "item-local", "OUT", 1, "Venta", "2027-01-01"),
        )
        db.execute(
            "INSERT INTO sync_outbox(event_id,entity,entity_id,operation,payload,created_at) "
            "VALUES(?,?,?,?,?,?)",
            ("stock-event-1", "inventory_movement", "movement-local", "UPSERT", "{}", "2027-01-01"),
        )

    client = _CapturingLecturaClient()
    pushed, conflicts, failed = service._push(client)

    assert (pushed, conflicts, failed) == (1, 0, 0)
    operation = client.operations[0]
    assert operation["entity_type"] == "catalog.stock"
    assert operation["entity_id"] != "movement-local"
    assert operation["payload"]["product_remote_id"]
    assert operation["payload"]["item_local_id"] == "item-local"
    assert operation["payload"]["movement_type"] == "OUT"
    assert operation["payload"]["quantity"] == 1


def test_remote_stock_movement_delete_reverses_stock_once(tmp_path) -> None:
    service = _service(tmp_path)
    with service.database.connect() as db:
        db.execute(
            "INSERT INTO inventory_items(id,name,stock,created_at,updated_at) VALUES(?,?,?,?,?)",
            ("item-delete", "Flex", 12, "2027-01-01", "2027-01-01"),
        )
        db.execute(
            "INSERT INTO inventory_movements(id,item_id,movement_type,quantity,reason,created_at) "
            "VALUES(?,?,?,?,?,?)",
            ("movement-delete", "item-delete", "IN", 2, "Recepción", "2027-01-01"),
        )
        db.execute(
            "INSERT INTO lectura_entity_map(entity,local_id,remote_id,last_sequence) VALUES(?,?,?,?)",
            ("inventory_movement", "movement-delete", "remote-movement-delete", 1),
        )

    change = {
        "sequence": 2,
        "operation_id": "delete-stock-operation",
        "entity_type": "catalog.stock",
        "entity_id": "remote-movement-delete",
        "action": "delete",
        "payload": {},
    }
    assert service._apply_remote(change) is True
    assert service._apply_remote(change) is True

    with service.database.connect() as db:
        item = db.execute(
            "SELECT stock FROM inventory_items WHERE id='item-delete'"
        ).fetchone()
        movement = db.execute(
            "SELECT id FROM inventory_movements WHERE id='movement-delete'"
        ).fetchone()
    assert item["stock"] == 10
    assert movement is None


def test_remote_service_order_replaces_events_payments_evidence_and_warranty(tmp_path) -> None:
    service = _service(tmp_path)
    change = {
        "sequence": 3,
        "operation_id": "service-order-snapshot-3",
        "entity_type": "service.order",
        "entity_id": "remote-order-snapshot",
        "action": "upsert",
        "payload": {
            "folio": "OS-SNAPSHOT-1",
            "client_remote_id": "remote-client-snapshot",
            "client": {"name": "Cliente Snapshot"},
            "workflow_status": "EN REPARACION",
            "failure_description": "No carga",
            "events": [{"to_status": "EN REPARACION", "description": "Diagnóstico terminado"}],
            "payments": [{"amount": 300, "method": "EFECTIVO", "reference": "ANT-1"}],
            "evidences": [{"file_hash": "sha256-demo", "caption": "Equipo recibido", "kind": "photo"}],
            "warranty": {"starts_at": "2027-01-01", "ends_at": "2027-03-01", "days": 60, "terms": "Garantía de reparación", "status": "VIGENTE"},
        },
    }
    assert service._apply_remote(change) is True
    assert service._apply_remote(change) is True

    with service.database.connect() as db:
        order = db.execute("SELECT id FROM service_orders WHERE id=?", ("remote-order-snapshot",)).fetchone()
        events = db.execute("SELECT COUNT(*) AS n FROM order_events WHERE order_id=?", (order["id"],)).fetchone()["n"]
        payments = db.execute("SELECT COUNT(*) AS n FROM payments WHERE order_id=?", (order["id"],)).fetchone()["n"]
        evidence = db.execute("SELECT file_hash,file_path FROM evidences WHERE order_id=?", (order["id"],)).fetchone()
        warranty = db.execute("SELECT days,terms,status FROM warranties WHERE order_id=?", (order["id"],)).fetchone()

    assert events == 1
    assert payments == 1
    assert evidence["file_hash"] == "sha256-demo"
    assert evidence["file_path"] == "remote://sha256-demo"
    assert warranty["days"] == 60
    assert warranty["terms"] == "Garantía de reparación"
    assert warranty["status"] == "VIGENTE"
