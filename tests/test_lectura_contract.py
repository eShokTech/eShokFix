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
