import sqlite3
from pathlib import Path

import pytest

from app.services import normal_pos_service, normal_return_service, inventory_service
from app.models.repair_pos import RepairPaymentLine

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def connection(monkeypatch):
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password_hash TEXT, role TEXT, active INTEGER DEFAULT 1);
    INSERT INTO users VALUES (1, 'tester', '', 'ADMIN', 1);
    CREATE TABLE clients (id INTEGER PRIMARY KEY, name TEXT);
    CREATE TABLE service_orders (id INTEGER PRIMARY KEY, folio TEXT, failure_description TEXT, status TEXT);
    CREATE TABLE financial_operations (
        id INTEGER PRIMARY KEY AUTOINCREMENT, operation_number TEXT UNIQUE NOT NULL,
        operation_type TEXT NOT NULL, service_order_id INTEGER, client_id INTEGER,
        currency_code TEXT, subtotal REAL, discount REAL, total REAL,
        advance_recognized REAL, final_payment REAL, total_paid REAL, status TEXT,
        created_by INTEGER, closed_by INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP, closed_at TEXT
    );
    CREATE TABLE financial_payments (id INTEGER PRIMARY KEY AUTOINCREMENT, financial_operation_id INTEGER NOT NULL,
        payment_method TEXT, currency_code TEXT, received_amount REAL, applied_amount REAL,
        exchange_rate REAL, reference TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE cash_movements (id INTEGER PRIMARY KEY AUTOINCREMENT, financial_operation_id INTEGER,
        movement_type TEXT, payment_method TEXT, currency_code TEXT, amount REAL, reference TEXT, created_by INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE schema_version (version INTEGER PRIMARY KEY);
    """)
    conn.executescript((ROOT / "migrations" / "026_inventory_repair_parts.sql").read_text(encoding="utf-8"))
    conn.executescript((ROOT / "migrations" / "030_audit_log.sql").read_text(encoding="utf-8"))
    conn.executescript((ROOT / "migrations" / "035_normal_pos_products.sql").read_text(encoding="utf-8"))
    conn.executescript((ROOT / "migrations" / "036_inventory_price_history.sql").read_text(encoding="utf-8"))
    conn.executescript((ROOT / "migrations" / "037_financial_operation_notes.sql").read_text(encoding="utf-8"))
    conn.executescript((ROOT / "migrations" / "040_normal_pos_returns.sql").read_text(encoding="utf-8"))
    monkeypatch.setattr(normal_pos_service, "get_main_currency", lambda: "MXN")
    monkeypatch.setattr(normal_return_service, "get_main_currency", lambda: "MXN")

    def fake_allocate(lines, balance_due, base_currency):
        remaining = round(balance_due, 2)
        allocated=[]; received=0.0; change=0.0
        for source in lines:
            applied=min(source.received_amount * source.exchange_rate, remaining)
            line=RepairPaymentLine(payment_method=source.payment_method,currency_code=source.currency_code,
                received_amount=source.received_amount,exchange_rate=source.exchange_rate,reference=source.reference,
                applied_amount=round(applied,2),change_amount=round(max(source.received_amount*source.exchange_rate-applied,0),2))
            remaining=round(remaining-applied,2); received += source.received_amount*source.exchange_rate; change += line.change_amount; allocated.append(line)
        return allocated, round(balance_due-remaining,2), round(received,2), round(change,2)
    monkeypatch.setattr(normal_pos_service.repair_pos_service, "_allocate_payments", fake_allocate)
    yield conn
    conn.close()


def _sale(connection):
    item=inventory_service.create_inventory_item("Cargador",sku="C-01",stock=2,unit_cost=50,sale_price=100,connection=connection)
    result=normal_pos_service.finalize_normal_sale(
        [{"inventory_item_id":item.id,"quantity":2}],
        payment_lines=[RepairPaymentLine(payment_method="EFECTIVO",currency_code="MXN",received_amount=200,exchange_rate=1)],
        changed_by=1,connection=connection)
    return item,result


def test_partial_return_restores_inventory_and_keeps_original_sale(connection):
    item,result=_sale(connection)
    returned=normal_return_service.finalize_normal_return(
        result["operation"].operation_number,
        [{"sale_item_id":1,"quantity":1}], reason="Cliente devolvió una pieza", changed_by=1, connection=connection)
    assert returned["total"] == pytest.approx(100)
    assert inventory_service.get_inventory_item(item.id,connection).stock == pytest.approx(1)
    original=connection.execute("SELECT status,total FROM financial_operations WHERE id=?",(result["operation"].id,)).fetchone()
    assert original == ("CLOSED",200)
    refund=connection.execute("SELECT operation_type,total,status FROM financial_operations WHERE id=?",(returned["operation"].id,)).fetchone()
    assert refund == ("DEVOLUCION",100,"CLOSED")
    movement=connection.execute("SELECT movement_type,quantity FROM inventory_movements WHERE inventory_item_id=? ORDER BY id DESC LIMIT 1",(item.id,)).fetchone()
    assert movement == ("ENTRADA",1)


def test_return_cannot_exceed_sold_quantity(connection):
    item,result=_sale(connection)
    with pytest.raises(ValueError,match="No puedes devolver más"):
        normal_return_service.finalize_normal_return(result["operation"].operation_number,[{"sale_item_id":1,"quantity":3}],reason="Exceso",changed_by=1,connection=connection)
    assert inventory_service.get_inventory_item(item.id,connection).stock == pytest.approx(0)
    assert connection.execute("SELECT COUNT(*) FROM normal_sale_return_items").fetchone()[0] == 0


def test_second_return_only_allows_remaining_quantity(connection):
    item,result=_sale(connection)
    normal_return_service.finalize_normal_return(result["operation"].operation_number,[{"sale_item_id":1,"quantity":1}],reason="Primera",changed_by=1,connection=connection)
    normal_return_service.finalize_normal_return(result["operation"].operation_number,[{"sale_item_id":1,"quantity":1}],reason="Segunda",changed_by=1,connection=connection)
    assert inventory_service.get_inventory_item(item.id,connection).stock == pytest.approx(2)
    with pytest.raises(ValueError,match="ya fue devuelta por completo"):
        normal_return_service.get_returnable_sale(result["operation"].operation_number,connection=connection)



def test_failed_return_rolls_back_all_side_effects_inside_caller_transaction(connection, monkeypatch):
    item, result = _sale(connection)

    def fail_close(*args, **kwargs):
        raise RuntimeError("fallo simulado al cerrar devolución")

    monkeypatch.setattr(normal_return_service.financial_service, "close_operation", fail_close)

    with pytest.raises(RuntimeError, match="fallo simulado"):
        normal_return_service.finalize_normal_return(
            result["operation"].operation_number,
            [{"sale_item_id": 1, "quantity": 1}],
            reason="Prueba de atomicidad",
            changed_by=1,
            connection=connection,
        )

    assert connection.execute(
        "SELECT COUNT(*) FROM financial_operations"
    ).fetchone()[0] == 1
    assert connection.execute(
        "SELECT COUNT(*) FROM normal_sale_returns"
    ).fetchone()[0] == 0
    assert connection.execute(
        "SELECT COUNT(*) FROM normal_sale_return_items"
    ).fetchone()[0] == 0
    assert connection.execute(
        "SELECT COUNT(*) FROM cash_movements"
    ).fetchone()[0] == 1
    assert inventory_service.get_inventory_item(item.id, connection).stock == pytest.approx(0)
