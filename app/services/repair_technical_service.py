from datetime import datetime

from app.database.database import get_connection
from app.services.config_service import get_setting, set_setting
from app.services.inventory_service import consume_parts_for_repair
from app.services.service_order_service import get_service_order
from app.services import audit_service


PRICING_DIRECT_COST = "DIRECT_COST"
PRICING_FIXED_PROFIT = "FIXED_PROFIT"
PRICING_PERCENTAGE_PROFIT = "PERCENTAGE_PROFIT"
PRICING_PERCENTAGE_SALE = "PERCENTAGE_SALE"


def _money(value):
    return round(float(value or 0), 2)


def _percent(value):
    value = float(value or 0)
    if value < 0:
        raise ValueError("El porcentaje de ganancia no puede ser negativo.")
    return value


def _calculate_sale_from_cost(cost, method, value, sale_reference=0):
    """Calcula el precio objetivo según la regla configurada.

    POS Técnico conserva como resultado real `venta cobrada - costo directo`.
    Esta función solo calcula el valor objetivo de la regla, sin modificar
    una venta histórica ya cobrada.
    """
    cost = _money(cost)
    value = _percent(value)
    if method == PRICING_FIXED_PROFIT:
        return _money(cost + value)
    if method == PRICING_PERCENTAGE_PROFIT:
        return _money(cost * (1 + (value / 100)))
    if method == PRICING_PERCENTAGE_SALE:
        margin = min(value, 99.9999) / 100
        if margin <= 0:
            return cost
        return _money(cost / (1 - margin))
    return cost


def calculate_technical_result(sale, direct_cost, method=None, value=None):
    """Devuelve resultado real y precio objetivo de la regla configurada.

    La venta recibida nunca se altera. El resultado real siempre es venta
    menos costo directo, incluso cuando la regla configurada es informativa.
    """
    configured_method, configured_value = get_technical_pricing_config()
    method = (method or configured_method).strip().upper()
    value = configured_value if value is None else value
    if method not in {
        PRICING_DIRECT_COST,
        PRICING_FIXED_PROFIT,
        PRICING_PERCENTAGE_PROFIT,
        PRICING_PERCENTAGE_SALE,
    }:
        raise ValueError("El método de cálculo técnico no es válido.")
    value = _percent(value)
    sale = _money(sale)
    direct_cost = _money(direct_cost)
    return {
        "sale": sale,
        "direct_cost": direct_cost,
        "result": _money(sale - direct_cost),
        "target_sale": _calculate_sale_from_cost(
            direct_cost, method, value, sale_reference=sale
        ),
        "method": method,
        "value": value,
    }



TECHNICAL_PRICING_METHOD_SETTING = "repair_technical_pricing_method"
TECHNICAL_PROFIT_VALUE_SETTING = "repair_technical_profit_value"


def get_technical_pricing_config():
    method = (get_setting(TECHNICAL_PRICING_METHOD_SETTING, PRICING_DIRECT_COST) or PRICING_DIRECT_COST).strip().upper()
    if method not in {
        PRICING_DIRECT_COST,
        PRICING_FIXED_PROFIT,
        PRICING_PERCENTAGE_PROFIT,
        PRICING_PERCENTAGE_SALE,
    }:
        method = PRICING_DIRECT_COST

    try:
        value = float(get_setting(TECHNICAL_PROFIT_VALUE_SETTING, "0") or 0)
    except (TypeError, ValueError):
        value = 0.0

    if value < 0:
        value = 0.0

    return method, value


def set_technical_pricing_config(method, value):
    method = (method or PRICING_DIRECT_COST).strip().upper()
    if method not in {
        PRICING_DIRECT_COST,
        PRICING_FIXED_PROFIT,
        PRICING_PERCENTAGE_PROFIT,
        PRICING_PERCENTAGE_SALE,
    }:
        raise ValueError("El método de cálculo técnico no es válido.")
    value = _percent(value)
    set_setting(TECHNICAL_PRICING_METHOD_SETTING, method)
    set_setting(TECHNICAL_PROFIT_VALUE_SETTING, str(value))
    return method, value

