import sqlite3
from pathlib import Path

import pytest

from app.models.repair_pos import RepairPaymentLine
from app.models.service_order import ServiceOrder
from app.services import repair_finalization_service
from app.services import repair_pos_service

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def connection(monkeypatch):
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE,
        password_hash TEXT, role TEXT DEFAULT 'ADMIN', active INTEGER DEFAULT 1,
        must_change_password INTEGER DEFAULT 0, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE clients (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, is_active INTEGER DEFAULT 1);
    CREATE TABLE service_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT, folio TEXT NOT NULL, client_id INTEGER,
        device_id INTEGER, failure_description TEXT NOT NULL, diagnosis TEXT DEFAULT '',
        technician TEXT DEFAULT '', status TEXT NOT NULL, price REAL DEFAULT 0,
        advance REAL DEFAULT 0, balance REAL DEFAULT 0, currency_code TEXT DEFAULT 'MXN',
        payment_method TEXT DEFAULT '', received_at TEXT DEFAULT '',
        estimated_delivery_at TEXT DEFAULT '', warranty_days INTEGER DEFAULT 0,
        completed_at TEXT DEFAULT '', delivered_at TEXT DEFAULT '', notes TEXT DEFAULT '',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
        customer_name TEXT DEFAULT '', customer_phone TEXT DEFAULT '',
        public_token TEXT DEFAULT '', include_qr INTEGER DEFAULT 0,
        FOREIGN KEY (client_id) REFERENCES clients(id)
    );
    CREATE TABLE service_order_status_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT, service_order_id INTEGER NOT NULL,
        status TEXT NOT NULL, changed_by INTEGER, notes TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (service_order_id) REFERENCES service_orders(id) ON DELETE CASCADE
    );
    CREATE TABLE service_order_evidence (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        service_order_id INTEGER NOT NULL,
        file_path TEXT NOT NULL,
        evidence_type TEXT DEFAULT '',
        description TEXT DEFAULT '',
        created_by INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (service_order_id) REFERENCES service_orders(id) ON DELETE CASCADE
    );
    """)
    for name in ("008_service_order_status_timestamps.sql",
                 "010_create_service_order_warranties.sql",
                 "011_financial_core.sql",
                 "015_warranty_rules.sql",
                 "021_repair_catalog.sql",
                 "022_service_order_repair_type.sql",
                 "023_final_evidence_warning.sql",
                 "026_inventory_repair_parts.sql",
                 "027_repair_technical_operation.sql",
                 "028_repair_external_piece_name.sql",
                 "032_repair_part_usage_type.sql",
                 "033_multiple_repair_items.sql",
                 "034_technical_pricing_percentage_sale.sql",
                 "038_technical_operation_active.sql",
                 "039_warranty_piece_labor.sql"):
        conn.executescript((ROOT / "migrations" / name).read_text(encoding="utf-8"))
    conn.executescript("""
    CREATE TABLE promotions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1,
        valid_from TEXT,
        valid_until TEXT,
        benefit_type TEXT NOT NULL,
        benefit_value REAL NOT NULL DEFAULT 0,
        min_purchase_amount REAL NOT NULL DEFAULT 0,
        min_completed_operations INTEGER NOT NULL DEFAULT 0,
        min_total_spend REAL NOT NULL DEFAULT 0,
        max_uses_per_client INTEGER,
        created_by INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE promotion_applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        promotion_id INTEGER NOT NULL,
        client_id INTEGER NOT NULL,
        financial_operation_id INTEGER NOT NULL,
        promotion_name TEXT NOT NULL,
        benefit_type TEXT NOT NULL,
        benefit_value REAL NOT NULL,
        discount_amount REAL NOT NULL,
        applied_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    """)
    conn.execute("INSERT INTO users (username, password_hash, role) VALUES ('admin','x','ADMIN')")
    conn.execute("INSERT INTO clients (name) VALUES ('Cliente prueba')")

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
        if row is None:
            return None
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

    monkeypatch.setattr(repair_pos_service, "get_service_order", current_order)
    monkeypatch.setattr(
        repair_pos_service,
        "get_enabled_payment_methods",
        lambda: ["EFECTIVO", "TARJETA", "TRANSFERENCIA", "OTRO"],
    )
    monkeypatch.setattr(repair_finalization_service, "get_connection", lambda: conn)
    yield conn
    conn.close()


@pytest.fixture
def order(connection):
    connection.execute("""
        INSERT INTO service_orders
        (folio, client_id, device_id, failure_description, status, price, advance, balance, currency_code)
        VALUES ('ORD-00001', 1, 1, 'Cambio de pantalla OLED', 'LISTO', 2000, 500, 1500, 'MXN')
    """)
    connection.commit()
    return 1


def test_finalize_closes_everything(connection, order):
    result = repair_finalization_service.finalize_repair(
        order, [RepairPaymentLine("EFECTIVO", 1500)], changed_by=1, connection=connection
    )
    assert result.status == "ENTREGADO"
    assert result.total == pytest.approx(2000)
    assert result.advance_recognized == pytest.approx(500)
    assert result.final_payment == pytest.approx(1500)
    assert result.warranty_days == 90
    # La conexión pertenece al llamador: el cierre no debe confirmarla.
    assert connection.in_transaction

    assert connection.execute(
        "SELECT status, balance, delivered_at FROM service_orders WHERE id=?", (order,)
    ).fetchone()[:2] == ("ENTREGADO", 0)

    assert connection.execute(
        "SELECT status, advance_recognized, final_payment, total_paid "
        "FROM financial_operations WHERE service_order_id=?", (order,)
    ).fetchone() == ("CLOSED", 500, 1500, 2000)

    assert connection.execute(
        "SELECT COUNT(*) FROM financial_payments WHERE financial_operation_id="
        "(SELECT id FROM financial_operations WHERE service_order_id=?)", (order,)
    ).fetchone()[0] == 1

    assert connection.execute(
        "SELECT COUNT(*) FROM service_order_warranties WHERE service_order_id=?", (order,)
    ).fetchone()[0] == 1
    assert connection.execute(
        "SELECT warranty_days FROM service_orders WHERE id=?", (order,)
    ).fetchone()[0] == 90
    warranty_row = connection.execute(
        "SELECT starts_at, expires_at, labor_warranty_days, piece_warranty_days "
        "FROM service_order_warranties WHERE service_order_id=?",
        (order,),
    ).fetchone()
    assert warranty_row[0]
    assert warranty_row[1]
    assert warranty_row[2] == 90
    assert warranty_row[3] == 90
    assert connection.execute(
        "SELECT final_evidence_missing FROM service_orders WHERE id=?", (order,)
    ).fetchone()[0] == 1


def test_missing_evidence_warning_is_permanent_after_later_upload(connection, order):
    repair_finalization_service.finalize_repair(
        order,
        [RepairPaymentLine("EFECTIVO", 1500)],
        changed_by=1,
        connection=connection,
    )

    connection.execute(
        """
        INSERT INTO service_order_evidence
        (service_order_id, file_path, evidence_type, description, created_by)
        VALUES (?, ?, ?, ?, ?)
        """,
        (order, "foto-tardia.jpg", "FINAL", "Agregada después", 1),
    )
    connection.commit()

    assert connection.execute(
        "SELECT final_evidence_missing FROM service_orders WHERE id=?", (order,)
    ).fetchone()[0] == 1


def test_finalize_with_existing_evidence_does_not_mark_warning(connection, order):
    connection.execute(
        """
        INSERT INTO service_order_evidence
        (service_order_id, file_path, evidence_type, description, created_by)
        VALUES (?, ?, ?, ?, ?)
        """,
        (order, "foto-final.jpg", "FINAL", "Prueba final", 1),
    )
    connection.commit()

    repair_finalization_service.finalize_repair(
        order,
        [RepairPaymentLine("EFECTIVO", 1500)],
        changed_by=1,
        connection=connection,
    )

    assert connection.execute(
        "SELECT final_evidence_missing FROM service_orders WHERE id=?", (order,)
    ).fetchone()[0] == 0


def test_finalize_rejects_partial_payment(connection, order):
    with pytest.raises(ValueError, match="completamente pagada"):
        repair_finalization_service.finalize_repair(
            order,
            [RepairPaymentLine("TARJETA", 700, reference="REF-PARCIAL")],
            changed_by=1,
            connection=connection,
        )

    assert connection.execute(
        "SELECT status, balance FROM service_orders WHERE id=?", (order,)
    ).fetchone() == ("LISTO", 1500)
    assert connection.in_transaction


def test_finalize_multiple_payments_and_change(connection, order):
    result = repair_finalization_service.finalize_repair(
        order,
        [RepairPaymentLine("EFECTIVO", 1000), RepairPaymentLine("TARJETA", 500, reference="REF-TARJETA")],
        changed_by=1, print_ticket=False, connection=connection
    )
    assert result.final_payment == pytest.approx(1500)
    assert result.total_received == pytest.approx(1500)
    assert result.total_change == pytest.approx(0)
    assert result.print_ticket is False

    op_id = connection.execute(
        "SELECT id FROM financial_operations WHERE service_order_id=?", (order,)
    ).fetchone()[0]
    assert connection.execute(
        "SELECT COUNT(*) FROM financial_payments WHERE financial_operation_id=?", (op_id,)
    ).fetchone()[0] == 2
    assert connection.execute(
        "SELECT movement_type, amount FROM cash_movements "
        "WHERE financial_operation_id=? ORDER BY id", (op_id,)
    ).fetchall() == [("INGRESO", 1000), ("INGRESO", 500)]


def test_advance_can_cover_entire_repair_without_new_payment(connection, order):
    connection.execute(
        "UPDATE service_orders SET price=500, advance=500, balance=0 WHERE id=?", (order,)
    )
    connection.commit()
    result = repair_finalization_service.finalize_repair(order, changed_by=1, connection=connection)
    assert result.final_payment == 0
    assert result.total_received == 0
    assert connection.execute(
        "SELECT COUNT(*) FROM financial_payments"
    ).fetchone()[0] == 0


def test_no_warranty_rule_creates_no_official_warranty(connection, order):
    connection.execute(
        "UPDATE service_orders SET failure_description='Diagnóstico general', "
        "price=500, advance=0, balance=500 WHERE id=?", (order,)
    )
    connection.commit()
    repair_finalization_service.finalize_repair(
        order, [RepairPaymentLine("TRANSFERENCIA", 500, reference="REF-TRANSFERENCIA")], changed_by=1, connection=connection
    )
    assert connection.execute(
        "SELECT COUNT(*) FROM service_order_warranties WHERE service_order_id=?", (order,)
    ).fetchone()[0] == 0
    assert connection.execute(
        "SELECT status FROM service_orders WHERE id=?", (order,)
    ).fetchone()[0] == "ENTREGADO"


def test_failed_warranty_rolls_back_entire_close(connection, order, monkeypatch):
    # Simula trabajo pendiente del llamador que el servicio no debe confirmar
    # ni descartar al gestionar su propio cierre.
    connection.execute(
        "UPDATE service_orders SET notes = ? WHERE id = ?",
        ("cambio pendiente del llamador", order),
    )

    def fail(*args, **kwargs):
        raise RuntimeError("fallo controlado")
    monkeypatch.setattr(repair_finalization_service, "apply_final_warranty", fail)

    with pytest.raises(RuntimeError, match="fallo controlado"):
        repair_finalization_service.finalize_repair(
            order, [RepairPaymentLine("EFECTIVO", 1500)], changed_by=1, connection=connection
        )

    assert connection.execute(
        "SELECT status, balance FROM service_orders WHERE id=?", (order,)
    ).fetchone() == ("LISTO", 1500)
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
        "SELECT COUNT(*) FROM service_order_warranties"
    ).fetchone()[0] == 0
    # El rollback del savepoint no debe borrar el cambio previo del llamador.
    assert connection.execute(
        "SELECT notes FROM service_orders WHERE id=?", (order,)
    ).fetchone()[0] == "cambio pendiente del llamador"
    assert connection.in_transaction


def test_finalize_leaves_inventory_for_pos_tecnico(connection, order):
    connection.execute("INSERT INTO inventory_items (name, stock, minimum_stock) VALUES ('Pantalla OLED', 2, 0)")
    item_id = connection.execute("SELECT id FROM inventory_items WHERE name='Pantalla OLED'").fetchone()[0]
    connection.commit()

    result = repair_finalization_service.finalize_repair(
        order,
        [RepairPaymentLine("EFECTIVO", 1500)],
        changed_by=1,
        piece_source="INVENTORY",
        inventory_item_id=item_id,
        connection=connection,
    )

    assert result.status == "ENTREGADO"
    assert connection.execute("SELECT stock FROM inventory_items WHERE id=?", (item_id,)).fetchone()[0] == pytest.approx(2)
    assert connection.execute(
        "SELECT COUNT(*) FROM repair_part_usage WHERE service_order_id=?", (order,)
    ).fetchone()[0] == 0

def test_external_piece_is_recorded_only_in_pos_tecnico(connection, order):
    result = repair_finalization_service.finalize_repair(
        order,
        [RepairPaymentLine("EFECTIVO", 1500)],
        changed_by=1,
        piece_source="EXTERNAL",
        connection=connection,
    )

    assert result.status == "ENTREGADO"
    assert connection.execute(
        "SELECT COUNT(*) FROM repair_part_usage WHERE service_order_id=?", (order,)
    ).fetchone()[0] == 0

def test_inventory_failure_belongs_to_technical_close(connection, order):
    connection.execute("INSERT INTO inventory_items (name, stock) VALUES ('Sin existencia', 0)")
    item_id = connection.execute("SELECT id FROM inventory_items WHERE name='Sin existencia'").fetchone()[0]
    connection.commit()

    result = repair_finalization_service.finalize_repair(
        order,
        [RepairPaymentLine("EFECTIVO", 1500)],
        changed_by=1,
        connection=connection,
    )
    assert result.status == "ENTREGADO"

    from app.services import repair_technical_service

    with pytest.raises(ValueError, match="existencia"):
        repair_technical_service.save_technical_operation(
            order,
            created_by=1,
            close=True,
            part_usages=[{
                "source_type": "INVENTORY",
                "inventory_item_id": item_id,
                "quantity": 1,
                "piece_name": "Sin existencia",
                "unit_cost": 100,
            }],
            connection=connection,
        )

    assert connection.execute("SELECT status, balance FROM service_orders WHERE id=?", (order,)).fetchone() == ("ENTREGADO", 0)
    assert connection.execute("SELECT COUNT(*) FROM financial_operations").fetchone()[0] == 1
    assert connection.execute("SELECT stock FROM inventory_items WHERE id=?", (item_id,)).fetchone()[0] == pytest.approx(0)

def test_finalize_applies_and_records_eligible_promotion(connection, order):
    from app.models.promotion import Promotion
    from app.services import promotion_service

    promotion = Promotion(
        name="Cliente frecuente 10%",
        benefit_type="PERCENTAGE",
        benefit_value=10,
        min_purchase_amount=1000,
    )
    cursor = connection.execute(
        """
        INSERT INTO promotions (
            name, description, active, valid_from, valid_until,
            benefit_type, benefit_value, min_purchase_amount,
            min_completed_operations, min_total_spend,
            max_uses_per_client, created_by
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            promotion.name,
            promotion.description,
            int(promotion.active),
            promotion.valid_from,
            promotion.valid_until,
            promotion.benefit_type,
            promotion.benefit_value,
            promotion.min_purchase_amount,
            promotion.min_completed_operations,
            promotion.min_total_spend,
            promotion.max_uses_per_client,
            promotion.created_by,
        ),
    )
    promotion_id = cursor.lastrowid

    result = repair_finalization_service.finalize_repair(
        order,
        [RepairPaymentLine("EFECTIVO", 1350)],
        discount=200,
        promotion_id=promotion_id,
        changed_by=1,
        connection=connection,
    )

    assert result.total == pytest.approx(1800)
    row = connection.execute(
        """
        SELECT promotion_id, client_id, financial_operation_id,
               promotion_name, benefit_type, benefit_value, discount_amount
        FROM promotion_applications
        WHERE financial_operation_id = ?
        """,
        (result.financial_operation_id,),
    ).fetchone()
    assert row == (
        promotion_id, 1, result.financial_operation_id,
        "Cliente frecuente 10%", "PERCENTAGE", 10, 200,
    )


def test_finalize_rejects_manual_discount_without_promotion(connection, order):
    with pytest.raises(ValueError, match="promoción elegible"):
        repair_finalization_service.finalize_repair(
            order,
            [RepairPaymentLine("EFECTIVO", 1300)],
            discount=200,
            changed_by=1,
            connection=connection,
        )


def test_commercial_close_leaves_technical_operation_pending(connection, order):
    result = repair_finalization_service.finalize_repair(
        order,
        [RepairPaymentLine("EFECTIVO", 1500)],
        changed_by=1,
        connection=connection,
    )
    assert result.technical_pending is True
    assert connection.execute(
        "SELECT status FROM repair_technical_operations WHERE service_order_id=?", (order,)
    ).fetchone() is None

    from app.services.cash_cut_service import get_pending_technical_repairs
    pending = get_pending_technical_repairs(connection)
    assert [item["id"] for item in pending] == [order]

    from app.services.repair_technical_service import save_technical_operation
    save_technical_operation(
        order,
        created_by=1,
        close=True,
        part_usages=[],
        connection=connection,
    )
    assert get_pending_technical_repairs(connection) == []
