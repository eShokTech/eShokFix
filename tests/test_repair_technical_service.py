import sqlite3
from pathlib import Path

import pytest

from app.models.service_order import ServiceOrder
from app.services import repair_pos_service
from app.services import repair_technical_service
from app.services import inventory_service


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
        "034_technical_pricing_percentage_sale.sql",
        "038_technical_operation_active.sql",
    ):
        conn.executescript((ROOT / "migrations" / name).read_text(encoding="utf-8"))

    conn.execute("INSERT INTO users (username, password_hash, role) VALUES ('tecnico','x','TECNICO')")
    conn.execute("INSERT INTO clients (name) VALUES ('Cliente')")
    conn.execute("""
        INSERT INTO service_orders
        (folio, client_id, failure_description, status, price, balance, currency_code)
        VALUES ('ORD-TECH-01', 1, 'Cambio de pantalla', 'LISTO', 700, 700, 'MXN')
    """)
    conn.commit()
    conn.executescript((ROOT / "migrations" / "033_multiple_repair_items.sql").read_text(encoding="utf-8"))
    conn.commit()
    conn.executescript((ROOT / "migrations" / "044_fix_supplier_piece_constraint.sql").read_text(encoding="utf-8"))
    conn.commit()
    conn.executescript((ROOT / "migrations" / "045_restore_repair_part_usage_active.sql").read_text(encoding="utf-8"))
    conn.commit()

    def current_order(order_id, connection=None):
        row = conn.execute("""
            SELECT id, folio, client_id, device_id, failure_description, diagnosis,
                   technician, status, price, advance, balance, currency_code,
                   payment_method, received_at, estimated_delivery_at, warranty_days,
                   completed_at, delivered_at, notes, created_at, updated_at,
                   customer_name, customer_phone, public_token, include_qr,
                   repair_type_id, repair_variant_id
            FROM service_orders WHERE id = ?
        """, (order_id,)).fetchone()
        return ServiceOrder(
            id=row[0], folio=row[1], client_id=row[2], device_id=row[3],
            failure_description=row[4], diagnosis=row[5], technician=row[6],
            status=row[7], price=row[8], advance=row[9], balance=row[10],
            currency_code=row[11], payment_method=row[12], received_at=row[13],
            estimated_delivery_at=row[14], warranty_days=row[15],
            completed_at=row[16], delivered_at=row[17], notes=row[18],
            created_at=row[19], updated_at=row[20], customer_name=row[21],
            customer_phone=row[22], public_token=row[23], include_qr=bool(row[24])
        )

    monkeypatch.setattr(repair_technical_service, "get_service_order", current_order)
    pricing = {"method": repair_technical_service.PRICING_DIRECT_COST, "value": 0.0}
    monkeypatch.setattr(
        repair_technical_service,
        "get_technical_pricing_config",
        lambda: (pricing["method"], pricing["value"]),
    )
    monkeypatch.setattr(
        repair_technical_service,
        "set_technical_pricing_config",
        lambda method, value: (
            pricing.update(
                method=(method or repair_technical_service.PRICING_DIRECT_COST).strip().upper(),
                value=float(value or 0),
            )
            or (pricing["method"], pricing["value"])
        ),
    )
    yield conn
    conn.close()


def test_technical_operation_calculates_real_result_and_consumes_multiple_parts(connection):
    first = inventory_service.create_inventory_item(
        "Pantalla OLED", stock=2, unit_cost=200, connection=connection
    )
    second = inventory_service.create_inventory_item(
        "Adhesivo", stock=5, unit_cost=20, connection=connection
    )

    result = repair_technical_service.save_technical_operation(
        1,
        technician_user_id=1,
        pricing_method=repair_technical_service.PRICING_DIRECT_COST,
        costs=[
            {"concept_type": "LABOR", "label": "Mano de obra", "amount": 100},
            {"concept_type": "OTHER", "label": "Envío", "amount": 50},
        ],
        created_by=1,
        close=True,
        part_usages=[
            {
                "source_type": "INVENTORY",
                "inventory_item_id": first.id,
                "quantity": 1,
                "piece_name": first.name,
                "unit_cost": first.unit_cost,
            },
            {
                "source_type": "INVENTORY",
                "inventory_item_id": second.id,
                "quantity": 2,
                "piece_name": second.name,
                "unit_cost": second.unit_cost,
            },
        ],
        connection=connection,
    )

    # La mano de obra es ingreso del negocio: 200 + (2 * 20) + 50 = 290.
    assert result["direct_cost_total"] == pytest.approx(290)
    assert result["profit_amount"] == pytest.approx(410)
    assert result["result_amount"] == pytest.approx(410)
    assert result["status"] == "CLOSED"
    assert inventory_service.get_inventory_item(first.id, connection).stock == pytest.approx(1)
    assert inventory_service.get_inventory_item(second.id, connection).stock == pytest.approx(3)


