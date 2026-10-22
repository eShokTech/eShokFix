import sqlite3
from pathlib import Path

import pytest

from app.models.repair_pos import RepairPaymentLine
from app.services import commercial_rules_service, normal_pos_service, inventory_service


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def connection(monkeypatch):
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password_hash TEXT,
        role TEXT DEFAULT 'USER',
        active INTEGER DEFAULT 1
    );
    INSERT INTO users (username, password_hash, role, active) VALUES ('tester', '', 'ADMIN', 1);
    CREATE TABLE clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        is_active INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE service_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        folio TEXT,
        failure_description TEXT,
        status TEXT
    );
    CREATE TABLE financial_operations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        operation_number TEXT UNIQUE NOT NULL,
        operation_type TEXT NOT NULL,
        service_order_id INTEGER,
        client_id INTEGER,
        currency_code TEXT,
        subtotal REAL,
        discount REAL,
        total REAL,
        advance_recognized REAL,
        final_payment REAL,
        total_paid REAL,
        status TEXT,
        created_by INTEGER,
        closed_by INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        closed_at TEXT
    );
    CREATE TABLE financial_payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        financial_operation_id INTEGER NOT NULL,
        payment_method TEXT,
        currency_code TEXT,
        received_amount REAL,
        applied_amount REAL,
        exchange_rate REAL,
        reference TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE cash_movements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        financial_operation_id INTEGER,
        movement_type TEXT,
        payment_method TEXT,
        currency_code TEXT,
        amount REAL,
        reference TEXT,
        created_by INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE schema_version (version INTEGER PRIMARY KEY);
    """)
    conn.executescript(
        (ROOT / "migrations" / "026_inventory_repair_parts.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "030_audit_log.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "035_normal_pos_products.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "036_inventory_price_history.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "037_financial_operation_notes.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "047_fidelity_rules.sql").read_text(encoding="utf-8")
    )

    monkeypatch.setattr(normal_pos_service, "get_main_currency", lambda: "MXN")

    def fake_allocate(lines, balance_due, base_currency):
        remaining = round(balance_due, 2)
        allocated = []
        received = 0.0
        change = 0.0
        for source in lines:
            line = RepairPaymentLine(
                payment_method=source.payment_method,
                currency_code=source.currency_code,
                received_amount=source.received_amount,
                exchange_rate=source.exchange_rate,
                reference=source.reference,
            )
            applied = min(line.received_amount * line.exchange_rate, remaining)
            line.applied_amount = round(applied, 2)
            line.change_amount = round(
                max(line.received_amount * line.exchange_rate - applied, 0),
                2,
            )
            remaining = round(remaining - applied, 2)
            received += line.received_amount * line.exchange_rate
            change += line.change_amount
            allocated.append(line)
        return allocated, round(balance_due - remaining, 2), round(received, 2), round(change, 2)

    monkeypatch.setattr(
        normal_pos_service.repair_pos_service,
        "_allocate_payments",
        fake_allocate,
    )

    yield conn
    conn.close()


def test_normal_sale_closes_financially_and_deducts_inventory(connection):
    item = inventory_service.create_inventory_item(
        "Cable USB-C",
        sku="USB-C-01",
        stock=5,
        unit_cost=30,
        sale_price=100,
        connection=connection,
    )
    result = normal_pos_service.finalize_normal_sale(
        [{"inventory_item_id": item.id, "quantity": 2}],
        payment_lines=[
            RepairPaymentLine(
                payment_method="EFECTIVO",
                currency_code="MXN",
                received_amount=200,
                exchange_rate=1,
            )
        ],
        changed_by=1,
        connection=connection,
    )

    assert result["operation"].operation_type == "VENTA"
    assert result["operation"].status == "CLOSED"
    assert result["operation"].total == pytest.approx(200)
    # La transacción sigue bajo control del llamador.
    assert connection.in_transaction
    assert inventory_service.get_inventory_item(item.id, connection).stock == pytest.approx(3)

    sale_row = connection.execute(
        """
        SELECT product_name, quantity, unit_price, unit_cost, line_total
        FROM normal_sale_items
        WHERE financial_operation_id = ?
        """,
        (result["operation"].id,),
    ).fetchone()
    assert sale_row == ("Cable USB-C", 2, 100, 30, 200)

    movement = connection.execute(
        """
        SELECT movement_type, quantity
        FROM inventory_movements
        WHERE inventory_item_id = ? AND movement_type = 'SALIDA'
        ORDER BY id DESC LIMIT 1
        """,
        (item.id,),
    ).fetchone()
    assert movement == ("SALIDA", 2)


def test_normal_sale_does_not_consume_inventory_when_payment_is_partial(connection):
    item = inventory_service.create_inventory_item(
        "Cargador",
        stock=3,
        unit_cost=80,
        connection=connection,
    )
    connection.execute(
        "UPDATE inventory_items SET sale_price = 150 WHERE id = ?",
        (item.id,),
    )
    connection.commit()

    with pytest.raises(ValueError, match="completamente pagada"):
        normal_pos_service.finalize_normal_sale(
            [{"inventory_item_id": item.id, "quantity": 1}],
            payment_lines=[
                RepairPaymentLine(
                    payment_method="EFECTIVO",
                    currency_code="MXN",
                    received_amount=50,
                    exchange_rate=1,
                )
            ],
            changed_by=1,
            connection=connection,
        )

    assert inventory_service.get_inventory_item(item.id, connection).stock == pytest.approx(3)
    assert connection.execute(
        "SELECT COUNT(*) FROM normal_sale_items"
    ).fetchone()[0] == 0


def test_normal_sale_persists_notes_and_price_history(connection):
    item = inventory_service.create_inventory_item(
        "Mica",
        sku="MICA-01",
        stock=2,
        unit_cost=20,
        sale_price=60,
        connection=connection,
    )
    inventory_service.set_inventory_sale_price(
        item.id,
        70,
        changed_by=1,
        reason="Actualización de mostrador",
        connection=connection,
    )
    result = normal_pos_service.finalize_normal_sale(
        [{"inventory_item_id": item.id, "quantity": 1}],
        payment_lines=[
            RepairPaymentLine(
                payment_method="EFECTIVO",
                currency_code="MXN",
                received_amount=70,
                exchange_rate=1,
            )
        ],
        changed_by=1,
        notes="Cliente pidió revisar el empaque.",
        connection=connection,
    )
    assert result["operation"].total == pytest.approx(70)
    notes = connection.execute(
        "SELECT notes FROM financial_operations WHERE id = ?",
        (result["operation"].id,),
    ).fetchone()[0]
    assert notes == "Cliente pidió revisar el empaque."
    history = connection.execute(
        """
        SELECT old_price, new_price, reason
        FROM inventory_price_history
        WHERE inventory_item_id = ?
        """,
        (item.id,),
    ).fetchone()
    assert history == (60, 70, "Actualización de mostrador")



def _enable_fidelity(monkeypatch):
    values = {
        commercial_rules_service.FIDELITY_ENABLED: "1",
        commercial_rules_service.FIDELITY_BENEFIT_TYPE: commercial_rules_service.BENEFIT_PERCENTAGE,
        commercial_rules_service.FIDELITY_BENEFIT_VALUE: "10",
        commercial_rules_service.FIDELITY_MIN_PURCHASE: "0",
        commercial_rules_service.FIDELITY_MIN_OPERATIONS: "0",
        commercial_rules_service.FIDELITY_MIN_TOTAL_SPEND: "0",
        commercial_rules_service.FIDELITY_MAX_USES_PER_CLIENT: "0",
        commercial_rules_service.FIDELITY_MIN_PURCHASE_ENABLED: "0",
        commercial_rules_service.FIDELITY_MIN_OPERATIONS_ENABLED: "0",
        commercial_rules_service.FIDELITY_MIN_TOTAL_SPEND_ENABLED: "0",
        commercial_rules_service.FIDELITY_MAX_USES_ENABLED: "0",
    }
    monkeypatch.setattr(
        commercial_rules_service,
        "get_setting",
        lambda key, default=None: values.get(key, default),
    )


def test_normal_sale_applies_and_records_fidelity_in_the_closed_operation(
    connection, monkeypatch
):
    _enable_fidelity(monkeypatch)
    client_id = connection.execute(
        "INSERT INTO clients (name, is_active) VALUES (?, 1)",
        ("Cliente frecuente",),
    ).lastrowid
    item = inventory_service.create_inventory_item(
        "Mica premium",
        stock=3,
        unit_cost=20,
        sale_price=100,
        connection=connection,
    )

    result = normal_pos_service.finalize_normal_sale(
        [{"inventory_item_id": item.id, "quantity": 1}],
        client_id=client_id,
        payment_lines=[
            RepairPaymentLine(
                payment_method="EFECTIVO",
                currency_code="MXN",
                received_amount=90,
                exchange_rate=1,
            )
        ],
        fidelity_applied=True,
        changed_by=1,
        connection=connection,
    )

    operation = result["operation"]
    assert operation.status == "CLOSED"
    assert operation.subtotal == pytest.approx(100)
    assert operation.discount == pytest.approx(10)
    assert operation.total == pytest.approx(90)
    assert inventory_service.get_inventory_item(item.id, connection).stock == pytest.approx(2)

    application = connection.execute(
        """
        SELECT client_id, financial_operation_id, benefit_type,
               benefit_value, discount_amount
        FROM fidelity_applications
        WHERE financial_operation_id = ?
        """,
        (operation.id,),
    ).fetchone()
    assert application == (client_id, operation.id, "PERCENTAGE", 10, 10)


def test_partial_normal_sale_does_not_consume_fidelity_or_inventory(
    connection, monkeypatch
):
    _enable_fidelity(monkeypatch)
    client_id = connection.execute(
        "INSERT INTO clients (name, is_active) VALUES (?, 1)",
        ("Cliente frecuente",),
    ).lastrowid
    item = inventory_service.create_inventory_item(
        "Cable premium",
        stock=2,
        unit_cost=15,
        sale_price=100,
        connection=connection,
    )

    with pytest.raises(ValueError, match="completamente pagada"):
        normal_pos_service.finalize_normal_sale(
            [{"inventory_item_id": item.id, "quantity": 1}],
            client_id=client_id,
            payment_lines=[
                RepairPaymentLine(
                    payment_method="EFECTIVO",
                    currency_code="MXN",
                    received_amount=50,
                    exchange_rate=1,
                )
            ],
            fidelity_applied=True,
            changed_by=1,
            connection=connection,
        )

    assert connection.execute(
        "SELECT COUNT(*) FROM fidelity_applications"
    ).fetchone()[0] == 0
    assert connection.execute(
        "SELECT COUNT(*) FROM financial_operations"
    ).fetchone()[0] == 0
    assert inventory_service.get_inventory_item(item.id, connection).stock == pytest.approx(2)

def test_normal_sale_rolls_back_all_changes_if_stock_changes_during_finalize(
    connection, monkeypatch
):
    item = inventory_service.create_inventory_item(
        "Adaptador USB-C",
        stock=1,
        unit_cost=25,
        sale_price=100,
        connection=connection,
    )
    # Trabajo previo de quien administra la conexión: el POS no debe
    # confirmarlo ni perderlo al revertir su propio intento.
    connection.execute(
        "INSERT INTO clients (name, is_active) VALUES (?, 1)",
        ("Cambio pendiente del llamador",),
    )
    original_prepare = normal_pos_service.prepare_normal_sale

    def prepare_then_simulate_stock_change(*args, **kwargs):
        draft = original_prepare(*args, **kwargs)
        # Simula que la existencia cambia después de validar el borrador,
        # pero antes de que el cierre vuelva a comprobarla.
        connection.execute(
            "UPDATE inventory_items SET stock = 0 WHERE id = ?",
            (item.id,),
        )
        return draft

    monkeypatch.setattr(
        normal_pos_service,
        "prepare_normal_sale",
        prepare_then_simulate_stock_change,
    )

    with pytest.raises(ValueError, match="No hay existencia suficiente"):
        normal_pos_service.finalize_normal_sale(
            [{"inventory_item_id": item.id, "quantity": 1}],
            payment_lines=[
                RepairPaymentLine(
                    payment_method="EFECTIVO",
                    currency_code="MXN",
                    received_amount=100,
                    exchange_rate=1,
                )
            ],
            changed_by=1,
            connection=connection,
        )

    assert connection.execute(
        "SELECT COUNT(*) FROM financial_operations"
    ).fetchone()[0] == 0
    assert connection.execute(
        "SELECT COUNT(*) FROM financial_payments"
    ).fetchone()[0] == 0
    assert connection.execute(
        "SELECT COUNT(*) FROM cash_movements"
    ).fetchone()[0] == 0
    assert connection.execute(
        "SELECT COUNT(*) FROM normal_sale_items"
    ).fetchone()[0] == 0
    assert inventory_service.get_inventory_item(item.id, connection).stock == pytest.approx(1)
    assert connection.execute(
        "SELECT COUNT(*) FROM clients WHERE name = ?",
        ("Cambio pendiente del llamador",),
    ).fetchone()[0] == 1
    assert connection.in_transaction
