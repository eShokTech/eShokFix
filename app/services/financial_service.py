from datetime import datetime

from app.database.database import get_connection
from app.models.cash_movement import CashMovement
from app.models.financial_operation import FinancialOperation
from app.models.financial_payment import FinancialPayment


OPERATION_OPEN = "OPEN"
OPERATION_CLOSED = "CLOSED"
OPERATION_CANCELLED = "CANCELLED"


def _row_to_operation(row) -> FinancialOperation:
    return FinancialOperation(
        id=row[0], operation_number=row[1], operation_type=row[2],
        service_order_id=row[3], client_id=row[4], currency_code=row[5] or "MXN",
        subtotal=float(row[6] or 0), discount=float(row[7] or 0),
        total=float(row[8] or 0), advance_recognized=float(row[9] or 0),
        final_payment=float(row[10] or 0), total_paid=float(row[11] or 0),
        status=row[12] or OPERATION_OPEN, created_by=row[13], closed_by=row[14],
        created_at=row[15] or "", closed_at=row[16] or "",
    )


def _row_to_payment(row) -> FinancialPayment:
    return FinancialPayment(
        id=row[0], financial_operation_id=row[1], payment_method=row[2] or "",
        currency_code=row[3] or "MXN", received_amount=float(row[4] or 0),
        applied_amount=float(row[5] or 0), exchange_rate=float(row[6] or 1),
        reference=row[7] or "", created_at=row[8] or "",
    )


def _row_to_cash_movement(row) -> CashMovement:
    return CashMovement(
        id=row[0], financial_operation_id=row[1], movement_type=row[2] or "",
        payment_method=row[3] or "", currency_code=row[4] or "MXN",
        amount=float(row[5] or 0), reference=row[6] or "", created_by=row[7],
        created_at=row[8] or "",
    )


def create_operation(operation: FinancialOperation, connection=None) -> FinancialOperation:
    """Crea una operación financiera abierta. No cierra ni cobra por sí sola."""
    if not operation.operation_type.strip():
        raise ValueError("El tipo de operación es obligatorio.")
    if operation.total < 0 or operation.subtotal < 0 or operation.discount < 0:
        raise ValueError("Los importes financieros no pueden ser negativos.")

    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()

    try:
        operation_number = (operation.operation_number or "").strip()
        if not operation_number:
            operation_number = next_operation_number(operation.operation_type, connection)
            operation.operation_number = operation_number

        cursor = connection.execute(
            """
            INSERT INTO financial_operations (
                operation_number, operation_type, service_order_id, client_id,
                currency_code, subtotal, discount, total, advance_recognized,
                final_payment, total_paid, status, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                operation_number, operation.operation_type.strip(),
                operation.service_order_id, operation.client_id,
                (operation.currency_code or "MXN").strip().upper(),
                operation.subtotal, operation.discount, operation.total,
                operation.advance_recognized, operation.final_payment,
                operation.total_paid, operation.status or OPERATION_OPEN,
                operation.created_by,
            ),
        )
        operation.id = cursor.lastrowid
        if owns_connection:
            connection.commit()
        return get_operation(operation.id, connection)
    except Exception:
        if owns_connection:
            connection.rollback()
        raise
    finally:
        if owns_connection:
            connection.close()


def get_operation(operation_id: int, connection=None) -> FinancialOperation | None:
    if operation_id is None:
        return None
    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT id, operation_number, operation_type, service_order_id,
                   client_id, currency_code, subtotal, discount, total,
                   advance_recognized, final_payment, total_paid, status,
                   created_by, closed_by, created_at, closed_at
            FROM financial_operations WHERE id = ?
            """, (operation_id,),
        ).fetchone()
        return None if row is None else _row_to_operation(row)
    finally:
        if owns_connection:
            connection.close()


def add_payment(payment: FinancialPayment, connection=None) -> FinancialPayment:
    if payment.financial_operation_id is None:
        raise ValueError("La operación financiera es obligatoria.")
    if not payment.payment_method.strip():
        raise ValueError("El método de pago es obligatorio.")
    if payment.received_amount < 0 or payment.applied_amount < 0:
        raise ValueError("Los importes del pago no pueden ser negativos.")
    if payment.exchange_rate <= 0:
        raise ValueError("El tipo de cambio debe ser mayor que cero.")

    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()
    try:
        exists = connection.execute(
            "SELECT 1 FROM financial_operations WHERE id = ?",
            (payment.financial_operation_id,),
        ).fetchone()
        if exists is None:
            raise ValueError("La operación financiera no existe.")

        cursor = connection.execute(
            """
            INSERT INTO financial_payments (
                financial_operation_id, payment_method, currency_code,
                received_amount, applied_amount, exchange_rate, reference
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payment.financial_operation_id, payment.payment_method.strip(),
                (payment.currency_code or "MXN").strip().upper(),
                payment.received_amount, payment.applied_amount,
                payment.exchange_rate, payment.reference.strip() or None,
            ),
        )
        payment.id = cursor.lastrowid
        if owns_connection:
            connection.commit()
        row = connection.execute(
            """
            SELECT id, financial_operation_id, payment_method, currency_code,
                   received_amount, applied_amount, exchange_rate, reference, created_at
            FROM financial_payments WHERE id = ?
            """, (payment.id,),
        ).fetchone()
        return _row_to_payment(row)
    except Exception:
        if owns_connection:
            connection.rollback()
        raise
    finally:
        if owns_connection:
            connection.close()


def get_operation_payments(operation_id: int, connection=None) -> list[FinancialPayment]:
    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT id, financial_operation_id, payment_method, currency_code,
                   received_amount, applied_amount, exchange_rate, reference, created_at
            FROM financial_payments
            WHERE financial_operation_id = ? ORDER BY id ASC
            """, (operation_id,),
        ).fetchall()
        return [_row_to_payment(row) for row in rows]
    finally:
        if owns_connection:
            connection.close()


