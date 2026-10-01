from datetime import datetime
import json

from app.database.database import get_connection
from app.services import audit_service
from app.services.inventory_service import consume_parts_for_repair
from app.services.repair_technical_service import (
    PRICING_DIRECT_COST,
    PRICING_FIXED_PROFIT,
    PRICING_PERCENTAGE_PROFIT,
    PRICING_PERCENTAGE_SALE,
    get_technical_pricing_config,
    get_technical_operation,
    _money,
    _percent,
)
from app.services.service_order_service import get_service_order


def _require_admin(connection, user_id):
    row = connection.execute(
        "SELECT role, active FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    if row is None or not row[1] or str(row[0] or "").upper() != "ADMIN":
        raise ValueError(
            "Solo un administrador puede corregir un POS Técnico cerrado."
        )


def correct_closed_technical_operation(
    service_order_id,
    *,
    changed_by,
    reason,
    technician_user_id=None,
    pricing_method=None,
    profit_value=None,
    costs=None,
    part_usages=None,
    notes="",
    connection=None,
):
    if not (reason or "").strip():
        raise ValueError("La corrección administrativa requiere un motivo.")

    owns = connection is None
    if owns:
        connection = get_connection()

    try:
        _require_admin(connection, changed_by)

        operation = connection.execute(
            """
            SELECT id, technician_user_id, pricing_method, profit_value,
                   direct_cost_total, result_amount, status, notes
            FROM repair_technical_operations
            WHERE service_order_id = ?
            """,
            (service_order_id,),
        ).fetchone()

        if operation is None:
            raise ValueError("La operación técnica no existe.")
        if operation[6] != "CLOSED":
            raise ValueError("La operación técnica todavía está abierta.")

        old_costs = connection.execute(
            """
            SELECT repair_item_id, concept_type, label, amount
            FROM repair_technical_costs
            WHERE technical_operation_id = ? AND active = 1
            ORDER BY id
            """,
            (operation[0],),
        ).fetchall()

        old_parts = connection.execute(
            """
            SELECT repair_item_id, source_type, inventory_item_id, quantity,
                   provider_name, unit_cost, piece_name
            FROM repair_part_usage
            WHERE service_order_id = ? AND active = 1
            ORDER BY id
            """,
            (service_order_id,),
        ).fetchall()

        old_snapshot = {
            "technician_user_id": operation[1],
            "pricing_method": operation[2],
            "profit_value": float(operation[3] or 0),
            "direct_cost_total": float(operation[4] or 0),
            "result_amount": float(operation[5] or 0),
            "notes": operation[7] or "",
            "costs": [
                {
                    "repair_item_id": row[0],
                    "concept_type": row[1],
                    "label": row[2],
                    "amount": float(row[3] or 0),
                }
                for row in old_costs
            ],
            "parts": [
                {
                    "repair_item_id": row[0],
                    "source_type": row[1],
                    "inventory_item_id": row[2],
                    "quantity": float(row[3] or 0),
                    "provider_name": row[4] or "",
                    "unit_cost": float(row[5] or 0),
                    "piece_name": row[6] or "",
                }
                for row in old_parts
            ],
        }

        now = datetime.now().isoformat(timespec="seconds")

        # Revertir primero los consumos históricos. No se borra el movimiento.
        for repair_item_id, source, item_id, quantity, provider, unit_cost, piece_name in old_parts:
            if source != "INVENTORY" or item_id is None:
                continue

            item = connection.execute(
                "SELECT stock FROM inventory_items WHERE id = ?",
                (item_id,),
            ).fetchone()
            if item is None:
                raise ValueError(
                    "No se puede corregir: la pieza de inventario histórica ya no existe."
                )

            before = float(item[0] or 0)
            after = _money(before + float(quantity or 0))

            connection.execute(
                "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
                (after, now, item_id),
            )
            connection.execute(
                """
                INSERT INTO inventory_movements
                    (inventory_item_id, movement_type, quantity, stock_before,
                     stock_after, reference, service_order_id, created_by, created_at)
                VALUES (?, 'ENTRADA', ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item_id, quantity, before, after,
                    f"Reversión corrección POS Técnico {service_order_id}",
                    service_order_id, changed_by, now,
                ),
            )

        connection.execute(
            "UPDATE repair_technical_costs SET active = 0 WHERE technical_operation_id = ?",
            (operation[0],),
        )
        connection.execute(
            "UPDATE repair_part_usage SET active = 0 WHERE service_order_id = ? AND active = 1",
            (service_order_id,),
        )

        configured_method, configured_value = get_technical_pricing_config()
        method = (pricing_method or configured_method).strip().upper()
        value = configured_value if profit_value is None else profit_value

        if method not in {
            PRICING_DIRECT_COST,
            PRICING_FIXED_PROFIT,
            PRICING_PERCENTAGE_PROFIT,
            PRICING_PERCENTAGE_SALE,
        }:
            raise ValueError("El método de cálculo técnico no es válido.")

        value = _percent(value)
        if method == PRICING_FIXED_PROFIT:
            value = _money(value)

        total_costs = 0.0
        clean_costs = []

        for cost in list(costs or []):
            label = (cost.get("label") or "").strip()
            amount = _money(cost.get("amount", 0))
            concept_type = (cost.get("concept_type") or "OTHER").strip().upper()
            repair_item_id = cost.get("repair_item_id")

            if not label:
                raise ValueError("Cada costo técnico requiere un concepto.")
            if amount < 0:
                raise ValueError("Los costos técnicos no pueden ser negativos.")

            total_costs = _money(total_costs + amount)
            clean_costs.append({
                "repair_item_id": repair_item_id,
                "concept_type": concept_type,
                "label": label,
                "amount": amount,
            })

            connection.execute(
                """
                INSERT INTO repair_technical_costs
                    (technical_operation_id, repair_item_id, concept_type, label, amount,
                     created_by, created_at, active)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    operation[0],
                    repair_item_id,
                    concept_type,
                    label,
                    amount,
                    changed_by,
                    now,
                ),
            )

        clean_parts = list(part_usages or [])
        consume_parts_for_repair(
            service_order_id,
            clean_parts,
            created_by=changed_by,
            connection=connection,
        )

        part_rows = connection.execute(
            """
            SELECT quantity, unit_cost
            FROM repair_part_usage
            WHERE service_order_id = ? AND active = 1
            """,
            (service_order_id,),
        ).fetchall()

        part_cost = _money(
            sum(
                float(quantity or 0) * float(unit_cost or 0)
                for quantity, unit_cost in part_rows
            )
        )
        direct_cost = _money(total_costs + part_cost)

        order = get_service_order(service_order_id, connection=connection)
        if order is None:
            raise ValueError("El expediente no existe.")

        result_amount = _money(float(order.price or 0) - direct_cost)

        final_technician = (
            technician_user_id
            if technician_user_id is not None
            else operation[1]
        )

        connection.execute(
            """
            UPDATE repair_technical_operations
            SET technician_user_id = ?, pricing_method = ?, profit_value = ?,
                direct_cost_total = ?, profit_amount = ?, result_amount = ?,
                notes = ?, updated_by = ?, updated_at = ?, closed_at = ?
            WHERE id = ?
            """,
            (
                final_technician,
                method,
                value,
                direct_cost,
                result_amount,
                result_amount,
                (notes or "").strip(),
                changed_by,
                now,
                now,
                operation[0],
            ),
        )

        new_snapshot = {
            "technician_user_id": final_technician,
            "pricing_method": method,
            "profit_value": value,
            "direct_cost_total": direct_cost,
            "result_amount": result_amount,
            "notes": (notes or "").strip(),
            "costs": clean_costs,
            "parts": clean_parts,
        }

        connection.execute(
            """
            INSERT INTO repair_technical_correction_history
                (technical_operation_id, changed_by, reason, old_value, new_value, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                operation[0],
                changed_by,
                reason.strip(),
                json.dumps(old_snapshot, ensure_ascii=False, sort_keys=True),
                json.dumps(new_snapshot, ensure_ascii=False, sort_keys=True),
                now,
            ),
        )

        audit_service.log_event(
            user_id=changed_by,
            module="POS_TECNICO",
            entity_type="REPAIR_TECHNICAL_OPERATION",
            entity_id=operation[0],
            action="TECHNICAL_CORRECTION",
            old_value=old_snapshot,
            new_value=new_snapshot,
            reference=str(service_order_id),
            reason=reason,
            connection=connection,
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
