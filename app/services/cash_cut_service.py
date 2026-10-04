from datetime import datetime

from app.database.database import get_connection


CUT_MANUAL = "MANUAL"
CUT_DAILY = "DAILY"
CUT_WEEKLY = "WEEKLY"


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _money(value):
    return round(float(value or 0), 2)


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
            SELECT id, cut_type, started_at, ended_at, created_by, notes, created_at,
                   opening_cash, expected_cash, counted_cash, cash_difference,
                   cash_currency_code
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
            "opening_cash": _money(row[7]),
            "expected_cash": _money(row[8]),
            "counted_cash": None if row[9] is None else _money(row[9]),
            "cash_difference": None if row[10] is None else _money(row[10]),
            "cash_currency_code": row[11] or "MXN",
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
    """Resumen técnico neto de las reparaciones incluidas en un corte."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        rows = connection.execute(
            f"""
            SELECT
                so.id,
                so.folio,
                fo.total,
                fo.currency_code,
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
                ), 0) AS parts_cost,
                CASE
                    WHEN rev.id IN (
                        SELECT DISTINCT cm2.financial_operation_id
                        FROM cash_cut_movements AS ccm2
                        JOIN cash_movements AS cm2
                          ON cm2.id = ccm2.cash_movement_id
                        WHERE ccm2.cut_id = ?
                          AND cm2.financial_operation_id IS NOT NULL
                    )
                    THEN -1
                    ELSE 1
                END AS result_sign
            FROM financial_operations AS fo
            LEFT JOIN financial_operation_reversals AS fr
              ON fr.original_operation_id = fo.id
            LEFT JOIN financial_operations AS rev
              ON rev.id = fr.reversal_operation_id
            JOIN service_orders AS so
              ON so.id = fo.service_order_id
            JOIN repair_technical_operations AS rto
              ON rto.service_order_id = so.id
             AND rto.status = 'CLOSED'
            WHERE fo.status = 'CLOSED'
              AND UPPER(COALESCE(fo.operation_type, '')) = 'REPARACION'
              AND (
                  fo.id IN (
                      SELECT DISTINCT cm.financial_operation_id
                      FROM cash_cut_movements AS ccm
                      JOIN cash_movements AS cm
                        ON cm.id = ccm.cash_movement_id
                      WHERE ccm.cut_id = ?
                        AND cm.financial_operation_id IS NOT NULL
                  )
                  OR rev.id IN (
                      SELECT DISTINCT cm3.financial_operation_id
                      FROM cash_cut_movements AS ccm3
                      JOIN cash_movements AS cm3
                        ON cm3.id = ccm3.cash_movement_id
                      WHERE ccm3.cut_id = ?
                        AND cm3.financial_operation_id IS NOT NULL
                  )
              )
            GROUP BY so.id, so.folio, fo.id, fo.total, fo.currency_code,
                     rto.id, rto.direct_cost_total, rto.result_amount, rev.id
            ORDER BY so.id
            """,
            (cut_id, cut_id, cut_id),
        ).fetchall()
        return [
            {
                "service_order_id": row[0],
                "folio": row[1],
                "sale": _money(row[2]) * row[9],
                "currency_code": row[3] or "MXN",
                "direct_cost": _money(row[4]) * row[9],
                "result": _money(row[5]) * row[9],
                "labor": _money(row[6]) * row[9],
                "other_costs": _money(row[7]) * row[9],
                "parts_cost": _money(row[8]) * row[9],
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()




def get_cut_normal_pos_totals(cut_id, connection=None):
    """Ventas y costo histórico de productos del POS Normal, netos de reversos."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            f"""
            SELECT
                COALESCE(SUM(
                    CASE
                        WHEN rev.id IN (
                            SELECT DISTINCT cm2.financial_operation_id
                            FROM cash_cut_movements AS ccm2
                            JOIN cash_movements AS cm2
                              ON cm2.id = ccm2.cash_movement_id
                            WHERE ccm2.cut_id = ?
                              AND cm2.financial_operation_id IS NOT NULL
                        )
                        THEN -nsi.line_total
                        ELSE nsi.line_total
                    END
                ), 0),
                COALESCE(SUM(
                    CASE
                        WHEN rev.id IN (
                            SELECT DISTINCT cm3.financial_operation_id
                            FROM cash_cut_movements AS ccm3
                            JOIN cash_movements AS cm3
                              ON cm3.id = ccm3.cash_movement_id
                            WHERE ccm3.cut_id = ?
                              AND cm3.financial_operation_id IS NOT NULL
                        )
                        THEN -(nsi.quantity * nsi.unit_cost)
                        ELSE nsi.quantity * nsi.unit_cost
                    END
                ), 0)
            FROM normal_sale_items AS nsi
            JOIN financial_operations AS fo
              ON fo.id = nsi.financial_operation_id
            LEFT JOIN financial_operation_reversals AS fr
              ON fr.original_operation_id = fo.id
            LEFT JOIN financial_operations AS rev
              ON rev.id = fr.reversal_operation_id
            WHERE fo.status = 'CLOSED'
              AND UPPER(COALESCE(fo.operation_type, '')) = 'VENTA'
              AND (
                  fo.id IN (
                      SELECT DISTINCT cm.financial_operation_id
                      FROM cash_cut_movements AS ccm
                      JOIN cash_movements AS cm
                        ON cm.id = ccm.cash_movement_id
                      WHERE ccm.cut_id = ?
                        AND cm.financial_operation_id IS NOT NULL
                  )
                  OR rev.id IN (
                      SELECT DISTINCT cm4.financial_operation_id
                      FROM cash_cut_movements AS ccm4
                      JOIN cash_movements AS cm4
                        ON cm4.id = ccm4.cash_movement_id
                      WHERE ccm4.cut_id = ?
                        AND cm4.financial_operation_id IS NOT NULL
                  )
              )
            """,
            (cut_id, cut_id, cut_id, cut_id),
        ).fetchone()
        sales = _money(row[0])
        cost = _money(row[1])
        return {
            "sales": sales,
            "cost": cost,
            "result": _money(sales - cost),
        }
    finally:
        if owns:
            connection.close()




def get_cut_repair_totals(cut_id, connection=None):
    """Totales de mano de obra, piezas, otros costos y resultado."""
    items = get_cut_technical_summary(cut_id, connection)
    return {
        "sale": _money(sum(item["sale"] for item in items)),
        "labor": _money(sum(item["labor"] for item in items)),
        "parts_cost": _money(sum(item["parts_cost"] for item in items)),
        "other_costs": _money(sum(item["other_costs"] for item in items)),
        "direct_cost": _money(
            sum(item["parts_cost"] + item["other_costs"] for item in items)
        ),
        "result": _money(sum(item["result"] for item in items)),
    }


def get_cut_history(limit=20, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT id, cut_type, started_at, ended_at, created_by,
                   expected_cash, counted_cash, cash_difference,
                   cash_currency_code
            FROM cash_cuts
            ORDER BY id DESC
            LIMIT ?
            """,
            (max(int(limit), 1),),
        ).fetchall()
        return [
            {
                "id": row[0],
                "cut_type": row[1],
                "started_at": row[2],
                "ended_at": row[3],
                "created_by": row[4],
                "expected_cash": _money(row[5]),
                "counted_cash": None if row[6] is None else _money(row[6]),
                "difference": None if row[7] is None else _money(row[7]),
                "currency_code": row[8] or "MXN",
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_open_cash_preview(connection=None):
    """Calcula el efectivo esperado del próximo corte sin cerrar nada."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        previous = get_last_cut(connection)
        opening_cash = (
            previous["counted_cash"]
            if previous and previous["counted_cash"] is not None
            else 0.0
        )
        rows = connection.execute(
            """
            SELECT movement_type, payment_method, currency_code, amount
            FROM cash_movements
            WHERE id NOT IN (
                SELECT cash_movement_id
                FROM cash_cut_movements
            )
            """
        ).fetchall()
        cash_in = sum(
            float(row[3] or 0)
            for row in rows
            if (row[0] or "").upper() == "INGRESO"
            and (row[1] or "").upper() == "EFECTIVO"
            and (row[2] or "MXN").upper() == "MXN"
        )
        cash_out = sum(
            float(row[3] or 0)
            for row in rows
            if (row[0] or "").upper() == "SALIDA"
            and (row[1] or "").upper() == "EFECTIVO"
            and (row[2] or "MXN").upper() == "MXN"
        )
        return {
            "currency_code": "MXN",
            "opening_cash": _money(opening_cash),
            "cash_in": _money(cash_in),
            "cash_out": _money(cash_out),
            "expected_cash": _money(opening_cash + cash_in - cash_out),
        }
    finally:
        if owns:
            connection.close()


def register_cash_movement(
    movement_type,
    amount,
    reference="",
    created_by=None,
    currency_code="MXN",
    connection=None,
):
    """Registra una entrada/salida manual de efectivo para el siguiente corte."""
    movement_type = (movement_type or "").strip().upper()
    if movement_type not in {"INGRESO", "SALIDA"}:
        raise ValueError("El movimiento debe ser INGRESO o SALIDA.")
    amount = _money(amount)
    if amount <= 0:
        raise ValueError("El monto debe ser mayor que cero.")
    reference = (reference or "").strip()
    if not reference:
        raise ValueError("La descripción del movimiento es obligatoria.")

    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        from app.models.cash_movement import CashMovement

        cursor = connection.execute(
            """
            INSERT INTO cash_movements (
                financial_operation_id, movement_type, payment_method,
                currency_code, amount, reference, created_by
            ) VALUES (NULL, ?, 'EFECTIVO', ?, ?, ?, ?)
            """,
            (movement_type, (currency_code or "MXN").strip().upper(),
             amount, reference, created_by),
        )
        if owns:
            connection.commit()
        return cursor.lastrowid
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()



def _operation_cut_subquery():
    return """
        SELECT DISTINCT cm.financial_operation_id
        FROM cash_cut_movements AS ccm
        JOIN cash_movements AS cm
          ON cm.id = ccm.cash_movement_id
        WHERE ccm.cut_id = ?
          AND cm.financial_operation_id IS NOT NULL
    """


def get_cut_sales_by_payment(cut_id, connection=None):
    """Ventas netas del corte, desglosadas por forma de pago."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        rows = connection.execute(
            f"""
            SELECT fp.payment_method, fp.currency_code,
                   ROUND(SUM(
                       CASE
                           WHEN UPPER(COALESCE(fo.operation_type, '')) IN
                                ('REVERSAL', 'DEVOLUCION')
                           THEN -fp.applied_amount
                           ELSE fp.applied_amount
                       END
                   ), 2)
            FROM financial_payments AS fp
            JOIN financial_operations AS fo
              ON fo.id = fp.financial_operation_id
            WHERE fo.status = 'CLOSED'
              AND fp.financial_operation_id IN ({_operation_cut_subquery()})
            GROUP BY fp.payment_method, fp.currency_code
            ORDER BY fp.currency_code, fp.payment_method
            """,
            (cut_id,),
        ).fetchall()
        return [
            {
                "payment_method": row[0] or "OTRO",
                "currency_code": row[1] or "MXN",
                "amount": _money(row[2]),
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_cut_sales_totals(cut_id, connection=None):
    """Resumen comercial neto del corte, separado de la caja física."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            f"""
            SELECT
                COALESCE(SUM(
                    CASE
                        WHEN UPPER(COALESCE(fo.operation_type, '')) IN
                             ('VENTA', 'REPARACION')
                        THEN fo.total
                        WHEN UPPER(COALESCE(fo.operation_type, '')) IN
                             ('REVERSAL', 'DEVOLUCION')
                        THEN -fo.total
                        ELSE 0
                    END
                ), 0),
                COALESCE(SUM(
                    CASE
                        WHEN UPPER(COALESCE(fo.operation_type, '')) = 'REPARACION'
                        THEN fo.total
                        WHEN UPPER(COALESCE(fo.operation_type, '')) = 'REVERSAL'
                             AND UPPER(COALESCE(original.operation_type, '')) = 'REPARACION'
                        THEN -fo.total
                        ELSE 0
                    END
                ), 0),
                COALESCE(SUM(
                    CASE
                        WHEN UPPER(COALESCE(fo.operation_type, '')) = 'VENTA'
                        THEN fo.total
                        WHEN UPPER(COALESCE(fo.operation_type, '')) = 'REVERSAL'
                             AND UPPER(COALESCE(original.operation_type, '')) = 'VENTA'
                        THEN -fo.total
                        ELSE 0
                    END
                ), 0)
            FROM financial_operations AS fo
            LEFT JOIN financial_operation_reversals AS fr
              ON fr.reversal_operation_id = fo.id
            LEFT JOIN financial_operations AS original
              ON original.id = fr.original_operation_id
            WHERE fo.status = 'CLOSED'
              AND fo.id IN ({_operation_cut_subquery()})
            """,
            (cut_id,),
        ).fetchone()
        return {
            "sales_total": _money(row[0]),
            "repair_sales": _money(row[1]),
            "normal_sales": _money(row[2]),
        }
    finally:
        if owns:
            connection.close()


def get_cut_cash_breakdown(cut_id, connection=None):
    """Efectivo físico: fondo, ingresos, salidas, esperado y diferencia."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        cut = connection.execute(
            """
            SELECT opening_cash, expected_cash, counted_cash,
                   cash_difference, cash_currency_code
            FROM cash_cuts
            WHERE id = ?
            """,
            (cut_id,),
        ).fetchone()
        if cut is None:
            return None

        row = connection.execute(
            """
            SELECT
                COALESCE(SUM(
                    CASE WHEN UPPER(COALESCE(cm.movement_type, '')) = 'INGRESO'
                         AND UPPER(COALESCE(cm.payment_method, '')) = 'EFECTIVO'
                         AND UPPER(COALESCE(cm.currency_code, 'MXN')) = 'MXN'
                         THEN cm.amount ELSE 0 END
                ), 0),
                COALESCE(SUM(
                    CASE WHEN UPPER(COALESCE(cm.movement_type, '')) = 'SALIDA'
                         AND UPPER(COALESCE(cm.payment_method, '')) = 'EFECTIVO'
                         AND UPPER(COALESCE(cm.currency_code, 'MXN')) = 'MXN'
                         THEN cm.amount ELSE 0 END
                ), 0),
                COALESCE(SUM(
                    CASE WHEN UPPER(COALESCE(cm.movement_type, '')) = 'INGRESO'
                         AND UPPER(COALESCE(cm.payment_method, '')) = 'EFECTIVO'
                         AND UPPER(COALESCE(cm.currency_code, 'MXN')) = 'MXN'
                         AND cm.financial_operation_id IS NOT NULL
                         THEN cm.amount ELSE 0 END
                ), 0),
                COALESCE(SUM(
                    CASE WHEN UPPER(COALESCE(cm.movement_type, '')) = 'SALIDA'
                         AND UPPER(COALESCE(cm.payment_method, '')) = 'EFECTIVO'
                         AND UPPER(COALESCE(cm.currency_code, 'MXN')) = 'MXN'
                         AND cm.financial_operation_id IS NOT NULL
                         THEN cm.amount ELSE 0 END
                ), 0)
            FROM cash_cut_movements AS ccm
            JOIN cash_movements AS cm
              ON cm.id = ccm.cash_movement_id
            WHERE ccm.cut_id = ?
            """,
            (cut_id,),
        ).fetchone()

        return {
            "currency_code": cut[4] or "MXN",
            "opening_cash": _money(cut[0]),
            "cash_in": _money(row[0]),
            "cash_out": _money(row[1]),
            "sales_cash_in": _money(row[2]),
            "sales_cash_out": _money(row[3]),
            "expected_cash": _money(cut[1]),
            "counted_cash": None if cut[2] is None else _money(cut[2]),
            "difference": None if cut[3] is None else _money(cut[3]),
        }
    finally:
        if owns:
            connection.close()


def get_cut_movements(cut_id, connection=None):
    """Detalle cronológico de cada movimiento monetario incluido."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT cm.id, cm.created_at, cm.movement_type, cm.payment_method,
                   cm.currency_code, cm.amount, cm.reference,
                   cm.financial_operation_id,
                   fo.operation_number, fo.operation_type
            FROM cash_cut_movements AS ccm
            JOIN cash_movements AS cm
              ON cm.id = ccm.cash_movement_id
            LEFT JOIN financial_operations AS fo
              ON fo.id = cm.financial_operation_id
            WHERE ccm.cut_id = ?
            ORDER BY cm.id ASC
            """,
            (cut_id,),
        ).fetchall()
        return [
            {
                "id": row[0],
                "created_at": row[1] or "",
                "movement_type": row[2] or "",
                "payment_method": row[3] or "",
                "currency_code": row[4] or "MXN",
                "amount": _money(row[5]),
                "reference": row[6] or "",
                "financial_operation_id": row[7],
                "operation_number": row[8] or "",
                "operation_type": row[9] or "",
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def create_cash_cut(
    cut_type=CUT_MANUAL,
    created_by=None,
    notes="",
    counted_cash=None,
    connection=None,
):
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
        opening_cash = (
            previous["counted_cash"]
            if previous and previous["counted_cash"] is not None
            else 0.0
        )

        movements = connection.execute(
            """
            SELECT id, movement_type, payment_method, currency_code, amount
            FROM cash_movements
            WHERE id NOT IN (
                SELECT cash_movement_id
                FROM cash_cut_movements
            )
            ORDER BY id
            """
        ).fetchall()

        cash_in = sum(
            float(row[4] or 0)
            for row in movements
            if (row[1] or "").upper() == "INGRESO"
            and (row[2] or "").upper() == "EFECTIVO"
            and (row[3] or "MXN").upper() == "MXN"
        )
        cash_out = sum(
            float(row[4] or 0)
            for row in movements
            if (row[1] or "").upper() == "SALIDA"
            and (row[2] or "").upper() == "EFECTIVO"
            and (row[3] or "MXN").upper() == "MXN"
        )
        expected_cash = _money(opening_cash + cash_in - cash_out)

        if counted_cash is None:
            counted = expected_cash
        else:
            counted = _money(counted_cash)
            if counted < 0:
                raise ValueError("El efectivo contado no puede ser negativo.")

        difference = _money(counted - expected_cash)

        cursor = connection.execute(
            """
            INSERT INTO cash_cuts (
                cut_type, started_at, ended_at, created_by, notes,
                opening_cash, expected_cash, counted_cash,
                cash_difference, cash_currency_code
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'MXN')
            """,
            (
                cut_type,
                started_at,
                ended_at,
                created_by,
                (notes or "").strip(),
                opening_cash,
                expected_cash,
                counted,
                difference,
            ),
        )
        cut_id = cursor.lastrowid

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
            SELECT id, cut_type, started_at, ended_at, created_by, notes, created_at,
                   opening_cash, expected_cash, counted_cash, cash_difference,
                   cash_currency_code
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
            "opening_cash": _money(row[7]),
            "expected_cash": _money(row[8]),
            "counted_cash": None if row[9] is None else _money(row[9]),
            "cash_difference": None if row[10] is None else _money(row[10]),
            "cash_currency_code": row[11] or "MXN",
            "summary": get_cut_summary(cut_id, connection),
            "technical_summary": get_cut_technical_summary(cut_id, connection),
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
            "sales_by_payment": get_cut_sales_by_payment(cut_id, connection),
            "sales_totals": get_cut_sales_totals(cut_id, connection),
            "cash": get_cut_cash_breakdown(cut_id, connection),
            "movements": get_cut_movements(cut_id, connection),
            "repair_totals": get_cut_repair_totals(cut_id, connection),
            "normal_pos_totals": get_cut_normal_pos_totals(cut_id, connection),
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