def create_cash_movement(movement: CashMovement, connection=None) -> CashMovement:
    if not movement.movement_type.strip():
        raise ValueError("El tipo de movimiento es obligatorio.")
    if movement.amount < 0:
        raise ValueError("El movimiento de caja no puede ser negativo.")

    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()
    try:
        cursor = connection.execute(
            """
            INSERT INTO cash_movements (
                financial_operation_id, movement_type, payment_method,
                currency_code, amount, reference, created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                movement.financial_operation_id, movement.movement_type.strip(),
                movement.payment_method.strip() or None,
                (movement.currency_code or "MXN").strip().upper(),
                movement.amount, movement.reference.strip() or None,
                movement.created_by,
            ),
        )
        movement.id = cursor.lastrowid
        if owns_connection:
            connection.commit()
        row = connection.execute(
            """
            SELECT id, financial_operation_id, movement_type, payment_method,
                   currency_code, amount, reference, created_by, created_at
            FROM cash_movements WHERE id = ?
            """, (movement.id,),
        ).fetchone()
        return _row_to_cash_movement(row)
    except Exception:
        if owns_connection:
            connection.rollback()
        raise
    finally:
        if owns_connection:
            connection.close()


def next_operation_number(operation_type: str, connection=None) -> str:
    """Genera un folio legible y prácticamente único, sin depender de COUNT(*)."""
    prefix = (operation_type or "OP").strip().upper()[:6] or "OP"
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    return f"{prefix}-{timestamp}"


def close_operation(
    operation_id: int,
    closed_by: int | None = None,
    connection=None,
) -> FinancialOperation:
    """Cierra una operación financiera ya liquidada dentro de la transacción actual."""
    if operation_id is None:
        raise ValueError("La operación financiera es obligatoria.")

    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT status, total, total_paid
            FROM financial_operations
            WHERE id = ?
            """,
            (operation_id,),
        ).fetchone()

        if row is None:
            raise ValueError("La operación financiera no existe.")

        if row[0] == OPERATION_CLOSED:
            return get_operation(operation_id, connection)

        if row[0] != OPERATION_OPEN:
            raise ValueError("La operación financiera no está abierta.")

        if float(row[2] or 0) + 0.005 < float(row[1] or 0):
            raise ValueError("La operación financiera no está completamente pagada.")

        now = datetime.now().isoformat(timespec="seconds")

        connection.execute(
            """
            UPDATE financial_operations
            SET
                status = ?,
                closed_by = ?,
                closed_at = ?
            WHERE id = ?
            """,
            (OPERATION_CLOSED, closed_by, now, operation_id),
        )

        if owns_connection:
            connection.commit()

        operation = get_operation(operation_id, connection)

        if operation is None:
            raise RuntimeError("La operación fue cerrada pero no pudo recuperarse.")

        return operation

    except Exception:
        if owns_connection:
            connection.rollback()
        raise

    finally:
        if owns_connection:
            connection.close()



