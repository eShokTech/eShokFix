import sqlite3
from pathlib import Path

import pytest

from app.services import inventory_service

ROOT = Path(__file__).resolve().parents[1]


def connection():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    # C4 inventory/technical migrations depend on service_orders and users.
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
        folio TEXT NOT NULL
    );
    """)
    conn.executescript((ROOT / "migrations" / "026_inventory_repair_parts.sql").read_text(encoding="utf-8"))
    conn.executescript((ROOT / "migrations" / "027_repair_technical_operation.sql").read_text(encoding="utf-8"))
    conn.executescript((ROOT / "migrations" / "028_repair_external_piece_name.sql").read_text(encoding="utf-8"))

    # El servicio actual de C4 soporta piezas ligadas a una reparación,
    # merma/daño y bajas históricas. Algunas fixtures históricas se quedaron
    # con el esquema inicial de 026/027, así que completamos aquí el contrato
    # que ya utiliza inventory_service.
    conn.execute(
        "ALTER TABLE repair_part_usage ADD COLUMN repair_item_id INTEGER"
    )
    conn.execute(
        "ALTER TABLE repair_part_usage ADD COLUMN usage_type TEXT NOT NULL DEFAULT 'PART'"
    )
    conn.execute(
        "ALTER TABLE repair_part_usage ADD COLUMN active INTEGER NOT NULL DEFAULT 1"
    )

    conn.execute("""
        CREATE TABLE inventory_movements_current (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            inventory_item_id INTEGER NOT NULL,
            movement_type TEXT NOT NULL,
            quantity REAL NOT NULL,
            stock_before REAL NOT NULL,
            stock_after REAL NOT NULL,
            reference TEXT,
            service_order_id INTEGER,
            created_by INTEGER,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (inventory_item_id) REFERENCES inventory_items(id),
            FOREIGN KEY (service_order_id) REFERENCES service_orders(id),
            CHECK (quantity > 0),
            CHECK (movement_type IN ('ENTRADA', 'SALIDA', 'AJUSTE', 'MERMA'))
        )
    """)
    conn.execute("""
        INSERT INTO inventory_movements_current
            (id, inventory_item_id, movement_type, quantity, stock_before,
             stock_after, reference, service_order_id, created_by, created_at)
        SELECT id, inventory_item_id, movement_type, quantity, stock_before,
               stock_after, reference, service_order_id, created_by, created_at
        FROM inventory_movements
    """)
    conn.execute("DROP TABLE inventory_movements")
    conn.execute("ALTER TABLE inventory_movements_current RENAME TO inventory_movements")
    conn.commit()
    return conn


def test_inventory_consumption_is_deferred_until_close(monkeypatch):
    conn = connection()
    try:
        conn.execute("INSERT INTO service_orders (folio) VALUES ('ORD-00001')")
        conn.commit()
        monkeypatch.setattr(inventory_service, "get_connection", lambda: conn)
        item = inventory_service.create_inventory_item("Pantalla OLED", stock=2, connection=conn)
        # create_inventory_item commits on the supplied mocked connection.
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
