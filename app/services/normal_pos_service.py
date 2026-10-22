from dataclasses import dataclass

from app.database.database import get_connection
from app.models.cash_movement import CashMovement
from app.models.financial_operation import FinancialOperation
from app.models.financial_payment import FinancialPayment
from app.models.repair_pos import RepairPaymentLine
from app.services import audit_service, commercial_rules_service, financial_service, repair_pos_service
from app.services.currency_service import get_main_currency
from app.services.inventory_service import get_inventory_item


OPERATION_TYPE = "VENTA"
CASH_IN = "INGRESO"
CASH_OUT = "SALIDA"


@dataclass
class NormalSaleDraft:
    client_id: int | None
    currency_code: str
    subtotal: float
    total: float
    items: list[dict]
    payments: list[RepairPaymentLine]
    total_applied: float
    total_received_base: float
    total_change_base: float
    print_ticket: bool
    notes: str = ""
    discount: float = 0.0
    fidelity_applied: bool = False

    @property
    def is_fully_paid(self):
        return self.total_applied + 0.005 >= self.total


def _money(value):
    return round(float(value or 0), 2)


def _clean_items(items):
    clean = []
    for source in list(items or []):
        item_id = source.get("inventory_item_id")
        quantity = round(float(source.get("quantity", 0) or 0), 3)
        if item_id is None:
            raise ValueError("Cada línea requiere un producto.")
        if quantity <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")

        item = get_inventory_item(int(item_id))
        if item is None or not item.active:
            raise ValueError("El producto seleccionado no existe o está inactivo.")
        if item.requires_inventory and item.stock < quantity:
            raise ValueError(
                f"No hay existencia suficiente de '{item.name}'."
            )

        sale_price = _money(item.sale_price)
        if sale_price <= 0:
            raise ValueError(
                f"El producto '{item.name}' no tiene precio de venta configurado."
            )

        clean.append({
            "inventory_item_id": item.id,
            "sku": item.sku,
            "product_name": item.name,
            "quantity": quantity,
            "unit_price": sale_price,
            "unit_cost": _money(item.unit_cost),
            "requires_inventory": bool(item.requires_inventory),
            "line_total": _money(sale_price * quantity),
        })

    if not clean:
        raise ValueError("Agrega al menos un producto.")

    return clean


def prepare_normal_sale(
    items,
    *,
    client_id=None,
    payment_lines=None,
    print_ticket=True,
    notes="",
    fidelity_applied=False,
    connection=None,
):
    base_currency = get_main_currency()
    clean_items = []

    owns = connection is None
    if owns:
        connection = get_connection()

    try:
        for source in list(items or []):
            item_id = source.get("inventory_item_id")
            quantity = round(float(source.get("quantity", 0) or 0), 3)
            if item_id is None:
                raise ValueError("Cada línea requiere un producto.")
            if quantity <= 0:
                raise ValueError("La cantidad debe ser mayor que cero.")

            inventory_columns = {
                column[1]
                for column in connection.execute("PRAGMA table_info(inventory_items)").fetchall()
            }
            has_inventory_flag = "requires_inventory" in inventory_columns
            select_inventory_flag = ", requires_inventory" if has_inventory_flag else ""
            row = connection.execute(
                f"""
                SELECT id, sku, name, stock, unit_cost, sale_price, active
                       {select_inventory_flag}
                FROM inventory_items
                WHERE id = ?
                """,
                (int(item_id),),
            ).fetchone()
            if row is None or not row[6]:
                raise ValueError("El producto seleccionado no existe o está inactivo.")
            requires_inventory = bool(row[7]) if has_inventory_flag else True
            if requires_inventory and float(row[3] or 0) < quantity:
                raise ValueError(
                    f"No hay existencia suficiente de '{row[2]}'."
                )

            sale_price = _money(row[5])
            if sale_price <= 0:
                raise ValueError(
                    f"El producto '{row[2]}' no tiene precio de venta configurado."
                )

            clean_items.append({
                "inventory_item_id": row[0],
                "sku": row[1] or "",
                "product_name": row[2] or "",
                "quantity": quantity,
                "unit_price": sale_price,
                "unit_cost": _money(row[4]),
                "requires_inventory": requires_inventory,
                "line_total": _money(sale_price * quantity),
            })

        if not clean_items:
            raise ValueError("Agrega al menos un producto.")

        subtotal = _money(sum(item["line_total"] for item in clean_items))
        discount = 0.0
        if fidelity_applied:
            if client_id is None:
                raise ValueError("Fidelidad requiere seleccionar un cliente registrado.")
            if not commercial_rules_service.get_fidelity_eligibility(
                client_id, purchase_amount=subtotal, connection=connection
            ):
                raise ValueError("El cliente ya no cumple las condiciones de Fidelidad.")
            discount = commercial_rules_service.calculate_fidelity_benefit(subtotal)
            if discount <= 0:
                raise ValueError("Fidelidad está desactivada o no tiene un beneficio válido.")

        total = _money(max(0.0, subtotal - discount))
        lines = list(payment_lines or [])
        if lines:
            allocated, applied, received, change = repair_pos_service._allocate_payments(
                lines,
                total,
                base_currency,
            )
        else:
            allocated, applied, received, change = [], 0.0, 0.0, 0.0

        return NormalSaleDraft(
            client_id=client_id,
            currency_code=base_currency,
            subtotal=subtotal,
            total=total,
            items=clean_items,
            payments=allocated,
            total_applied=applied,
            total_received_base=received,
            total_change_base=change,
            print_ticket=bool(print_ticket),
            notes=(notes or "").strip(),
            discount=discount,
            fidelity_applied=bool(fidelity_applied),
        )
    finally:
        if owns:
            connection.close()