def test_external_piece_keeps_provider_and_cost_inside_repair(connection):
    result = repair_technical_service.save_technical_operation(
        1,
        technician_user_id=1,
        costs=[],
        created_by=1,
        close=True,
        part_usages=[
            {
                "source_type": "EXTERNAL",
                "quantity": 1,
                "piece_name": "Pantalla OLED externa",
                "provider_name": "Proveedor local",
                "unit_cost": 450,
            }
        ],
        connection=connection,
    )

    assert result["direct_cost_total"] == pytest.approx(450)
    assert connection.execute(
        "SELECT piece_name, provider_name, unit_cost FROM repair_part_usage WHERE service_order_id=1"
    ).fetchone() == ("Pantalla OLED externa", "Proveedor local", 450)


def test_supplier_piece_keeps_provider_and_cost_without_inventory(connection):
    result = repair_technical_service.save_technical_operation(
        1,
        technician_user_id=1,
        costs=[],
        created_by=1,
        close=True,
        part_usages=[{
            "source_type": "SUPPLIER",
            "quantity": 1,
            "piece_name": "Pantalla de proveedor",
            "provider_name": "Proveedor local",
            "unit_cost": 650,
        }],
        connection=connection,
    )

    assert result["status"] == "CLOSED"
    assert result["direct_cost_total"] == pytest.approx(650)
    assert connection.execute(
        "SELECT source_type, inventory_item_id, piece_name, provider_name, unit_cost "
        "FROM repair_part_usage WHERE service_order_id=1"
    ).fetchone() == ("SUPPLIER", None, "Pantalla de proveedor", "Proveedor local", 650)

def test_percentage_sale_rule_calculates_target_without_changing_historical_sale(connection):
    repair_technical_service.set_technical_pricing_config(
        repair_technical_service.PRICING_PERCENTAGE_SALE,
        30,
    )
    result = repair_technical_service.calculate_technical_result(
        sale=700,
        direct_cost=350,
    )
    assert result["result"] == pytest.approx(350)
    assert result["target_sale"] == pytest.approx(500)
    assert result["method"] == repair_technical_service.PRICING_PERCENTAGE_SALE


def test_negative_result_is_preserved_as_real_loss(connection):
    result = repair_technical_service.calculate_technical_result(
        sale=200,
        direct_cost=350,
        method=repair_technical_service.PRICING_DIRECT_COST,
        value=0,
    )
    assert result["result"] == pytest.approx(-150)


def test_technical_costs_and_parts_can_belong_to_individual_repairs(connection):
    from app.services import repair_item_service

    first = repair_item_service.get_repair_items(1, connection)[0]
    second = repair_item_service.add_repair_item(
        1,
        description="Cambio de batería",
        sale_amount=300,
        connection=connection,
    )

    item = inventory_service.create_inventory_item(
        "Batería", stock=2, unit_cost=100, connection=connection
    )

    result = repair_technical_service.save_technical_operation(
        1,
        technician_user_id=1,
        pricing_method=repair_technical_service.PRICING_DIRECT_COST,
        costs=[
            {
                "concept_type": "LABOR",
                "label": "Pantalla mano de obra",
                "amount": 100,
                "repair_item_id": first["id"],
            },
            {
                "concept_type": "LABOR",
                "label": "Batería mano de obra",
                "amount": 50,
                "repair_item_id": second["id"],
            },
        ],
        created_by=1,
        close=True,
        part_usages=[
            {
                "source_type": "INVENTORY",
                "inventory_item_id": item.id,
                "quantity": 1,
                "piece_name": item.name,
                "unit_cost": item.unit_cost,
                "repair_item_id": second["id"],
            },
        ],
        connection=connection,
    )

    assert result["parts"][0]["repair_item_id"] == second["id"]

    breakdown = repair_item_service.get_repair_items_with_financials(
        1,
        connection=connection,
    )
    first_financial = next(x for x in breakdown["items"] if x["id"] == first["id"])
    second_financial = next(x for x in breakdown["items"] if x["id"] == second["id"])

    assert first_financial["labor_total"] == pytest.approx(100)
    assert first_financial["direct_cost_total"] == pytest.approx(0)
    assert first_financial["result_amount"] == pytest.approx(700)
    assert second_financial["labor_total"] == pytest.approx(50)
    assert second_financial["direct_cost_total"] == pytest.approx(100)
    assert second_financial["result_amount"] == pytest.approx(200)
    assert breakdown["sale_total"] == pytest.approx(1000)
    assert breakdown["direct_cost_total"] == pytest.approx(100)
    assert breakdown["result_total"] == pytest.approx(900)


def test_percentage_sale_method_can_be_saved_on_technical_operation(connection):
    result = repair_technical_service.save_technical_operation(
        1,
        technician_user_id=1,
        pricing_method=repair_technical_service.PRICING_PERCENTAGE_SALE,
        profit_value=30,
        costs=[],
        created_by=1,
        close=True,
        part_usages=[],
        connection=connection,
    )

    assert result["pricing_method"] == repair_technical_service.PRICING_PERCENTAGE_SALE
    assert result["result_amount"] == pytest.approx(700)
