import sqlite3
from pathlib import Path

import pytest

from app.models.cash_movement import CashMovement
from app.models.financial_operation import FinancialOperation
from app.models.financial_payment import FinancialPayment
from app.services import financial_service


MIGRATION = Path(__file__).resolve().parents[1] / "migrations" / "011_financial_core.sql"


@pytest.fixture
def connection():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(
        """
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
            id INTEGER PRIMARY KEY AUTOINCREMENT
        );
        INSERT INTO users (username, password_hash, role) VALUES ('test', 'x', 'ADMIN');
        INSERT INTO clients (name) VALUES ('Cliente prueba');
        INSERT INTO service_orders DEFAULT VALUES;
        """
    )
    conn.executescript(MIGRATION.read_text(encoding="utf-8"))
    yield conn
    conn.close()


def make_operation() -> FinancialOperation:
    return FinancialOperation(
        operation_type="REPARACION",
        service_order_id=1,
        client_id=1,
        subtotal=2000,
        discount=0,
        total=2000,
        created_by=1,
    )


def test_create_operation_generates_unique_number(connection):
    first = financial_service.create_operation(make_operation(), connection)
    second = financial_service.create_operation(make_operation(), connection)

    assert first.id is not None
    assert second.id is not None
    assert first.operation_number.startswith("REPARA-")
    assert first.operation_number != second.operation_number


def test_operation_accepts_multiple_payments_and_cash_movement(connection):
    operation = financial_service.create_operation(make_operation(), connection)

    cash = financial_service.add_payment(
        FinancialPayment(
            financial_operation_id=operation.id,
            payment_method="EFECTIVO",
            received_amount=1000,
            applied_amount=1000,
        ),
        connection,
    )
    card = financial_service.add_payment(
        FinancialPayment(
            financial_operation_id=operation.id,
            payment_method="TARJETA",
            received_amount=1000,
            applied_amount=1000,
        ),
        connection,
    )
    movement = financial_service.create_cash_movement(
        CashMovement(
            financial_operation_id=operation.id,
            movement_type="INGRESO",
            payment_method="EFECTIVO",
            amount=1000,
            created_by=1,
        ),
        connection,
    )

    payments = financial_service.get_operation_payments(operation.id, connection)

    assert cash.id is not None
    assert card.id is not None
    assert len(payments) == 2
    assert sum(payment.applied_amount for payment in payments) == pytest.approx(2000)
    assert movement.amount == pytest.approx(1000)


def test_shared_transaction_can_rollback_entire_financial_operation(connection):
    connection.execute("BEGIN")
    operation = financial_service.create_operation(make_operation(), connection)
    financial_service.add_payment(
        FinancialPayment(
            financial_operation_id=operation.id,
            payment_method="EFECTIVO",
            received_amount=2000,
            applied_amount=2000,
        ),
        connection,
    )
    financial_service.create_cash_movement(
        CashMovement(
            financial_operation_id=operation.id,
            movement_type="INGRESO",
            payment_method="EFECTIVO",
            amount=2000,
            created_by=1,
        ),
        connection,
    )

    connection.rollback()

    assert connection.execute("SELECT COUNT(*) FROM financial_operations").fetchone()[0] == 0
    assert connection.execute("SELECT COUNT(*) FROM financial_payments").fetchone()[0] == 0
    assert connection.execute("SELECT COUNT(*) FROM cash_movements").fetchone()[0] == 0


def test_invalid_payment_is_rejected_without_persisting(connection):
    operation = financial_service.create_operation(make_operation(), connection)

    with pytest.raises(ValueError):
        financial_service.add_payment(
            FinancialPayment(
                financial_operation_id=operation.id,
                payment_method="EFECTIVO",
                received_amount=-1,
                applied_amount=0,
            ),
            connection,
        )

    assert financial_service.get_operation_payments(operation.id, connection) == []
