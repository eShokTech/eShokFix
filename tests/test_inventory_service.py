import sqlite3
from pathlib import Path

import pytest

from app.services import inventory_service

ROOT = Path(__file__).resolve().parents[1]


def connection():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    # C4 inventory/technical migrations depend on the repair-order header.
    conn.executescript("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL DEFAULT '',
        password_hash TEXT NOT NULL DEFAULT '',
        role TEXT NOT NULL DEFAULT 'ADMIN',
        active INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE service_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        folio TEXT NOT NULL,
        client_id INTEGER,
        device_id INTEGER,
        failure_description TEXT NOT NULL DEFAULT '',
        diagnosis TEXT NOT NULL DEFAULT '',
        technician TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'LISTO',
        price REAL NOT NULL DEFAULT 0,
        advance REAL NOT NULL DEFAULT 0,
        balance REAL NOT NULL DEFAULT 0,
        currency_code TEXT NOT NULL DEFAULT 'MXN',
        payment_method TEXT NOT NULL DEFAULT '',
        received_at TEXT NOT NULL DEFAULT '',
        estimated_delivery_at TEXT NOT NULL DEFAULT '',
        warranty_days INTEGER NOT NULL DEFAULT 0,
        completed_at TEXT NOT NULL DEFAULT '',
        delivered_at TEXT NOT NULL DEFAULT '',
        notes TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        customer_name TEXT NOT NULL DEFAULT '',
        customer_phone TEXT NOT NULL DEFAULT '',
        public_token TEXT NOT NULL DEFAULT '',
        include_qr INTEGER NOT NULL DEFAULT 0,
        repair_type_id INTEGER,
        repair_variant_id INTEGER
    );
    """)
    for name in (
        "021_repair_catalog.sql",
        "026_inventory_repair_parts.sql",
        "027_repair_technical_operation.sql",
        "028_repair_external_piece_name.sql",
        "031_technical_correction_history.sql",
        "032_repair_part_usage_type.sql",
        "034_technical_pricing_percentage_sale.sql",
        "038_technical_operation_active.sql",
    ):
        conn.executescript((ROOT / "migrations" / name).read_text(encoding="utf-8"))
    conn.execute(
        """
        INSERT INTO service_orders
            (folio, failure_description, status, price, balance, currency_code)
        VALUES ('ORD-00001', 'Base de prueba', 'LISTO', 0, 0, 'MXN')
        """
    )
    conn.commit()
    conn.executescript((ROOT / "migrations" / "033_multiple_repair_items.sql").read_text(encoding="utf-8"))
    conn.commit()
    return conn


def test_inventory_consumption_is_deferred_until_close(monkeypatch):
    conn = connection()
    try:
        conn.execute("INSERT INTO service_orders (folio) VALUES ('ORD-00001')")
        conn.commit()
        monkeypatch.setattr(inventory_service, "get_connection", lambda: conn)
        item = inventory_service.create_inventory_item("Pantalla OLED", stock=2, connection=conn)
        before = inventory_service.get_inventory_item(item.id, conn)
        assert before.stock == pytest.approx(2)

        inventory_service.consume_part_for_repair(1, inventory_service.PART_INVENTORY, item.id, connection=conn)
        after = inventory_service.get_inventory_item(item.id, conn)
        assert after.stock == pytest.approx(1)
        usage = inventory_service.get_repair_part_usage(1, conn)
        assert usage["source_type"] == inventory_service.PART_INVENTORY
        assert usage["inventory_item_id"] == item.id
    finally:
        conn.close()


def test_external_piece_never_touches_inventory(monkeypatch):
    conn = connection()
    try:
        conn.execute("INSERT INTO service_orders (folio) VALUES ('ORD-00002')")
        conn.commit()
        monkeypatch.setattr(inventory_service, "get_connection", lambda: conn)
        item = inventory_service.create_inventory_item("Pantalla", stock=2, connection=conn)
        inventory_service.consume_parts_for_repair(
            1,
            [{
                "source_type": inventory_service.PART_EXTERNAL,
                "quantity": 1,
                "piece_name": "Pantalla externa",
                "provider_name": "Cliente",
                "unit_cost": 0,
            }],
            connection=conn,
        )
        assert inventory_service.get_inventory_item(item.id, conn).stock == pytest.approx(2)
        usage = inventory_service.get_repair_part_usage(1, conn)
        assert usage["source_type"] == inventory_service.PART_EXTERNAL
        assert usage["inventory_item_id"] is None
    finally:
        conn.close()


def test_inventory_shortage_is_rejected_without_negative_stock(monkeypatch):
    conn = connection()
    try:
        conn.execute("INSERT INTO service_orders (folio) VALUES ('ORD-00003')")
        conn.commit()
        monkeypatch.setattr(inventory_service, "get_connection", lambda: conn)
        item = inventory_service.create_inventory_item("Pin", stock=0, connection=conn)
        with pytest.raises(ValueError, match="existencia"):
            inventory_service.consume_part_for_repair(1, inventory_service.PART_INVENTORY, item.id, connection=conn)
        assert inventory_service.get_inventory_item(item.id, conn).stock == pytest.approx(0)
    finally:
        conn.close()


def test_same_repair_can_consume_multiple_pieces_and_quantities(monkeypatch):
    conn = connection()
    try:
        conn.execute("INSERT INTO service_orders (folio) VALUES ('ORD-00004')")
        conn.commit()
        monkeypatch.setattr(inventory_service, "get_connection", lambda: conn)
        first = inventory_service.create_inventory_item("Bateria", stock=5, unit_cost=200, connection=conn)
        second = inventory_service.create_inventory_item("Pantalla", stock=3, unit_cost=500, connection=conn)

        inventory_service.consume_parts_for_repair(
            1,
            [
                {"source_type": inventory_service.PART_INVENTORY, "inventory_item_id": first.id, "quantity": 2},
                {"source_type": inventory_service.PART_INVENTORY, "inventory_item_id": second.id, "quantity": 1},
            ],
            connection=conn,
        )

        assert inventory_service.get_inventory_item(first.id, conn).stock == pytest.approx(3)
        assert inventory_service.get_inventory_item(second.id, conn).stock == pytest.approx(2)

        usages = inventory_service.get_repair_part_usages(1, conn)
        assert len(usages) == 2
        assert usages[0]["quantity"] == pytest.approx(2)
        assert usages[0]["unit_cost"] == pytest.approx(200)
        assert usages[1]["quantity"] == pytest.approx(1)
    finally:
        conn.close()


def test_external_piece_requires_provider_and_name(monkeypatch):
    conn = connection()
    try:
        conn.execute("INSERT INTO service_orders (folio) VALUES ('ORD-00005')")
        conn.commit()
        monkeypatch.setattr(inventory_service, "get_connection", lambda: conn)

        with pytest.raises(ValueError, match="proveedor"):
            inventory_service.consume_parts_for_repair(
                1,
                [{"source_type": inventory_service.PART_EXTERNAL, "quantity": 1, "piece_name": "Pantalla"}],
                connection=conn,
            )

        inventory_service.consume_parts_for_repair(
            1,
            [{
                "source_type": inventory_service.PART_EXTERNAL,
                "quantity": 1,
                "piece_name": "Pantalla OLED",
                "provider_name": "Proveedor local",
                "unit_cost": 850,
            }],
            connection=conn,
        )

        usage = inventory_service.get_repair_part_usages(1, conn)[0]
        assert usage["piece_name"] == "Pantalla OLED"
        assert usage["provider_name"] == "Proveedor local"
        assert usage["unit_cost"] == pytest.approx(850)
    finally:
        conn.close()


def test_shrinkage_creates_inventory_merma_and_reduces_stock(monkeypatch):
    conn = connection()
    try:
        conn.execute("INSERT INTO service_orders (folio) VALUES ('ORD-MERMA')")
        conn.commit()
        monkeypatch.setattr(inventory_service, "get_connection", lambda: conn)

        item = inventory_service.create_inventory_item(
            "Pantalla dañada", stock=3, unit_cost=250, connection=conn
        )
        inventory_service.consume_parts_for_repair(
            1,
            [{
                "source_type": inventory_service.PART_INVENTORY,
                "inventory_item_id": item.id,
                "quantity": 1,
                "usage_type": inventory_service.USAGE_SHRINKAGE,
            }],
            connection=conn,
        )

        assert inventory_service.get_inventory_item(item.id, conn).stock == pytest.approx(2)
        movement = conn.execute(
            "SELECT movement_type, quantity FROM inventory_movements "
            "WHERE service_order_id=1 ORDER BY id DESC LIMIT 1"
        ).fetchone()
        assert movement == ("MERMA", 1)
        usage = inventory_service.get_repair_part_usages(1, conn)[0]
        assert usage["usage_type"] == "SHRINKAGE"
    finally:
        conn.close()

def test_create_inventory_item_respects_external_transaction():
    conn = connection()
    try:
        conn.execute(
            "INSERT INTO service_orders (folio) VALUES (?)",
            ("ORD-TRANSACTION",),
        )
        conn.commit()

        conn.execute(
            "UPDATE service_orders SET notes = ? WHERE id = 1",
            ("cambio pendiente del llamador",),
        )

        item = inventory_service.create_inventory_item(
            "Producto transaccional",
            stock=2,
            unit_cost=10,
            sale_price=20,
            connection=conn,
        )

        assert item.id is not None
        assert conn.in_transaction
        assert inventory_service.get_inventory_item(item.id, conn) is not None

        # El rollback del llamador debe revertir tanto su cambio como
        # la creación del producto, porque ambos pertenecen a su transacción.
        conn.rollback()

        assert inventory_service.get_inventory_item(item.id, conn) is None
        assert conn.execute(
            "SELECT notes FROM service_orders WHERE id = 1"
        ).fetchone()[0] == ""
    finally:
        conn.close()