def finalize_normal_sale(
    items,
    *,
    client_id=None,
    payment_lines=None,
    changed_by=None,
    print_ticket=True,
    notes="",
    fidelity_applied=False,
    connection=None,
):
    owns = connection is None
    if owns:
        connection = get_connection()

    savepoint_created = False
    try:
        # SAVEPOINT por sí solo inicia una transacción implícita; al liberar
        # el savepoint exterior SQLite la confirma. Si la conexión es del
        # llamador y todavía no tiene transacción, abrimos una para conservar
        # el control transaccional del lado llamador.
        if not owns and not connection.in_transaction:
            connection.execute("BEGIN")
        connection.execute("SAVEPOINT normal_sale_finalize")
        savepoint_created = True

        draft = prepare_normal_sale(
            items,
            client_id=client_id,
            payment_lines=payment_lines,
            print_ticket=print_ticket,
            notes=notes,
            fidelity_applied=fidelity_applied,
            connection=connection,
        )
        if not draft.is_fully_paid:
            raise ValueError("La venta no está completamente pagada.")

        operation = financial_service.create_operation(
            FinancialOperation(
                operation_type=OPERATION_TYPE,
                service_order_id=None,
                client_id=client_id,
                currency_code=draft.currency_code,
                subtotal=draft.subtotal,
                discount=draft.discount,
                total=draft.total,
                advance_recognized=0,
                final_payment=draft.total,
                total_paid=draft.total,
                created_by=changed_by,
            ),
            connection,
        )

        if draft.notes:
            notes_columns = connection.execute(
                "PRAGMA table_info(financial_operations)"
            ).fetchall()
            if any(row[1] == "notes" for row in notes_columns):
                connection.execute(
                    "UPDATE financial_operations SET notes = ? WHERE id = ?",
                    (draft.notes, operation.id),
                )

        for line in draft.payments:
            financial_service.add_payment(
                FinancialPayment(
                    financial_operation_id=operation.id,
                    payment_method=line.payment_method,
                    currency_code=line.currency_code,
                    received_amount=_money(line.received_amount),
                    applied_amount=_money(line.applied_amount),
                    exchange_rate=float(line.exchange_rate),
                    reference=line.reference,
                ),
                connection,
            )
            financial_service.create_cash_movement(
                CashMovement(
                    financial_operation_id=operation.id,
                    movement_type=CASH_IN,
                    payment_method=line.payment_method,
                    currency_code=line.currency_code,
                    amount=_money(line.received_amount),
                    reference=line.reference,
                    created_by=changed_by,
                ),
                connection,
            )
            if line.change_amount > 0:
                financial_service.create_cash_movement(
                    CashMovement(
                        financial_operation_id=operation.id,
                        movement_type=CASH_OUT,
                        payment_method=line.payment_method,
                        currency_code=line.currency_code,
                        amount=_money(line.change_amount),
                        reference=f"CAMBIO {operation.operation_number}",
                        created_by=changed_by,
                    ),
                    connection,
                )

        now = __import__("datetime").datetime.now().isoformat(timespec="seconds")

        for item in draft.items:
            inventory_columns = {
                column[1]
                for column in connection.execute("PRAGMA table_info(inventory_items)").fetchall()
            }
            has_inventory_flag = "requires_inventory" in inventory_columns
            select_inventory_flag = ", requires_inventory" if has_inventory_flag else ""
            row = connection.execute(
                f"""
                SELECT stock, active, sku, name, unit_cost, sale_price
                       {select_inventory_flag}
                FROM inventory_items
                WHERE id = ?
                """,
                (item["inventory_item_id"],),
            ).fetchone()
            if row is None or not row[1]:
                raise ValueError("Un producto dejó de estar disponible.")
            requires_inventory = bool(row[6]) if has_inventory_flag else True
            stock_before = float(row[0] or 0)
            stock_after = stock_before
            if requires_inventory:
                if stock_before < item["quantity"]:
                    raise ValueError(
                        f"No hay existencia suficiente de '{item['product_name']}'."
                    )
                stock_after = round(stock_before - item["quantity"], 3)
                connection.execute(
                    """
                    UPDATE inventory_items
                    SET stock = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (stock_after, now, item["inventory_item_id"]),
                )
                connection.execute(
                    """
                    INSERT INTO inventory_movements
                        (inventory_item_id, movement_type, quantity,
                         stock_before, stock_after, reference, created_by, created_at)
                    VALUES (?, 'SALIDA', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["inventory_item_id"],
                        item["quantity"],
                        stock_before,
                        stock_after,
                        f"Venta POS {operation.operation_number}",
                        changed_by,
                        now,
                    ),
                )

            connection.execute(
                """
                INSERT INTO normal_sale_items
                    (financial_operation_id, inventory_item_id, sku,
                     product_name, quantity, unit_price, unit_cost,
                     line_total, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    operation.id,
                    item["inventory_item_id"],
                    item["sku"],
                    item["product_name"],
                    item["quantity"],
                    item["unit_price"],
                    item["unit_cost"],
                    item["line_total"],
                    now,
                ),
            )

        closed = financial_service.close_operation(
            operation.id,
            closed_by=changed_by,
            connection=connection,
        )

        if draft.fidelity_applied:
            config = commercial_rules_service.get_fidelity_config()
            connection.execute(
                """
                INSERT INTO fidelity_applications (
                    client_id, financial_operation_id,
                    benefit_type, benefit_value, discount_amount
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    client_id,
                    closed.id,
                    config.benefit_type,
                    config.benefit_value,
                    _money(draft.discount),
                ),
            )

        audit_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_log'"
        ).fetchone()
        if audit_table:
            audit_service.log_event(
                user_id=changed_by,
                module="POS_NORMAL",
                entity_type="FINANCIAL_OPERATION",
                entity_id=closed.id,
                action="SALE_CLOSE",
                new_value={
                    "operation_number": closed.operation_number,
                    "total": closed.total,
                    "items": [
                        {
                            "inventory_item_id": item["inventory_item_id"],
                            "quantity": item["quantity"],
                            "unit_price": item["unit_price"],
                        }
                        for item in draft.items
                    ],
                },
                reference=closed.operation_number,
                connection=connection,
            )

        connection.execute("RELEASE SAVEPOINT normal_sale_finalize")
        savepoint_created = False
        if owns:
            connection.commit()

        return {
            "operation": closed,
            "items": draft.items,
            "total_received": draft.total_received_base,
            "total_change": draft.total_change_base,
            "print_ticket": draft.print_ticket,
        }
    except Exception:
        if savepoint_created:
            connection.execute("ROLLBACK TO SAVEPOINT normal_sale_finalize")
            connection.execute("RELEASE SAVEPOINT normal_sale_finalize")
            savepoint_created = False
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()
