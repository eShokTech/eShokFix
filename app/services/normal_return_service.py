from dataclasses import dataclass
from datetime import datetime

from app.database.database import get_connection
from app.models.cash_movement import CashMovement
from app.models.financial_operation import FinancialOperation
from app.models.financial_payment import FinancialPayment
from app.services import audit_service, financial_service
from app.services.currency_service import get_main_currency


RETURN_OPERATION_TYPE = "DEVOLUCION"
CASH_OUT = "SALIDA"


@dataclass
class ReturnableSaleItem:
    sale_item_id: int
    inventory_item_id: int
    sku: str
    product_name: str
    sold_quantity: float
    returned_quantity: float
    returnable_quantity: float
    unit_price: float

    @property
    def line_total(self):
        return round(self.returnable_quantity * self.unit_price, 2)


def _money(value):
    return round(float(value or 0), 2)


def _qty(value):
    return round(float(value or 0), 3)


def get_returnable_sale(operation_number: str, connection=None):
    """Obtiene una venta cerrada de POS Normal y sus cantidades aún devolvibles."""
    number = (operation_number or "").strip()
    if not number:
        raise ValueError("Captura el folio de la venta.")

    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        operation = connection.execute(
            """
            SELECT id, operation_number, operation_type, client_id, total, status
            FROM financial_operations
            WHERE operation_number = ?
            """,
            (number,),
        ).fetchone()
        if operation is None:
            raise ValueError("La venta no existe.")
        if operation[2] != "VENTA":
            raise ValueError("El folio indicado no corresponde a una venta del POS Normal.")
        if operation[5] != "CLOSED":
            raise ValueError("Solo se pueden devolver ventas cerradas.")

        rows = connection.execute(
            """
            SELECT
                s.id,
                s.inventory_item_id,
                s.sku,
                s.product_name,
                s.quantity,
                s.unit_price,
                COALESCE(SUM(r.quantity), 0)
            FROM normal_sale_items s
            LEFT JOIN normal_sale_return_items r
              ON r.original_sale_item_id = s.id
            WHERE s.financial_operation_id = ?
            GROUP BY s.id, s.inventory_item_id, s.sku,
                     s.product_name, s.quantity, s.unit_price
            ORDER BY s.id
            """,
            (operation[0],),
        ).fetchall()

        items = []
        for row in rows:
            sold = _qty(row[4])
            returned = _qty(row[6])
            remaining = _qty(sold - returned)
            if remaining <= 0:
                continue
            items.append(ReturnableSaleItem(
                sale_item_id=row[0],
                inventory_item_id=row[1],
                sku=row[2] or "",
                product_name=row[3] or "",
                sold_quantity=sold,
                returned_quantity=returned,
                returnable_quantity=remaining,
                unit_price=_money(row[5]),
            ))

        if not items:
            raise ValueError("La venta ya fue devuelta por completo.")

        return {
            "operation_id": operation[0],
            "operation_number": operation[1],
            "client_id": operation[3],
            "total": _money(operation[4]),
            "items": items,
        }
    finally:
        if owns:
            connection.close()


