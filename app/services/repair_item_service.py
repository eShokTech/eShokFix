from datetime import datetime

from app.database.database import get_connection
from app.services.service_order_service import get_service_order


def _money(value):
    return round(float(value or 0), 2)


def _row_to_item(row):
    return {
        "id": row[0],
        "service_order_id": row[1],
        "position": int(row[2]),
        "repair_type_id": row[3],
        "repair_variant_id": row[4],
        "description": row[5] or "",
        "sale_amount": float(row[6] or 0),
        "warranty_days": int(row[7] or 0),
        "created_at": row[8] or "",
        "updated_at": row[9] or "",
    }


def get_repair_items(service_order_id, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT id, service_order_id, position, repair_type_id,
                   repair_variant_id, description, sale_amount,
                   warranty_days, created_at, updated_at
            FROM repair_order_items
            WHERE service_order_id = ?
            ORDER BY position, id
            """,
            (service_order_id,),
        ).fetchall()
        return [_row_to_item(row) for row in rows]
    finally:
        if owns:
            connection.close()


def get_repair_item(item_id, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT id, service_order_id, position, repair_type_id,
                   repair_variant_id, description, sale_amount,
                   warranty_days, created_at, updated_at
            FROM repair_order_items
            WHERE id = ?
            """,
            (item_id,),
        ).fetchone()
        return _row_to_item(row) if row else None
    finally:
        if owns:
            connection.close()


def _next_position(service_order_id, connection):
    row = connection.execute(
        """
        SELECT COALESCE(MAX(position), 0) + 1
        FROM repair_order_items
        WHERE service_order_id = ?
        """,
        (service_order_id,),
    ).fetchone()
    return int(row[0] or 1)


def _validate_order_editable(order):
    if order is None:
        raise ValueError("El expediente no existe.")
    if order.status in {"ENTREGADO", "CANCELADO"}:
        raise ValueError("No se pueden modificar reparaciones de un expediente cerrado.")


def _sync_order_header(service_order_id, connection):
    items = get_repair_items(service_order_id, connection)
    total = _money(sum(item["sale_amount"] for item in items))
    first = items[0] if items else None

    order = get_service_order(service_order_id, connection=connection)
    if order is None:
        raise ValueError("El expediente no existe.")

    # El anticipo representa lo efectivamente pagado del expediente.
    # No derivamos el importe pagado desde price - balance porque ambos
    # campos pueden quedar temporalmente desincronizados durante una edición.
    current_paid = _money(float(order.advance or 0))
    if total < current_paid:
        raise ValueError(
            "El nuevo total no puede ser menor al importe ya pagado."
        )

    balance = _money(total - current_paid)
    now = datetime.now().isoformat(timespec="seconds")

    connection.execute(
        """
        UPDATE service_orders
        SET price = ?, balance = ?,
            repair_type_id = ?, repair_variant_id = ?,
            failure_description = CASE
                WHEN ? <> '' THEN ?
                ELSE failure_description
            END,
            updated_at = ?
        WHERE id = ?
        """,
        (
            total,
            balance,
            first["repair_type_id"] if first else None,
            first["repair_variant_id"] if first else None,
            first["description"] if first else "",
            first["description"] if first else "",
            now,
            service_order_id,
        ),
    )


