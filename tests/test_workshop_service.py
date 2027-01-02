from eshokfix_pc.services.workshop import WorkshopService
from eshokfix_pc.storage.database import Database


def test_create_client_and_order_enqueues_sync_events(tmp_path) -> None:
    service = WorkshopService(Database(tmp_path / "workshop.sqlite3"))
    client_id = service.create_client({"name": "Cliente de prueba", "phone": "8991234567"})
    order_id = service.create_order({
        "client_id": client_id,
        "failure_description": "No enciende",
        "technician": "Técnico",
        "labor": 450,
        "total": 450,
    })
    with service.database.connect() as db:
        order = db.execute("SELECT * FROM service_orders WHERE id=?", (order_id,)).fetchone()
        events = db.execute("SELECT COUNT(*) FROM sync_outbox").fetchone()[0]
    assert order["status"] == "RECIBIDO"
    assert order["total"] == 450
    assert events == 2


def test_inventory_item_is_created_and_rejects_negative_stock(tmp_path) -> None:
    service = WorkshopService(Database(tmp_path / "workshop.sqlite3"))
    item_id = service.create_inventory_item({"name": "Pantalla", "stock": 4, "price": 850})
    with service.database.connect() as db:
        item = db.execute("SELECT * FROM inventory_items WHERE id=?", (item_id,)).fetchone()
    assert item["stock"] == 4
    assert item["price"] == 850
    try:
        service.create_inventory_item({"name": "Invalid", "stock": -1})
    except ValueError:
        pass
    else:
        raise AssertionError("negative stock must be rejected")