def finalize_normal_return(
    original_operation_number: str,
    items: list[dict],
    *,
    reason: str = "",
    changed_by: int | None = None,
    connection=None,
):
    """Registra una devolución sin modificar la venta histórica original."""
    reason = (reason or "").strip()
    if not reason:
        raise ValueError("El motivo de la devolución es obligatorio.")

    owns = connection is None
    if owns:
        connection = get_connection()

    # La devolución completa debe ser atómica incluso cuando la conexión
    # pertenece al llamador. Si no existe una transacción externa, la abrimos
    # para que liberar el SAVEPOINT no confirme prematuramente el trabajo.
    caller_transaction_started = not owns and not connection.in_transaction
    if caller_transaction_started:
        connection.execute("BEGIN")
    savepoint = "normal_return_finalize"
    connection.execute(f"SAVEPOINT {savepoint}")

    try:
        sale = get_returnable_sale(original_operation_number, connection=connection)
        by_id = {item.sale_item_id: item for item in sale["items"]}
        clean = []

        for source in list(items or []):
            sale_item_id = int(source.get("sale_item_id"))
            quantity = _qty(source.get("quantity"))
            if quantity <= 0:
                continue
            original = by_id.get(sale_item_id)
            if original is None:
                raise ValueError("La línea seleccionada ya no tiene cantidad disponible para devolver.")
            if quantity > original.returnable_quantity + 0.0005:
                raise ValueError(
                    f"No puedes devolver más de {original.returnable_quantity:g} pieza(s) de '{original.product_name}'."
                )
            clean.append({
                "sale_item_id": original.sale_item_id,
                "inventory_item_id": original.inventory_item_id,
                "sku": original.sku,
                "product_name": original.product_name,
                "quantity": quantity,
                "unit_price": original.unit_price,
                "line_total": _money(original.unit_price * quantity),
            })

        if not clean:
            raise ValueError("Selecciona al menos un artículo para devolver.")

        total = _money(sum(item["line_total"] for item in clean))
        now = datetime.now().isoformat(timespec="seconds")
        operation = financial_service.create_operation(
            FinancialOperation(
                operation_type=RETURN_OPERATION_TYPE,
                service_order_id=None,
                client_id=sale["client_id"],
                currency_code=get_main_currency(),
                subtotal=total,
                discount=0,
                total=total,
                advance_recognized=0,
                final_payment=total,
                total_paid=total,
                created_by=changed_by,
            ),
            connection,
        )

        # La devolución conserva también el medio de reembolso en la capa financiera.
        financial_service.add_payment(
            FinancialPayment(
                financial_operation_id=operation.id,
                payment_method="EFECTIVO",
                currency_code=get_main_currency(),
                received_amount=total,
                applied_amount=total,
                exchange_rate=1.0,
                reference=f"DEVOLUCION {sale['operation_number']}",
            ),
            connection,
        )

        # La devolución es una salida de dinero en la moneda principal.
        financial_service.create_cash_movement(
            CashMovement(
                financial_operation_id=operation.id,
                movement_type=CASH_OUT,
                payment_method="EFECTIVO",
                currency_code=get_main_currency(),
                amount=total,
                reference=f"DEVOLUCION {sale['operation_number']}",
                created_by=changed_by,
            ),
            connection,
        )

        return_row = connection.execute(
            """
            INSERT INTO normal_sale_returns
                (original_financial_operation_id, return_financial_operation_id,
                 client_id, reason, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (sale["operation_id"], operation.id, sale["client_id"], reason, changed_by, now),
        )
        return_id = return_row.lastrowid

        for item in clean:
            inventory_columns = {
                column[1]
                for column in connection.execute("PRAGMA table_info(inventory_items)").fetchall()
            }
            has_inventory_flag = "requires_inventory" in inventory_columns
            select_inventory_flag = ", requires_inventory" if has_inventory_flag else ""
            row = connection.execute(
                f"SELECT stock, active{select_inventory_flag} FROM inventory_items WHERE id = ?",
                (item["inventory_item_id"],),
            ).fetchone()
            if row is None:
                raise ValueError(f"El producto '{item['product_name']}' ya no existe en inventario.")

            requires_inventory = bool(row[2]) if has_inventory_flag else True
            if requires_inventory:
                before = _qty(row[0])
                after = _qty(before + item["quantity"])
                connection.execute(
                    "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
                    (after, now, item["inventory_item_id"]),
                )
                connection.execute(
                    """
                    INSERT INTO inventory_movements
                        (inventory_item_id, movement_type, quantity,
                         stock_before, stock_after, reference, created_by, created_at)
                    VALUES (?, 'ENTRADA', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["inventory_item_id"], item["quantity"], before, after,
                        f"Devolución POS {sale['operation_number']}", changed_by, now,
                    ),
                )
            connection.execute(
                """
                INSERT INTO normal_sale_return_items
                    (return_id, original_sale_item_id, inventory_item_id,
                     sku, product_name, quantity, unit_price, line_total, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    return_id, item["sale_item_id"], item["inventory_item_id"],
                    item["sku"], item["product_name"], item["quantity"],
                    item["unit_price"], item["line_total"], now,
                ),
            )

        closed = financial_service.close_operation(
            operation.id,
            closed_by=changed_by,
            connection=connection,
        )

        if connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_log'"
        ).fetchone():
            audit_service.log_event(
                user_id=changed_by,
                module="POS_NORMAL",
                entity_type="FINANCIAL_OPERATION",
                entity_id=closed.id,
                action="REFUND",
                old_value={"operation_number": sale["operation_number"]},
                new_value={
                    "return_operation_number": closed.operation_number,
                    "amount": total,
                    "reason": reason,
                    "items": [
                        {"inventory_item_id": item["inventory_item_id"], "quantity": item["quantity"]}
                        for item in clean
                    ],
                },
                reference=sale["operation_number"],
                reason=reason,
                connection=connection,
            )

        connection.execute(f"RELEASE SAVEPOINT {savepoint}")
        if owns:
            connection.commit()
        return {
            "operation": closed,
            "original_operation_number": sale["operation_number"],
            "total": total,
            "items": clean,
            "reason": reason,
        }
    except Exception:
        try:
            connection.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
            connection.execute(f"RELEASE SAVEPOINT {savepoint}")
        except Exception:
            # Conserva el error original; rollback total solo para conexión propia.
            if owns:
                connection.rollback()
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()
