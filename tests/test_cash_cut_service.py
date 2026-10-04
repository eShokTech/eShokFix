import sqlite3
from pathlib import Path

from app.services import cash_cut_service


ROOT = Path(__file__).resolve().parents[1]


def connection():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password_hash TEXT,
        role TEXT DEFAULT 'ADMIN',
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
        failure_description TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL,
        price REAL DEFAULT 0,
        currency_code TEXT DEFAULT 'MXN',
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.executescript(
        (ROOT / "migrations" / "011_financial_core.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "026_inventory_repair_parts.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "035_normal_pos_products.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "041_financial_reversals.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "027_repair_technical_operation.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "029_cash_cuts.sql").read_text(encoding="utf-8")
    )
    conn.executescript(
        (ROOT / "migrations" / "046_cash_cut_closure_totals.sql").read_text(encoding="utf-8")
    )
    conn.execute("INSERT INTO users (username, password_hash) VALUES ('admin', 'x')")
    conn.commit()
    return conn


def test_cut_captures_unassigned_movements_and_pending_technical():
    conn = connection()
    try:
        conn.execute(
            """
            INSERT INTO service_orders
                (folio, failure_description, status, price, currency_code)
            VALUES ('ORD-1', 'Pantalla', 'ENTREGADO', 700, 'MXN')
            """
        )
        order_id = conn.execute("SELECT id FROM service_orders WHERE folio='ORD-1'").fetchone()[0]
        conn.execute(
            """
            INSERT INTO financial_operations
                (operation_number, operation_type, service_order_id, currency_code,
                 subtotal, total, total_paid, status, created_by, closed_by)
            VALUES ('OP-00001', 'REPARACION', ?, 'MXN', 700, 700, 700, 'CLOSED', 1, 1)
            """,
            (order_id,),
        )
        conn.execute(
            """
            INSERT INTO cash_movements
                (movement_type, payment_method, currency_code, amount, created_by)
            VALUES ('INGRESO', 'EFECTIVO', 'MXN', 700, 1)
            """
        )
        conn.commit()

        cut = cash_cut_service.create_cash_cut(created_by=1, connection=conn)

        assert cut["summary"] == [{
            "movement_type": "INGRESO",
            "payment_method": "EFECTIVO",
            "currency_code": "MXN",
            "amount": 700,
        }]
        assert cut["pending_technical"][0]["folio"] == "ORD-1"
    finally:
        conn.close()


def test_second_cut_does_not_recount_previous_movements():
    conn = connection()
    try:
        conn.execute(
            """
            INSERT INTO cash_movements
                (movement_type, payment_method, currency_code, amount, created_by)
            VALUES ('INGRESO', 'EFECTIVO', 'MXN', 500, 1)
            """
        )
        conn.commit()
        first = cash_cut_service.create_cash_cut(created_by=1, connection=conn)

        conn.execute(
            """
            INSERT INTO cash_movements
                (movement_type, payment_method, currency_code, amount, created_by)
            VALUES ('INGRESO', 'EFECTIVO', 'MXN', 300, 1)
            """
        )
        conn.commit()
        second = cash_cut_service.create_cash_cut(created_by=1, connection=conn)

        assert first["summary"][0]["amount"] == 500
        assert second["summary"][0]["amount"] == 300
    finally:
        conn.close()


def test_cut_persists_expected_counted_and_difference():
    conn = connection()
    try:
        conn.execute(
            """
            INSERT INTO cash_movements
                (movement_type, payment_method, currency_code, amount, reference, created_by)
            VALUES ('INGRESO', 'EFECTIVO', 'MXN', 1000, 'Fondo inicial', 1)
            """
        )
        conn.execute(
            """
            INSERT INTO cash_movements
                (movement_type, payment_method, currency_code, amount, reference, created_by)
            VALUES ('SALIDA', 'EFECTIVO', 'MXN', 100, 'Compra', 1)
            """
        )
        conn.commit()

        cut = cash_cut_service.create_cash_cut(
            created_by=1,
            counted_cash=850,
            connection=conn,
        )

        assert cut["opening_cash"] == 0
        assert cut["expected_cash"] == 900
        assert cut["counted_cash"] == 850
        assert cut["cash_difference"] == -50
        assert cut["cash"]["difference"] == -50
    finally:
        conn.close()


def test_manual_cash_movement_is_captured_only_in_next_cut():
    conn = connection()
    try:
        first = cash_cut_service.create_cash_cut(
            created_by=1,
            counted_cash=500,
            connection=conn,
        )
        assert first["summary"] == []

        cash_cut_service.register_cash_movement(
            "INGRESO",
            200,
            "Fondo adicional",
            created_by=1,
            connection=conn,
        )
        conn.commit()

        second = cash_cut_service.create_cash_cut(
            created_by=1,
            counted_cash=700,
            connection=conn,
        )

        assert len(second["movements"]) == 1
        assert second["movements"][0]["reference"] == "Fondo adicional"
        assert second["cash"]["opening_cash"] == 500
        assert second["cash"]["expected_cash"] == 700
    finally:
        conn.close()
