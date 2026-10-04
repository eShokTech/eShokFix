from datetime import datetime

from app.database.database import get_connection


CUT_MANUAL = "MANUAL"
CUT_DAILY = "DAILY"
CUT_WEEKLY = "WEEKLY"


def _now():
    return datetime.now().isoformat(timespec="seconds")


def get_pending_technical_repairs(connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT so.id, so.folio, so.price, so.currency_code, so.client_id,
                   so.failure_description, so.updated_at
            FROM service_orders AS so
            JOIN financial_operations AS fo
              ON fo.service_order_id = so.id
             AND fo.status = 'CLOSED'
            LEFT JOIN repair_technical_operations AS rto
                ON rto.service_order_id = so.id
               AND rto.status = 'CLOSED'
            WHERE so.status = 'ENTREGADO'
              AND rto.id IS NULL
            ORDER BY so.id ASC
            """
        ).fetchall()
        return [
            {
                "id": row[0],
                "folio": row[1],
                "price": float(row[2] or 0),
                "currency_code": row[3] or "MXN",
                "client_id": row[4],
                "failure_description": row[5] or "",
                "updated_at": row[6] or "",
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_last_cut(connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT id, cut_type, started_at, ended_at, created_by, notes, created_at
            FROM cash_cuts
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()
        if row is None:
            return None
        return {
            "id": row[0],
            "cut_type": row[1],
            "started_at": row[2],
            "ended_at": row[3],
            "created_by": row[4],
            "notes": row[5] or "",
            "created_at": row[6],
        }
    finally:
        if owns:
            connection.close()


def get_cut_summary(cut_id, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT cm.movement_type, cm.payment_method, cm.currency_code,
                   SUM(cm.amount)
            FROM cash_cut_movements AS ccm
            JOIN cash_movements AS cm
              ON cm.id = ccm.cash_movement_id
            WHERE ccm.cut_id = ?
            GROUP BY cm.movement_type, cm.payment_method, cm.currency_code
            ORDER BY cm.currency_code, cm.movement_type, cm.payment_method
            """,
            (cut_id,),
        ).fetchall()
        return [
            {
                "movement_type": row[0],
                "payment_method": row[1] or "",
                "currency_code": row[2] or "MXN",
                "amount": round(float(row[3] or 0), 2),
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_cut_technical_summary(cut_id, connection=None):
    """Resumen técnico de las reparaciones incluidas en un corte."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT DISTINCT
                so.id,
                so.folio,
                so.price,
                so.currency_code,
                rto.direct_cost_total,
                rto.result_amount,
                COALESCE((
                    SELECT SUM(rtc.amount)
                    FROM repair_technical_costs AS rtc
                    WHERE rtc.technical_operation_id = rto.id
                      AND rtc.active = 1
                      AND (
                          rtc.concept_type = 'LABOR'
                          OR LOWER(TRIM(rtc.label)) = 'mano de obra'
                      )
                ), 0) AS labor_total,
                COALESCE((
                    SELECT SUM(rtc.amount)
                    FROM repair_technical_costs AS rtc
                    WHERE rtc.technical_operation_id = rto.id
                      AND rtc.active = 1
                      AND rtc.concept_type <> 'LABOR'
                      AND LOWER(TRIM(rtc.label)) <> 'mano de obra'
                ), 0) AS other_costs,
                COALESCE((
                    SELECT SUM(rpu.quantity * rpu.unit_cost)
                    FROM repair_part_usage AS rpu
                    WHERE rpu.service_order_id = so.id
                      AND rpu.active = 1
                ), 0) AS parts_cost
            FROM cash_cut_movements AS ccm
            JOIN cash_movements AS cm
              ON cm.id = ccm.cash_movement_id
            JOIN financial_operations AS fo
              ON fo.id = cm.financial_operation_id
            JOIN service_orders AS so
              ON so.id = fo.service_order_id
            JOIN repair_technical_operations AS rto
              ON rto.service_order_id = so.id
             AND rto.status = 'CLOSED'
            WHERE ccm.cut_id = ?
              AND fo.status = 'CLOSED'
            ORDER BY so.id
            """,
            (cut_id,),
        ).fetchall()
        return [
            {
                "service_order_id": row[0],
                "folio": row[1],
                "sale": _money(row[2]),
                "currency_code": row[3] or "MXN",
                "direct_cost": _money(row[4]),
                "result": _money(row[5]),
                "labor": _money(row[6]),
                "other_costs": _money(row[7]),
                "parts_cost": _money(row[8]),
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def create_cash_cut(cut_type=CUT_MANUAL, created_by=None, notes="", connection=None):
    cut_type = (cut_type or CUT_MANUAL).strip().upper()
    if cut_type not in {CUT_MANUAL, CUT_DAILY, CUT_WEEKLY}:
        raise ValueError("El tipo de corte no es válido.")

    owns = connection is None
    if owns:
        connection = get_connection()

    try:
        ended_at = _now()
        previous = get_last_cut(connection)
        started_at = previous["ended_at"] if previous else None

        cursor = connection.execute(
            """
            INSERT INTO cash_cuts
                (cut_type, started_at, ended_at, created_by, notes)
            VALUES (?, ?, ?, ?, ?)
            """,
            (cut_type, started_at, ended_at, created_by, (notes or "").strip()),
        )
        cut_id = cursor.lastrowid

        # La relación con el corte es la fuente de verdad. Todo movimiento
        # que aún no pertenezca a un corte debe capturarse aquí. No usamos
        # timestamps para delimitar el rango porque SQLite puede registrar
        # varias operaciones dentro del mismo segundo y porque un movimiento
        # sin corte debe permanecer pendiente hasta ser asignado.
        movements = connection.execute(
            """
            SELECT id
            FROM cash_movements
            WHERE id NOT IN (
                SELECT cash_movement_id
                FROM cash_cut_movements
            )
            ORDER BY id
            """
        ).fetchall()

        connection.executemany(
            """
            INSERT INTO cash_cut_movements (cut_id, cash_movement_id)
            VALUES (?, ?)
            """,
            [(cut_id, row[0]) for row in movements],
        )

        pending = get_pending_technical_repairs(connection)
        connection.executemany(
            """
            INSERT INTO cash_cut_pending_technical (cut_id, service_order_id)
            VALUES (?, ?)
            """,
            [(cut_id, item["id"]) for item in pending],
        )

        if owns:
            connection.commit()

        return get_cash_cut(cut_id, connection)
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def get_cash_cut(cut_id, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT id, cut_type, started_at, ended_at, created_by, notes, created_at
            FROM cash_cuts
            WHERE id = ?
            """,
            (cut_id,),
        ).fetchone()
        if row is None:
            return None

        pending = connection.execute(
            """
            SELECT so.id, so.folio, so.price, so.currency_code,
                   so.client_id, so.failure_description
            FROM cash_cut_pending_technical AS cp
            JOIN service_orders AS so ON so.id = cp.service_order_id
            WHERE cp.cut_id = ?
            ORDER BY so.id
            """,
            (cut_id,),
        ).fetchall()

        return {
            "id": row[0],
            "cut_type": row[1],
            "started_at": row[2],
            "ended_at": row[3],
            "created_by": row[4],
            "notes": row[5] or "",
            "created_at": row[6],
            "summary": get_cut_summary(cut_id, connection),
            "pending_technical": [
                {
                    "id": item[0],
                    "folio": item[1],
                    "price": float(item[2] or 0),
                    "currency_code": item[3] or "MXN",
                    "client_id": item[4],
                    "failure_description": item[5] or "",
                }
                for item in pending
            ],
        }
    finally:
        if owns:
            connection.close()


def get_pending_checkout_result(service_order_id, connection=None):
    """Reconstruye el cobro cerrado para abrir POS Técnico de un pendiente."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        operation = connection.execute(
            """
            SELECT id, discount
            FROM financial_operations
            WHERE service_order_id = ?
              AND status = 'CLOSED'
            ORDER BY id DESC
            LIMIT 1
            """,
            (service_order_id,),
        ).fetchone()
        if operation is None:
            return None

        payment_rows = connection.execute(
            """
            SELECT payment_method, received_amount, currency_code,
                   exchange_rate, reference
            FROM financial_payments
            WHERE financial_operation_id = ?
            ORDER BY id
            """,
            (operation[0],),
        ).fetchall()

        from app.models.repair_pos import RepairPaymentLine

        return {
            "payment_lines": [
                RepairPaymentLine(
                    payment_method=row[0],
                    received_amount=float(row[1] or 0),
                    currency_code=row[2] or "MXN",
                    exchange_rate=float(row[3] or 1),
                    reference=row[4] or "",
                )
                for row in payment_rows
            ],
            "discount": float(operation[1] or 0),
            "print_ticket": False,
            "warranty_days_override": None,
            "warranty_applies_override": None,
        }
    finally:
        if owns:
            connection.close()
