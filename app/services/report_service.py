from app.database.database import get_connection


OPERATION_TYPES = ("VENTA", "REPARACION")


def _date_clause(date_from=None, date_to=None, column="closed_at"):
    clauses = [f"fo.status = 'CLOSED'"]
    params = []
    if date_from:
        clauses.append(f"{column} >= ?")
        params.append(str(date_from)[:10] + "T00:00:00")
    if date_to:
        clauses.append(f"{column} <= ?")
        params.append(str(date_to)[:10] + "T23:59:59")
    return " AND ".join(clauses), params


def _operation_type_clause(operation_type):
    value = (operation_type or "").strip().upper()
    if value not in OPERATION_TYPES:
        return "", []
    return " AND fo.operation_type = ?", [value]


def get_report_summary(date_from=None, date_to=None, operation_type=None, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        where, params = _date_clause(date_from, date_to)
        type_clause, type_params = _operation_type_clause(operation_type)
        row = connection.execute(
            f"""
            SELECT
                COUNT(*),
                COALESCE(SUM(subtotal), 0),
                COALESCE(SUM(discount), 0),
                COALESCE(SUM(total), 0),
                COUNT(DISTINCT client_id)
            FROM financial_operations fo
            WHERE {where}{type_clause}
            """,
            params + type_params,
        ).fetchone()
        return {
            "operations": int(row[0] or 0),
            "subtotal": float(row[1] or 0),
            "discount": float(row[2] or 0),
            "sales": float(row[3] or 0),
            "clients": int(row[4] or 0),
        }
    finally:
        if owns:
            connection.close()


def get_sales_by_type(date_from=None, date_to=None, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        where, params = _date_clause(date_from, date_to)
        rows = connection.execute(
            f"""
            SELECT operation_type, COUNT(*), COALESCE(SUM(total), 0)
            FROM financial_operations fo
            WHERE {where}
              AND operation_type IN ('VENTA', 'REPARACION')
            GROUP BY operation_type
            ORDER BY operation_type
            """,
            params,
        ).fetchall()
        return [
            {"operation_type": row[0], "operations": int(row[1]), "sales": float(row[2] or 0)}
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_payment_summary(date_from=None, date_to=None, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        where, params = _date_clause(date_from, date_to)
        rows = connection.execute(
            f"""
            SELECT fp.payment_method, fp.currency_code,
                   COUNT(*), COALESCE(SUM(fp.received_amount), 0),
                   COALESCE(SUM(fp.applied_amount), 0)
            FROM financial_payments fp
            JOIN financial_operations fo ON fo.id = fp.financial_operation_id
            WHERE {where}
            GROUP BY fp.payment_method, fp.currency_code
            ORDER BY fp.currency_code, fp.payment_method
            """,
            params,
        ).fetchall()
        return [
            {
                "payment_method": row[0] or "",
                "currency_code": row[1] or "MXN",
                "payments": int(row[2]),
                "received": float(row[3] or 0),
                "applied": float(row[4] or 0),
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_repair_profitability(date_from=None, date_to=None, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        where, params = _date_clause(date_from, date_to)
        rows = connection.execute(
            f"""
            SELECT fo.operation_number, fo.closed_at, fo.currency_code,
                   COALESCE(c.name, 'Cliente ocasional') AS client_name,
                   rto.direct_cost_total,
                   rto.result_amount,
                   COALESCE(u.username, 'Sin técnico') AS technician,
                   fo.total
            FROM financial_operations fo
            LEFT JOIN clients c ON c.id = fo.client_id
            LEFT JOIN repair_technical_operations rto
              ON rto.service_order_id = fo.service_order_id
             AND rto.status = 'CLOSED'
            LEFT JOIN users u ON u.id = rto.technician_user_id
            WHERE {where}
              AND fo.operation_type = 'REPARACION'
            ORDER BY fo.closed_at DESC, fo.id DESC
            """,
            params,
        ).fetchall()
        return [
            {
                "operation_number": row[0],
                "closed_at": row[1] or "",
                "currency_code": row[2] or "MXN",
                "client_name": row[3],
                "direct_cost": float(row[4] or 0),
                "result": float(row[5] or 0),
                "technician": row[6],
                "sale": float(row[7] or 0),
                "technical_closed": row[4] is not None and row[5] is not None,
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_technician_summary(date_from=None, date_to=None, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        where, params = _date_clause(date_from, date_to)
        start = str(date_from)[:10] + "T00:00:00" if date_from else "0001-01-01T00:00:00"
        end = str(date_to)[:10] + "T23:59:59" if date_to else "9999-12-31T23:59:59"
        rows = connection.execute(
            """
            SELECT COALESCE(u.username, 'Sin técnico'),
                   COUNT(*),
                   COALESCE(SUM(rto.direct_cost_total), 0),
                   COALESCE(SUM(rto.result_amount), 0)
            FROM repair_technical_operations rto
            JOIN service_orders so ON so.id = rto.service_order_id
            LEFT JOIN users u ON u.id = rto.technician_user_id
            JOIN financial_operations fo
              ON fo.service_order_id = so.id
             AND fo.operation_type = 'REPARACION'
             AND fo.status = 'CLOSED'
            WHERE rto.status = 'CLOSED'
              AND fo.closed_at IS NOT NULL
              AND fo.closed_at >= ?
              AND fo.closed_at <= ?
            GROUP BY rto.technician_user_id, u.username
            ORDER BY SUM(rto.result_amount) DESC
            """,
            (start, end),
        ).fetchall()
        return [
            {
                "technician": row[0],
                "repairs": int(row[1]),
                "direct_cost": float(row[2] or 0),
                "result": float(row[3] or 0),
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_client_summary(date_from=None, date_to=None, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        where, params = _date_clause(date_from, date_to)
        rows = connection.execute(
            f"""
            SELECT COALESCE(c.name, 'Cliente ocasional'),
                   COUNT(*),
                   COALESCE(SUM(fo.total), 0),
                   MAX(fo.closed_at)
            FROM financial_operations fo
            LEFT JOIN clients c ON c.id = fo.client_id
            WHERE {where}
            GROUP BY fo.client_id, c.name
            ORDER BY SUM(fo.total) DESC
            LIMIT 100
            """,
            params,
        ).fetchall()
        return [
            {
                "client_name": row[0],
                "operations": int(row[1]),
                "sales": float(row[2] or 0),
                "last_operation": row[3] or "",
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_product_summary(date_from=None, date_to=None, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        where, params = _date_clause(date_from, date_to)
        rows = connection.execute(
            f"""
            SELECT nsi.sku, nsi.product_name,
                   COALESCE(SUM(nsi.quantity), 0),
                   COALESCE(SUM(nsi.line_total), 0)
            FROM normal_sale_items nsi
            JOIN financial_operations fo ON fo.id = nsi.financial_operation_id
            WHERE {where}
              AND fo.operation_type = 'VENTA'
            GROUP BY nsi.sku, nsi.product_name
            ORDER BY SUM(nsi.line_total) DESC
            LIMIT 100
            """,
            params,
        ).fetchall()
        return [
            {
                "sku": row[0] or "",
                "product_name": row[1] or "",
                "quantity": float(row[2] or 0),
                "sales": float(row[3] or 0),
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_cut_summary(date_from=None, date_to=None, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        clauses = []
        params = []
        if date_from:
            clauses.append("cc.ended_at >= ?")
            params.append(str(date_from)[:10] + "T00:00:00")
        if date_to:
            clauses.append("cc.ended_at <= ?")
            params.append(str(date_to)[:10] + "T23:59:59")
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        rows = connection.execute(
            f"""
            SELECT cc.id, cc.cut_type, cc.ended_at, cc.created_by,
                   COUNT(DISTINCT ccm.cash_movement_id)
            FROM cash_cuts cc
            LEFT JOIN cash_cut_movements ccm ON ccm.cut_id = cc.id
            {where}
            GROUP BY cc.id
            ORDER BY cc.ended_at DESC, cc.id DESC
            """,
            params,
        ).fetchall()
        return [
            {
                "id": row[0],
                "cut_type": row[1],
                "ended_at": row[2] or "",
                "created_by": row[3],
                "movements": int(row[4] or 0),
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_cash_movement_report(date_from=None, date_to=None, limit=1000, connection=None):
    """Detalle de ingresos, salidas y pagos registrados en caja, estén o no en un corte."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        clauses = []
        params = []
        if date_from:
            clauses.append("cm.created_at >= ?")
            params.append(str(date_from)[:10] + "T00:00:00")
        if date_to:
            clauses.append("cm.created_at <= ?")
            params.append(str(date_to)[:10] + "T23:59:59")
        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        safe_limit = max(1, min(int(limit), 5000))
        rows = connection.execute(
            f"""
            SELECT cm.id, cm.created_at, cm.movement_type, cm.payment_method,
                   cm.currency_code, cm.amount, cm.reference,
                   fo.operation_number, fo.operation_type
            FROM cash_movements cm
            LEFT JOIN financial_operations fo ON fo.id = cm.financial_operation_id
            {where}
            ORDER BY cm.created_at DESC, cm.id DESC
            LIMIT ?
            """,
            (*params, safe_limit),
        ).fetchall()
        return [
            {
                "id": row[0],
                "created_at": row[1] or "",
                "movement_type": row[2] or "",
                "payment_method": row[3] or "",
                "currency_code": row[4] or "MXN",
                "amount": float(row[5] or 0),
                "reference": row[6] or "",
                "operation_number": row[7] or "",
                "operation_type": row[8] or "",
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()


def get_report_data(date_from=None, date_to=None, operation_type=None, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        return {
            "summary": get_report_summary(date_from, date_to, operation_type, connection),
            "sales_by_type": get_sales_by_type(date_from, date_to, connection),
            "payments": get_payment_summary(date_from, date_to, connection),
            "repairs": get_repair_profitability(date_from, date_to, connection),
            "technicians": get_technician_summary(date_from, date_to, connection),
            "clients": get_client_summary(date_from, date_to, connection),
            "products": get_product_summary(date_from, date_to, connection),
            "cuts": get_cut_summary(date_from, date_to, connection),
        }
    finally:
        if owns:
            connection.close()
