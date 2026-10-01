import sqlite3
from pathlib import Path

import pytest

from app.services import inventory_service
from app.services import repair_technical_correction_service
from app.services import repair_technical_service


ROOT = Path(__file__).resolve().parents[1]


def connection():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password_hash TEXT,
        role TEXT,
        active INTEGER DEFAULT 1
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
        include_qr INTEGER DEFAULT 0,
        repair_type_id INTEGER,
        repair_variant_id INTEGER
    );
    """)
    for name in (
        "009_add_warranty_to_service_orders.sql",
        "021_repair_catalog.sql",
        "026_inventory_repair_parts.sql",
        "027_repair_technical_operation.sql",
        "028_repair_external_piece_name.sql",
        "030_audit_log.sql",
        "031_technical_correction_history.sql",
        "032_repair_part_usage_type.sql",
        "034_technical_pricing_percentage_sale.sql",
        "038_technical_operation_active.sql",
    ):
        conn.executescript(
            (ROOT / "migrations" / name).read_text(encoding="utf-8")
        )

    conn.execute(
        "INSERT INTO users (username, password_hash, role) VALUES ('admin','x','ADMIN')"
    )
    conn.execute(
        "INSERT INTO clients (name) VALUES ('Cliente')"
    )
    conn.execute(
        """
        INSERT INTO service_orders
            (folio, client_id, failure_description, status, price, balance)
        VALUES ('ORD-1', 1, 'Pantalla', 'LISTO', 700, 700)
        """
    )
    conn.commit()
    conn.executescript((ROOT / "migrations" / "033_multiple_repair_items.sql").read_text(encoding="utf-8"))
    conn.commit()
    return conn


def test_closed_technical_correction_reverses_old_inventory_and_records_audit():
    conn = connection()
    try:
        item = inventory_service.create_inventory_item(
            "Pantalla OLED", stock=2, unit_cost=200, connection=conn
        )

        repair_technical_service.save_technical_operation(
            1,
            technician_user_id=1,
            costs=[{"label": "Mano de obra", "amount": 100}],
            created_by=1,
            close=True,
            part_usages=[{
                "source_type": "INVENTORY",
                "inventory_item_id": item.id,
                "quantity": 1,
                "unit_cost": 200,
            }],
            connection=conn,
        )

        assert inventory_service.get_inventory_item(item.id, conn).stock == pytest.approx(1)

        result = repair_technical_correction_service.correct_closed_technical_operation(
            1,
            changed_by=1,
            reason="Se registró una pieza incorrecta.",
            costs=[{"label": "Mano de obra corregida", "amount": 150}],
            part_usages=[],
            connection=conn,
        )

        assert result["direct_cost_total"] == pytest.approx(150)
        assert result["result_amount"] == pytest.approx(550)
        assert inventory_service.get_inventory_item(item.id, conn).stock == pytest.approx(2)

        assert conn.execute(
            "SELECT COUNT(*) FROM repair_part_usage WHERE service_order_id=1"
        ).fetchone()[0] == 1
        assert conn.execute(
            "SELECT active FROM repair_part_usage WHERE service_order_id=1"
        ).fetchone()[0] == 0
        assert conn.execute(
            "SELECT COUNT(*) FROM inventory_movements "
            "WHERE service_order_id=1 AND movement_type='ENTRADA'"
        ).fetchone()[0] == 1
        assert conn.execute(
            "SELECT action, reason FROM audit_log "
            "WHERE entity_type='REPAIR_TECHNICAL_OPERATION'"
        ).fetchone() == (
            "TECHNICAL_CORRECTION",
            "Se registró una pieza incorrecta.",
        )
    finally:
        conn.close()


def test_closed_technical_correction_requires_admin():
    conn = connection()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES ('tech','x','TECNICO')"
        )
        conn.commit()

        repair_technical_service.save_technical_operation(
            1,
            technician_user_id=2,
            created_by=2,
            close=True,
            connection=conn,
        )

        with pytest.raises(ValueError, match="administrador"):
            repair_technical_correction_service.correct_closed_technical_operation(
                1,
                changed_by=2,
                reason="Intento de corrección",
                connection=conn,
            )
    finally:
        conn.close()
