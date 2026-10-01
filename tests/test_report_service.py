import sqlite3

import pytest

from app.services import report_service


@pytest.fixture
def connection():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
    CREATE TABLE clients (id INTEGER PRIMARY KEY, name TEXT, phone TEXT);
    CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT);
    CREATE TABLE service_orders (id INTEGER PRIMARY KEY, folio TEXT);
    CREATE TABLE financial_operations (
        id INTEGER PRIMARY KEY, operation_number TEXT, operation_type TEXT,
        service_order_id INTEGER, client_id INTEGER, currency_code TEXT,
        subtotal REAL, discount REAL, total REAL, status TEXT,
        closed_at TEXT
    );
    CREATE TABLE financial_payments (
        id INTEGER PRIMARY KEY, financial_operation_id INTEGER,
        payment_method TEXT, currency_code TEXT,
        received_amount REAL, applied_amount REAL
    );
    CREATE TABLE normal_sale_items (
        id INTEGER PRIMARY KEY, financial_operation_id INTEGER,
        sku TEXT, product_name TEXT, quantity REAL, unit_price REAL, line_total REAL
    );
    CREATE TABLE repair_technical_operations (
        id INTEGER PRIMARY KEY, service_order_id INTEGER,
        technician_user_id INTEGER, direct_cost_total REAL,
        result_amount REAL, status TEXT
    );
    CREATE TABLE cash_cuts (
        id INTEGER PRIMARY KEY, cut_type TEXT, ended_at TEXT, created_by INTEGER
    );
    CREATE TABLE cash_cut_movements (
        id INTEGER PRIMARY KEY, cut_id INTEGER, cash_movement_id INTEGER
    );
    """)
    yield conn
    conn.close()


def test_report_summary_uses_closed_operations_and_filters_date(monkeypatch, connection):
    connection.execute(
        "INSERT INTO clients VALUES (1, 'Ana', '899')"
    )
    connection.execute(
        """INSERT INTO financial_operations VALUES
        (1, 'V-1', 'VENTA', NULL, 1, 'MXN', 100, 0, 100, 'CLOSED', '2026-10-01T10:00:00'),
        (2, 'V-2', 'VENTA', NULL, 1, 'MXN', 200, 20, 180, 'OPEN', '2026-10-01T11:00:00'),
        (3, 'V-3', 'VENTA', NULL, 1, 'MXN', 300, 0, 300, 'CLOSED', '2026-09-30T11:00:00')
        """
    )
    connection.commit()
    monkeypatch.setattr(report_service, "get_connection", lambda: connection)

    result = report_service.get_report_summary("2026-10-01", "2026-10-01")

    assert result["operations"] == 1
    assert result["sales"] == pytest.approx(100)
    assert result["discount"] == pytest.approx(0)


def test_payment_and_product_reports(monkeypatch, connection):
    connection.execute(
        "INSERT INTO financial_operations VALUES (1, 'V-1', 'VENTA', NULL, NULL, 'MXN', 100, 0, 100, 'CLOSED', '2026-10-01T10:00:00')"
    )
    connection.execute(
        "INSERT INTO financial_payments VALUES (1, 1, 'EFECTIVO', 'MXN', 100, 100)"
    )
    connection.execute(
        "INSERT INTO normal_sale_items VALUES (1, 1, 'A1', 'Cable', 2, 50, 100)"
    )
    connection.commit()
    monkeypatch.setattr(report_service, "get_connection", lambda: connection)

    payments = report_service.get_payment_summary("2026-10-01", "2026-10-01", connection)
    products = report_service.get_product_summary("2026-10-01", "2026-10-01", connection)

    assert payments[0]["payment_method"] == "EFECTIVO"
    assert payments[0]["received"] == pytest.approx(100)
    assert products[0]["product_name"] == "Cable"
    assert products[0]["quantity"] == pytest.approx(2)


def test_report_ignores_open_repair_technical_operation(monkeypatch, connection):
    connection.execute(
        "INSERT INTO financial_operations VALUES (1, 'R-1', 'REPARACION', 7, NULL, 'MXN', 500, 0, 500, 'CLOSED', '2026-10-01T10:00:00')"
    )
    connection.execute(
        "INSERT INTO service_orders VALUES (7, 'S-7')"
    )
    connection.execute(
        "INSERT INTO repair_technical_operations VALUES (1, 7, 4, 200, 300, 'OPEN')"
    )
    connection.commit()
    monkeypatch.setattr(report_service, "get_connection", lambda: connection)

    result = report_service.get_repair_profitability("2026-10-01", "2026-10-01")

    assert len(result) == 1
    assert result[0]["direct_cost"] == pytest.approx(0)
    assert result[0]["result"] == pytest.approx(0)
    assert result[0]["technical_closed"] is False


def test_report_data_contains_all_sections(monkeypatch, connection):
    monkeypatch.setattr(report_service, "get_connection", lambda: connection)
    data = report_service.get_report_data()
    assert set(data) == {
        "summary", "sales_by_type", "payments", "repairs",
        "technicians", "clients", "products", "cuts",
    }
