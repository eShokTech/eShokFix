import sqlite3
from pathlib import Path

import pytest

from app.services import repair_item_service


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def connection(monkeypatch):
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password_hash TEXT,
        role TEXT DEFAULT 'USER',
        active INTEGER DEFAULT 1,
        must_change_password INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT
    );
    CREATE TABLE service_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        folio TEXT NOT NULL,
        client_id INTEGER,
        device_id INTEGER,
        failure_description TEXT NOT NULL,
        diagnosis TEXT DEFAULT '',
        technician TEXT DEFAULT '',
        status TEXT NOT NULL,
        price REAL DEFAULT 0,
        advance REAL DEFAULT 0,
        balance REAL DEFAULT 0,
        currency_code TEXT DEFAULT 'MXN',
        payment_method TEXT DEFAULT '',
        received_at TEXT DEFAULT '',
        estimated_delivery_at TEXT DEFAULT '',
        warranty_days INTEGER DEFAULT 0,
        completed_at TEXT DEFAULT '',
        delivered_at TEXT DEFAULT '',
        notes TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
        customer_name TEXT DEFAULT '',
        customer_phone TEXT DEFAULT '',
        public_token TEXT DEFAULT '',
        include_qr INTEGER DEFAULT 0
    );
    """)
    for name in (
        "008_service_order_status_timestamps.sql",
        "021_repair_catalog.sql",
        "022_service_order_repair_type.sql",
        "026_inventory_repair_parts.sql",
        "027_repair_technical_operation.sql",
        "028_repair_external_piece_name.sql",
        "031_technical_correction_history.sql",
        "032_repair_part_usage_type.sql",
        "033_multiple_repair_items.sql",
        "034_technical_pricing_percentage_sale.sql",
    ):
        conn.executescript((ROOT / "migrations" / name).read_text(encoding="utf-8"))

    conn.execute(
        """
        INSERT INTO service_orders
            (folio, client_id, device_id, failure_description,
             status, price, advance, balance, currency_code)
        VALUES ('ORD-MULTI-01', 1, 1, 'Cambio de pantalla',
                'LISTO', 1000, 0, 1000, 'MXN')
        """
    )
    conn.commit()
    conn.executescript((ROOT / "migrations" / "033_multiple_repair_items.sql").read_text(encoding="utf-8"))
    conn.executescript((ROOT / "migrations" / "038_technical_operation_active.sql").read_text(encoding="utf-8"))
    conn.commit()
    yield conn
    conn.close()


def test_existing_order_is_backfilled_as_first_repair(connection):
    items = repair_item_service.get_repair_items(1, connection)
    assert len(items) == 1
    assert items[0]["position"] == 1
    assert items[0]["description"] == "Cambio de pantalla"
    assert items[0]["sale_amount"] == pytest.approx(1000)


def test_add_repair_updates_order_total_and_keeps_each_repair_separate(connection):
    second = repair_item_service.add_repair_item(
        1,
        description="Cambio de batería",
        sale_amount=500,
        warranty_days=90,
        connection=connection,
    )

    assert second["position"] == 2
    items = repair_item_service.get_repair_items(1, connection)
    assert [item["sale_amount"] for item in items] == [1000, 500]

    order = connection.execute(
        "SELECT price, balance FROM service_orders WHERE id = 1"
    ).fetchone()
    assert order == pytest.approx((1500, 1500))


def test_update_repair_changes_only_that_repair_and_resyncs_total(connection):
    second = repair_item_service.add_repair_item(
        1,
        description="Cambio de batería",
        sale_amount=500,
        connection=connection,
    )
    repair_item_service.update_repair_item(
        second["id"],
        description="Cambio de batería premium",
        sale_amount=650,
        warranty_days=120,
        connection=connection,
    )

    items = repair_item_service.get_repair_items(1, connection)
    assert items[1]["description"] == "Cambio de batería premium"
    assert items[1]["sale_amount"] == pytest.approx(650)
    assert items[1]["warranty_days"] == 120

    total = connection.execute(
        "SELECT price FROM service_orders WHERE id = 1"
    ).fetchone()[0]
    assert total == pytest.approx(1650)


def test_cannot_reduce_total_below_already_paid_amount(connection):
    connection.execute(
        "UPDATE service_orders SET advance = 1200, balance = 0 WHERE id = 1"
    )
    connection.commit()

    with pytest.raises(ValueError, match="ya pagado"):
        repair_item_service.update_repair_item(
            1,
            sale_amount=1000,
            connection=connection,
        )


def test_remove_requires_at_least_one_repair(connection):
    with pytest.raises(ValueError, match="al menos una"):
        repair_item_service.remove_repair_item(1, connection=connection)


def test_remove_reorders_remaining_repairs(connection):
    second = repair_item_service.add_repair_item(
        1,
        description="Cambio de batería",
        sale_amount=500,
        connection=connection,
    )
    third = repair_item_service.add_repair_item(
        1,
        description="Centro de carga",
        sale_amount=300,
        connection=connection,
    )

    repair_item_service.remove_repair_item(second["id"], connection=connection)
    items = repair_item_service.get_repair_items(1, connection)

    assert [item["position"] for item in items] == [1, 2]
    assert items[1]["description"] == "Centro de carga"
    assert items[1]["id"] == third["id"]