def get_technical_operation(service_order_id, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT id, service_order_id, technician_user_id, pricing_method,
                   profit_value, direct_cost_total, profit_amount, result_amount,
                   status, notes, created_by, created_at, updated_by,
                   updated_at, closed_at
            FROM repair_technical_operations
            WHERE service_order_id = ?
            """,
            (service_order_id,),
        ).fetchone()
        if row is None:
            return None

        costs = connection.execute(
            """
            SELECT id, repair_item_id, concept_type, label, amount, created_by, created_at
            FROM repair_technical_costs
            WHERE technical_operation_id = ?
              AND active = 1
            ORDER BY id
            """,
            (row[0],),
        ).fetchall()

        parts = connection.execute(
            """
            SELECT id, repair_item_id, source_type, inventory_item_id, quantity,
                   provider_name, unit_cost, created_by, created_at,
                   usage_type
            FROM repair_part_usage
            WHERE service_order_id = ?
              AND active = 1
            ORDER BY id
            """,
            (service_order_id,),
        ).fetchall()

        return {
            "id": row[0],
            "service_order_id": row[1],
            "technician_user_id": row[2],
            "pricing_method": row[3],
            "profit_value": float(row[4] or 0),
            "direct_cost_total": float(row[5] or 0),
            "profit_amount": float(row[6] or 0),
            "result_amount": float(row[7] or 0),
            "status": row[8],
            "notes": row[9] or "",
            "created_by": row[10],
            "created_at": row[11],
            "updated_by": row[12],
            "updated_at": row[13],
            "closed_at": row[14],
            "costs": [
                {
                    "id": x[0],
                    "repair_item_id": x[1],
                    "concept_type": x[2],
                    "label": x[3],
                    "amount": float(x[4] or 0),
                    "created_by": x[5],
                    "created_at": x[6],
                }
                for x in costs
            ],
            "parts": [
                {
                    "id": x[0],
                    "repair_item_id": x[1],
                    "source_type": x[2],
                    "inventory_item_id": x[3],
                    "quantity": float(x[4] or 0),
                    "provider_name": x[5] or "",
                    "unit_cost": float(x[6] or 0),
                    "created_by": x[7],
                    "created_at": x[8],
                    "usage_type": x[9] or "PART",
                }
                for x in parts
            ],
        }
    finally:
        if owns:
            connection.close()


def save_technical_operation(
    service_order_id,
    *,
    technician_user_id=None,
    pricing_method=None,
    profit_value=None,
    costs=None,
    notes="",
    created_by=None,
    close=False,
    part_usages=None,
    connection=None,
):
    configured_method, configured_value = get_technical_pricing_config()
    method = (pricing_method or configured_method).strip().upper()
    value_input = configured_value if profit_value is None else profit_value
    if method not in {
        PRICING_DIRECT_COST,
        PRICING_FIXED_PROFIT,
        PRICING_PERCENTAGE_PROFIT,
        PRICING_PERCENTAGE_SALE,
    }:
        raise ValueError("El método de cálculo técnico no es válido.")

    value = _percent(value_input)
    if method == PRICING_FIXED_PROFIT:
        value = _money(value)

    owns = connection is None
    if owns:
        connection = get_connection()

    try:
        order = get_service_order(service_order_id, connection=connection)
        if order is None:
            raise ValueError("El expediente no existe.")

        existing = connection.execute(
            """
            SELECT id, status, created_by, created_at
            FROM repair_technical_operations
            WHERE service_order_id = ?
            """,
            (service_order_id,),
        ).fetchone()

        now = datetime.now().isoformat(timespec="seconds")

        if existing is None:
            cursor = connection.execute(
                """
                INSERT INTO repair_technical_operations
                    (service_order_id, technician_user_id, pricing_method,
                     profit_value, status, notes, created_by, created_at,
                     updated_by, updated_at, closed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    service_order_id, technician_user_id, method, value,
                    "CLOSED" if close else "OPEN",
                    (notes or "").strip(), created_by, now,
                    created_by, now, now if close else None,
                ),
            )
            operation_id = cursor.lastrowid
        else:
            operation_id = existing[0]
            if existing[1] == "CLOSED" and not close:
                raise ValueError(
                    "La operación técnica ya está cerrada. Se requiere una corrección administrativa."
                )
            connection.execute(
                """
                UPDATE repair_technical_operations
                SET technician_user_id = ?, pricing_method = ?, profit_value = ?,
                    notes = ?, status = ?, updated_by = ?, updated_at = ?,
                    closed_at = ?
                WHERE id = ?
                """,
                (
                    technician_user_id, method, value, (notes or "").strip(),
                    "CLOSED" if close else "OPEN", created_by, now,
                    now if close else None, operation_id,
                ),
            )

        # Los costos de la operación abierta se reemplazan por la captura
        # actual. El histórico real queda protegido por la auditoría futura
        # del cierre/corrección administrativa.
        connection.execute(
            "UPDATE repair_technical_costs SET active = 0 WHERE technical_operation_id = ?",
            (operation_id,),
        )

        total_costs = 0.0
        for cost in list(costs or []):
            label = (cost.get("label") or "").strip()
            amount = _money(cost.get("amount", 0))
            concept_type = (cost.get("concept_type") or "OTHER").strip().upper()
            repair_item_id = cost.get("repair_item_id")
            if not label:
                raise ValueError("Cada costo técnico requiere un concepto.")
            if amount < 0:
                raise ValueError("Los costos técnicos no pueden ser negativos.")

            # La mano de obra se registra como ingreso del negocio, no como costo directo.
            if concept_type != "LABOR":
                total_costs = _money(total_costs + amount)
            connection.execute(
                """
                INSERT INTO repair_technical_costs
                    (technical_operation_id, repair_item_id, concept_type, label, amount,
                     created_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (operation_id, repair_item_id, concept_type, label, amount, created_by, now),
            )

        part_rows = connection.execute(
            """
            SELECT quantity, unit_cost
            FROM repair_part_usage
            WHERE service_order_id = ?
              AND active = 1
            """,
            (service_order_id,),
        ).fetchall()
        part_cost = _money(
            sum(float(qty or 0) * float(cost or 0) for qty, cost in part_rows)
        )
        direct_cost = _money(total_costs + part_cost)

        actual_result = _money(order.price - direct_cost)

        connection.execute(
            """
            UPDATE repair_technical_operations
            SET direct_cost_total = ?, profit_amount = ?, result_amount = ?,
                updated_by = ?, updated_at = ?
            WHERE id = ?
            """,
            (direct_cost, actual_result, actual_result, created_by, now, operation_id),
        )

        if close and part_usages is not None:
            # Las piezas se consumen únicamente en el cierre técnico.
            # Si falla una sola, la transacción completa se revierte.
            consume_parts_for_repair(
                service_order_id,
                part_usages,
                created_by=created_by,
                connection=connection,
            )

            part_rows = connection.execute(
                """
                SELECT quantity, unit_cost
                FROM repair_part_usage
                WHERE service_order_id = ?
                """,
                (service_order_id,),
            ).fetchall()
            part_cost = _money(
                sum(float(qty or 0) * float(cost or 0) for qty, cost in part_rows)
            )
            direct_cost = _money(total_costs + part_cost)
            actual_result = _money(order.price - direct_cost)

            connection.execute(
                """
                UPDATE repair_technical_operations
                SET direct_cost_total = ?, profit_amount = ?, result_amount = ?,
                    updated_by = ?, updated_at = ?
                WHERE id = ?
                """,
                (direct_cost, actual_result, actual_result, created_by, now, operation_id),
            )

        if owns:
            connection.commit()

        return get_technical_operation(service_order_id, connection=connection)
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()
