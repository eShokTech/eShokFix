import sqlite3

from app.database.migrations import (
    _ensure_column,
    _reconcile_legacy_duplicate_columns,
)


def test_ensure_column_adds_missing_column_once():
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE service_orders (id INTEGER PRIMARY KEY)")

    assert _ensure_column(
        connection,
        "service_orders",
        "customer_provided_piece",
        "INTEGER NOT NULL DEFAULT 0",
    ) is True
    assert _ensure_column(
        connection,
        "service_orders",
        "customer_provided_piece",
        "INTEGER NOT NULL DEFAULT 0",
    ) is False

    columns = {
        row[1]: row for row in connection.execute("PRAGMA table_info(service_orders)")
    }
    assert "customer_provided_piece" in columns
    assert connection.execute(
        "SELECT customer_provided_piece FROM service_orders"
    ).fetchall() == []
    connection.close()


def test_reconciliation_is_safe_for_partial_legacy_schema():
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE service_order_warranties (id INTEGER PRIMARY KEY, "
        "labor_warranty_days INTEGER NOT NULL DEFAULT 0)"
    )
    connection.execute("CREATE TABLE service_orders (id INTEGER PRIMARY KEY)")

    _reconcile_legacy_duplicate_columns(connection)
    _reconcile_legacy_duplicate_columns(connection)

    warranty_columns = {
        row[1] for row in connection.execute(
            "PRAGMA table_info(service_order_warranties)"
        )
    }
    order_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(service_orders)")
    }
    assert "labor_warranty_days" in warranty_columns
    assert "piece_warranty_days" in warranty_columns
    assert "customer_provided_piece" in order_columns
    connection.close()


def test_reconciliation_ignores_tables_not_created_yet():
    connection = sqlite3.connect(":memory:")
    _reconcile_legacy_duplicate_columns(connection)
    assert connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall() == []
    connection.close()
