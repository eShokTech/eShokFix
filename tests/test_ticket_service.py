import sqlite3

import pytest

from app.services import ticket_history_service, ticket_service


@pytest.fixture
def connection():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT
    );

    CREATE TABLE service_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        folio TEXT,
        device_id INTEGER
    );

    CREATE TABLE devices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        brand TEXT,
        model TEXT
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
        status TEXT,
        created_at TEXT,
        closed_at TEXT
    );

    CREATE TABLE financial_payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        financial_operation_id INTEGER NOT NULL,
        payment_method TEXT,
        currency_code TEXT,
        received_amount REAL,
        applied_amount REAL,
        reference TEXT
    );

    CREATE TABLE normal_sale_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        financial_operation_id INTEGER NOT NULL,
        sku TEXT,
        product_name TEXT,
        quantity REAL,
        unit_price REAL,
        line_total REAL
    );
    """)
    yield conn
    conn.close()


def test_render_ticket_escapes_business_and_footer(monkeypatch):
    ticket = ticket_service.TicketData(
        operation_id=1,
        operation_number="V-001",
        operation_type="VENTA",
        created_at="2026-09-30 10:00:00",
        closed_at="2026-09-30 10:05:00",
        client_name="Cliente <demo>",
        client_phone="899",
        currency_code="MXN",
        subtotal=100,
        discount=0,
        total=100,
        payments=[],
        items=[
            ticket_service.TicketItem(
                name="Cable <USB>",
                quantity=1,
                unit_price=100,
                line_total=100,
            )
        ],
    )

    values = {
        "business_name": "Taller <eShok>",
        "business_address": "Av. <Loma>",
        "business_phone": "",
        "business_whatsapp": "",
    }
    monkeypatch.setattr(
        ticket_service,
        "get_setting",
        lambda key, default="": values.get(key, default),
    )

    html = ticket_service.render_ticket_html(
        ticket,
        width_mm=58,
        footer_text="Garantía <general>",
    )

    assert "Taller &lt;eShok&gt;" in html
    assert "Cliente &lt;demo&gt;" in html
    assert "Cable &lt;USB&gt;" in html
    assert "Garantía &lt;general&gt;" in html
    assert "width:50mm" in html


def test_get_ticket_data_uses_closed_historical_operation(connection):
    connection.execute(
        "INSERT INTO clients (name, phone) VALUES (?, ?)",
        ("Cliente histórico", "899111"),
    )
    client_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]

    connection.execute(
        """
        INSERT INTO financial_operations (
            operation_number, operation_type, client_id, currency_code,
            subtotal, discount, total, status, created_at, closed_at
        )
        VALUES (?, 'VENTA', ?, 'MXN', ?, ?, ?, 'CLOSED', ?, ?)
        """,
        ("V-100", client_id, 150, 10, 140, "2026-09-30 10:00:00", "2026-09-30 10:10:00"),
    )
    operation_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]

    connection.execute(
        """
        INSERT INTO financial_payments (
            financial_operation_id, payment_method, currency_code,
            received_amount, applied_amount, reference
        )
        VALUES (?, 'EFECTIVO', 'MXN', 150, 140, '')
        """,
        (operation_id,),
    )
    connection.execute(
        """
        INSERT INTO normal_sale_items (
            financial_operation_id, sku, product_name, quantity, unit_price, line_total
        )
        VALUES (?, 'SKU-1', 'Producto histórico', 2, 70, 140)
        """,
        (operation_id,),
    )
    connection.commit()

    ticket = ticket_service.get_ticket_data(operation_id, connection)

    assert ticket.operation_number == "V-100"
    assert ticket.client_name == "Cliente histórico"
    assert ticket.total == pytest.approx(140)
    assert len(ticket.items) == 1
    assert ticket.items[0].name == "Producto histórico"
    assert ticket.items[0].quantity == pytest.approx(2)
    assert ticket.payments[0]["received"] == pytest.approx(150)


def test_get_ticket_data_rejects_open_operation(connection):
    connection.execute(
        """
        INSERT INTO financial_operations (
            operation_number, operation_type, currency_code,
            subtotal, discount, total, status, created_at
        )
        VALUES ('V-OPEN', 'VENTA', 'MXN', 100, 0, 100, 'OPEN', '2026-09-30 10:00:00')
        """
    )
    connection.commit()
    operation_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]

    with pytest.raises(ValueError, match="no existe o no está cerrada"):
        ticket_service.get_ticket_data(operation_id, connection)


def test_ticket_history_filters_exact_date_and_folio(monkeypatch, connection):
    connection.execute(
        "INSERT INTO clients (name, phone) VALUES ('Ana', '899123')"
    )
    client_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]

    rows = [
        ("V-200", "VENTA", "2026-09-30 11:00:00"),
        ("V-201", "VENTA", "2026-10-01 11:00:00"),
    ]
    for number, operation_type, closed_at in rows:
        connection.execute(
            """
            INSERT INTO financial_operations (
                operation_number, operation_type, client_id, currency_code,
                subtotal, discount, total, status, created_at, closed_at
            )
            VALUES (?, ?, ?, 'MXN', 100, 0, 100, 'CLOSED', ?, ?)
            """,
            (number, operation_type, client_id, closed_at, closed_at),
        )
    connection.commit()

    monkeypatch.setattr(ticket_history_service, "get_connection", lambda: connection)

    result = ticket_history_service.search_ticket_history(
        exact_date="2026-09-30",
        folio="V-200",
    )

    assert [row["operation_number"] for row in result] == ["V-200"]


def test_ticket_history_does_not_return_open_operations(monkeypatch, connection):
    connection.execute(
        """
        INSERT INTO financial_operations (
            operation_number, operation_type, currency_code,
            subtotal, discount, total, status, created_at
        )
        VALUES ('V-300', 'VENTA', 'MXN', 100, 0, 100, 'OPEN', '2026-09-30 12:00:00')
        """
    )
    connection.commit()

    monkeypatch.setattr(ticket_history_service, "get_connection", lambda: connection)

    assert ticket_history_service.search_ticket_history(folio="V-300") == []

def test_repair_ticket_shows_labor_warranty_and_customer_piece_disclaimer(monkeypatch):
    ticket = ticket_service.TicketData(
        operation_id=7,
        operation_number="R-007",
        operation_type="REPARACION",
        created_at="2026-10-17 10:00:00",
        closed_at="2026-10-17 10:30:00",
        client_name="Cliente",
        client_phone="899",
        currency_code="MXN",
        subtotal=500,
        discount=0,
        total=500,
        payments=[],
        items=[
            ticket_service.TicketItem(
                name="Reparación",
                quantity=1,
                unit_price=500,
                line_total=500,
            )
        ],
        service_order_folio="R-007",
        device_description="Motorola G",
        customer_provided_piece=True,
        labor_warranty_days=30,
    )
    monkeypatch.setattr(
        ticket_service,
        "get_setting",
        lambda key, default="": default,
    )

    html = ticket_service.render_ticket_html(
        ticket,
        width_mm=58,
        footer_text="",
    )

    assert "GARANTÍA DE MANO DE OBRA: 30 días" in html
    assert "PIEZA PROPORCIONADA POR EL CLIENTE" in html
    assert "defectos de fábrica" in html
    assert "únicamente la mano de obra" in html