def get_reversal(operation_id: int, connection=None) -> FinancialOperation | None:
    """Devuelve el reverso asociado a una operación, si existe."""
    if operation_id is None:
        return None

    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT f.id, f.operation_number, f.operation_type, f.service_order_id,
                   f.client_id, f.currency_code, f.subtotal, f.discount, f.total,
                   f.advance_recognized, f.final_payment, f.total_paid, f.status,
                   f.created_by, f.closed_by, f.created_at, f.closed_at
            FROM financial_operation_reversals r
            JOIN financial_operations f
              ON f.id = r.reversal_operation_id
            WHERE r.original_operation_id = ?
            """,
            (operation_id,),
        ).fetchone()
        return None if row is None else _row_to_operation(row)
    finally:
        if owns_connection:
            connection.close()


def reverse_operation(
    operation_id: int,
    *,
    reversed_by: int | None = None,
    reason: str = "",
    connection=None,
) -> FinancialOperation:
    """
    Crea una operación compensatoria para una operación financiera cerrada.

    La operación original nunca se modifica. El reverso conserva el importe,
    cliente, moneda, pagos y movimientos de caja, invirtiendo únicamente el
    sentido de los movimientos monetarios.
    """
    if operation_id is None:
        raise ValueError("La operación financiera es obligatoria.")

    reason = (reason or "").strip()
    if not reason:
        raise ValueError("El motivo del reverso es obligatorio.")

    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT id, operation_number, operation_type, service_order_id,
                   client_id, currency_code, subtotal, discount, total,
                   advance_recognized, final_payment, total_paid, status,
                   created_by, closed_by, created_at, closed_at
            FROM financial_operations
            WHERE id = ?
            """,
            (operation_id,),
        ).fetchone()

        if row is None:
            raise ValueError("La operación financiera no existe.")

        original = _row_to_operation(row)

        if original.status != OPERATION_CLOSED:
            raise ValueError("Solo se pueden reversar operaciones cerradas.")

        if original.operation_type in {"REVERSAL", "DEVOLUCION"}:
            raise ValueError("Una operación compensatoria no puede volver a reversarse.")

        existing = get_reversal(operation_id, connection)
        if existing is not None:
            raise ValueError(
                f"La operación ya tiene un reverso registrado: {existing.operation_number}."
            )

        # El reverso conserva el importe como valor positivo. Su naturaleza
        # compensatoria queda determinada por su tipo y por los movimientos
        # de caja invertidos.
        reversal = create_operation(
            FinancialOperation(
                operation_type="REVERSAL",
                service_order_id=original.service_order_id,
                client_id=original.client_id,
                currency_code=original.currency_code,
                subtotal=original.subtotal,
                discount=original.discount,
                total=original.total,
                advance_recognized=original.advance_recognized,
                final_payment=original.final_payment,
                total_paid=original.total_paid,
                created_by=reversed_by,
            ),
            connection,
        )

        payments = connection.execute(
            """
            SELECT payment_method, currency_code, received_amount,
                   applied_amount, exchange_rate, reference
            FROM financial_payments
            WHERE financial_operation_id = ?
            ORDER BY id
            """,
            (operation_id,),
        ).fetchall()

        for payment in payments:
            add_payment(
                FinancialPayment(
                    financial_operation_id=reversal.id,
                    payment_method=payment[0],
                    currency_code=payment[1],
                    received_amount=float(payment[2] or 0),
                    applied_amount=float(payment[3] or 0),
                    exchange_rate=float(payment[4] or 1),
                    reference=(
                        f"REVERSO {original.operation_number}"
                        if not payment[5]
                        else f"REVERSO {original.operation_number}: {payment[5]}"
                    ),
                ),
                connection,
            )

        movements = connection.execute(
            """
            SELECT movement_type, payment_method, currency_code,
                   amount, reference
            FROM cash_movements
            WHERE financial_operation_id = ?
            ORDER BY id
            """,
            (operation_id,),
        ).fetchall()

        inverse = {
            "INGRESO": "SALIDA",
            "SALIDA": "INGRESO",
        }

        for movement in movements:
            movement_type = inverse.get((movement[0] or "").upper())
            if movement_type is None:
                raise ValueError(
                    f"No se puede reversar el movimiento de caja '{movement[0]}'."
                )

            create_cash_movement(
                CashMovement(
                    financial_operation_id=reversal.id,
                    movement_type=movement_type,
                    payment_method=movement[1] or "",
                    currency_code=movement[2] or original.currency_code,
                    amount=float(movement[3] or 0),
                    reference=f"REVERSO {original.operation_number}",
                    created_by=reversed_by,
                ),
                connection,
            )

        closed = close_operation(
            reversal.id,
            closed_by=reversed_by,
            connection=connection,
        )

        now = datetime.now().isoformat(timespec="seconds")
        connection.execute(
            """
            INSERT INTO financial_operation_reversals
                (original_operation_id, reversal_operation_id,
                 reason, created_by, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (original.id, closed.id, reason, reversed_by, now),
        )

        # La bitácora se integra aquí para que el reverso financiero nunca
        # quede registrado sin su trazabilidad administrativa.
        try:
            from app.services import audit_service
            audit_service.log_event(
                user_id=reversed_by,
                module="CAJA",
                entity_type="FINANCIAL_OPERATION",
                entity_id=original.id,
                action="REVERSAL",
                old_value={
                    "operation_number": original.operation_number,
                    "status": original.status,
                    "total": original.total,
                },
                new_value={
                    "reversal_operation_id": closed.id,
                    "reversal_operation_number": closed.operation_number,
                    "total": closed.total,
                },
                reference=original.operation_number,
                reason=reason,
                connection=connection,
            )
        except Exception:
            # Si la tabla de auditoría aún no existe en una instalación vieja,
            # no se rompe el motor financiero por ello.
            audit_table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_log'"
            ).fetchone()
            if audit_table:
                raise

        if owns_connection:
            connection.commit()

        return closed

    except Exception:
        if owns_connection:
            connection.rollback()
        raise

    finally:
        if owns_connection:
            connection.close()