def add_repair_item(
    service_order_id,
    *,
    repair_type_id=None,
    repair_variant_id=None,
    description="",
    sale_amount=0,
    warranty_days=0,
    connection=None,
):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        order = get_service_order(service_order_id, connection=connection)
        _validate_order_editable(order)

        description = (description or "").strip()
        sale_amount = _money(sale_amount)
        warranty_days = int(warranty_days or 0)

        if sale_amount < 0:
            raise ValueError("El precio de la reparación no puede ser negativo.")
        if warranty_days < 0:
            raise ValueError("La garantía no puede ser negativa.")
        if not description and repair_type_id is None:
            raise ValueError("La reparación necesita descripción o tipo.")

        position = _next_position(service_order_id, connection)
        now = datetime.now().isoformat(timespec="seconds")

        cursor = connection.execute(
            """
            INSERT INTO repair_order_items (
                service_order_id, position, repair_type_id,
                repair_variant_id, description, sale_amount,
                warranty_days, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                service_order_id,
                position,
                repair_type_id,
                repair_variant_id,
                description,
                sale_amount,
                warranty_days,
                now,
                now,
            ),
        )

        _sync_order_header(service_order_id, connection)

        if owns:
            connection.commit()

        return get_repair_item(cursor.lastrowid, connection)
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def update_repair_item(
    item_id,
    *,
    repair_type_id=None,
    repair_variant_id=None,
    description=None,
    sale_amount=None,
    warranty_days=None,
    connection=None,
):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        item = get_repair_item(item_id, connection)
        if item is None:
            raise ValueError("La reparación no existe.")

        order = get_service_order(item["service_order_id"], connection=connection)
        _validate_order_editable(order)

        values = {
            "repair_type_id": item["repair_type_id"] if repair_type_id is None else repair_type_id,
            "repair_variant_id": item["repair_variant_id"] if repair_variant_id is None else repair_variant_id,
            "description": item["description"] if description is None else (description or "").strip(),
            "sale_amount": item["sale_amount"] if sale_amount is None else _money(sale_amount),
            "warranty_days": item["warranty_days"] if warranty_days is None else int(warranty_days),
        }

        if values["sale_amount"] < 0:
            raise ValueError("El precio de la reparación no puede ser negativo.")
        if values["warranty_days"] < 0:
            raise ValueError("La garantía no puede ser negativa.")
        if not values["description"] and values["repair_type_id"] is None:
            raise ValueError("La reparación necesita descripción o tipo.")

        now = datetime.now().isoformat(timespec="seconds")
        connection.execute(
            """
            UPDATE repair_order_items
            SET repair_type_id = ?, repair_variant_id = ?,
                description = ?, sale_amount = ?, warranty_days = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                values["repair_type_id"],
                values["repair_variant_id"],
                values["description"],
                values["sale_amount"],
                values["warranty_days"],
                now,
                item_id,
            ),
        )

        _sync_order_header(item["service_order_id"], connection)

        if owns:
            connection.commit()

        return get_repair_item(item_id, connection)
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def remove_repair_item(item_id, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        item = get_repair_item(item_id, connection)
        if item is None:
            raise ValueError("La reparación no existe.")

        order = get_service_order(item["service_order_id"], connection=connection)
        _validate_order_editable(order)

        items = get_repair_items(item["service_order_id"], connection)
        if len(items) <= 1:
            raise ValueError("El expediente debe conservar al menos una reparación.")

        usage = connection.execute(
            """
            SELECT COUNT(*)
            FROM repair_part_usage
            WHERE repair_item_id = ? AND active = 1
            """,
            (item_id,),
        ).fetchone()[0]
        if usage:
            raise ValueError(
                "No se puede eliminar una reparación que ya tiene piezas registradas."
            )

        costs = connection.execute(
            """
            SELECT COUNT(*)
            FROM repair_technical_costs
            WHERE repair_item_id = ? AND active = 1
            """,
            (item_id,),
        ).fetchone()[0]
        if costs:
            raise ValueError(
                "No se puede eliminar una reparación que ya tiene costos registrados."
            )

        connection.execute(
            "DELETE FROM repair_order_items WHERE id = ?",
            (item_id,),
        )

        remaining = get_repair_items(item["service_order_id"], connection)
        for index, remaining_item in enumerate(remaining, start=1):
            connection.execute(
                "UPDATE repair_order_items SET position = ? WHERE id = ?",
                (index, remaining_item["id"]),
            )

        _sync_order_header(item["service_order_id"], connection)

        if owns:
            connection.commit()

        return get_repair_items(item["service_order_id"], connection)
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def validate_repair_total(service_order_id, connection=None):
    items = get_repair_items(service_order_id, connection)
    total = _money(sum(item["sale_amount"] for item in items))
    order = get_service_order(service_order_id, connection=connection)
    if order is None:
        raise ValueError("El expediente no existe.")
    if _money(order.price) != total:
        raise ValueError(
            "El total del expediente no coincide con la suma de sus reparaciones."
        )
    return total


def get_repair_item_financials(item_id, connection=None):
    """Devuelve costo directo y resultado real de una reparación individual."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        item = get_repair_item(item_id, connection)
        if item is None:
            raise ValueError("La reparación no existe.")

        cost_rows = connection.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM repair_technical_costs
            WHERE repair_item_id = ?
              AND active = 1
              AND concept_type <> 'LABOR'
              AND LOWER(TRIM(label)) <> 'mano de obra'
            """,
            (item_id,),
        ).fetchone()
        other_costs = _money(cost_rows[0] or 0)

        labor_rows = connection.execute(
            """
            SELECT COALESCE(SUM(amount), 0)
            FROM repair_technical_costs
            WHERE repair_item_id = ?
              AND active = 1
              AND (
                  concept_type = 'LABOR'
                  OR LOWER(TRIM(label)) = 'mano de obra'
              )
            """,
            (item_id,),
        ).fetchone()
        labor = _money(labor_rows[0] or 0)

        part_rows = connection.execute(
            """
            SELECT COALESCE(SUM(quantity * unit_cost), 0)
            FROM repair_part_usage
            WHERE repair_item_id = ? AND active = 1
            """,
            (item_id,),
        ).fetchone()
        parts = _money(part_rows[0] or 0)

        direct_cost = _money(other_costs + parts)
        result = _money(item["sale_amount"] - direct_cost)

        return {
            **item,
            "costs_total": other_costs,
            "labor_total": labor,
            "parts_total": parts,
            "direct_cost_total": direct_cost,
            "result_amount": result,
        }
    finally:
        if owns:
            connection.close()


def get_repair_items_with_financials(service_order_id, connection=None):
    """Devuelve cada reparación con su resultado y el acumulado del expediente."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        items = [
            get_repair_item_financials(item["id"], connection)
            for item in get_repair_items(service_order_id, connection)
        ]
        aggregate = {
            "sale_total": _money(sum(item["sale_amount"] for item in items)),
            "direct_cost_total": _money(
                sum(item["direct_cost_total"] for item in items)
            ),
            "result_total": _money(sum(item["result_amount"] for item in items)),
        }
        return {
            "items": items,
            **aggregate,
        }
    finally:
        if owns:
            connection.close()
