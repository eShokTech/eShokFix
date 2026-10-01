from __future__ import annotations

from app.database.database import get_connection


def search_ticket_history(
    *,
    operation_type: str = "",
    exact_date: str = "",
    month: int | None = None,
    year: int | None = None,
    folio: str = "",
    client: str = "",
    limit: int = 500,
) -> list[dict]:
    """Busca tickets cerrados sin guardar plantillas: solo consulta datos históricos."""
    operation_type = (operation_type or "").strip().upper()
    if operation_type == "REPARACION":
        types = ("REPARACION",)
    elif operation_type == "VENTA":
        types = ("VENTA",)
    else:
        types = ("VENTA", "REPARACION")

    where = ["fo.status = 'CLOSED'"]
    params: list = [*types]

    placeholders = ",".join("?" for _ in types)
    where.append(f"fo.operation_type IN ({placeholders})")

    if exact_date:
        where.append("substr(COALESCE(fo.closed_at, fo.created_at), 1, 10) = ?")
        params.append(exact_date)

    if month:
        where.append("CAST(strftime('%m', COALESCE(fo.closed_at, fo.created_at)) AS INTEGER) = ?")
        params.append(int(month))

    if year:
        where.append("CAST(strftime('%Y', COALESCE(fo.closed_at, fo.created_at)) AS INTEGER) = ?")
        params.append(int(year))

    if folio:
        needle = f"%{folio.strip()}%"
        where.append(
            """(
                fo.operation_number LIKE ?
                OR EXISTS (
                    SELECT 1
                    FROM service_orders so2
                    WHERE so2.id = fo.service_order_id
                      AND so2.folio LIKE ?
                )
            )"""
        )
        params.extend([needle, needle])

    if client:
        needle = f"%{client.strip()}%"
        where.append(
            "(COALESCE(c.name, '') LIKE ? OR COALESCE(c.phone, '') LIKE ?)"
        )
        params.extend([needle, needle])

    sql = f"""
        SELECT
            fo.id,
            fo.operation_number,
            fo.operation_type,
            fo.created_at,
            fo.closed_at,
            fo.currency_code,
            fo.subtotal,
            fo.discount,
            fo.total,
            COALESCE(c.name, '') AS client_name,
            COALESCE(c.phone, '') AS client_phone,
            COALESCE(so.folio, '') AS service_folio
        FROM financial_operations fo
        LEFT JOIN clients c ON c.id = fo.client_id
        LEFT JOIN service_orders so ON so.id = fo.service_order_id
        WHERE {' AND '.join(where)}
        ORDER BY COALESCE(fo.closed_at, fo.created_at) DESC, fo.id DESC
        LIMIT ?
    """
    params.append(max(1, min(int(limit), 1000)))

    connection = get_connection()
    try:
        rows = connection.execute(sql, params).fetchall()
        return [
            {
                "id": int(row[0]),
                "operation_number": row[1] or "",
                "operation_type": row[2] or "",
                "created_at": row[3] or "",
                "closed_at": row[4] or "",
                "currency_code": row[5] or "MXN",
                "subtotal": float(row[6] or 0),
                "discount": float(row[7] or 0),
                "total": float(row[8] or 0),
                "client_name": row[9] or "",
                "client_phone": row[10] or "",
                "service_folio": row[11] or "",
            }
            for row in rows
        ]
    finally:
        connection.close()
