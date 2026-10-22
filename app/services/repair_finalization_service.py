from dataclasses import dataclass

from app.database.database import get_connection
from app.models.cash_movement import CashMovement
from app.models.financial_operation import FinancialOperation
from app.models.financial_payment import FinancialPayment
from app.models.repair_pos import RepairPaymentLine, RepairPOSDraft
from app.services import financial_service
from app.services.inventory_service import PART_NONE, PART_INVENTORY, PART_EXTERNAL
from app.services.evidence_service import get_service_order_evidence_count
from app.services import repair_pos_service
from app.services import warranty_rule_service
from app.services.repair_type_service import (
    get_repair_type,
    get_repair_warranty_conditions,
)
from app.services.warranty_service import (
    WARRANTY_SOURCE_CUSTOM,
    WARRANTY_SOURCE_DEFAULT,
    apply_final_warranty,
)
from app.services import audit_service
from app.services import promotion_service
from app.services import commercial_rules_service
from app.services.service_order_service import (
    STATUS_ENTREGADO,
    STATUS_LISTO,
    get_service_order,
)


OPERATION_TYPE = "REPARACION"
CASH_IN = "INGRESO"
CASH_OUT = "SALIDA"


@dataclass
class RepairFinalizationResult:
    """Resultado del cierre comercial de una reparación."""

    service_order_id: int
    financial_operation_id: int
    operation_number: str
    status: str
    warranty_id: int | None
    warranty_days: int
    warranty_applies: bool
    total: float
    advance_recognized: float
    final_payment: float
    total_received: float
    total_change: float
    print_ticket: bool
    technical_pending: bool = True


def _money(value: float) -> float:
    return round(float(value or 0), 2)


def _source_for_rule(rule) -> str:
    if rule is None:
        return WARRANTY_SOURCE_DEFAULT
    if str(rule.code or "").upper() in {
        "PANTALLA",
        "BATERIA",
        "CENTRO_CARGA",
        "SOFTWARE",
        "DIAGNOSTICO",
    }:
        return WARRANTY_SOURCE_DEFAULT
    return WARRANTY_SOURCE_CUSTOM




def _automatic_warranty_note(repair_type_id, repair_variant_id, connection):
    """Describe la regla automática cuando proviene del catálogo explícito."""
    if repair_type_id is None:
        return "Garantía aplicada por configuración predeterminada."

    repair = get_repair_type(repair_type_id, connection=connection)
    if repair is None:
        return "Garantía aplicada por configuración predeterminada."

    if repair_variant_id is not None:
        variant = next((item for item in repair.variants if item.id == repair_variant_id), None)
        if variant is not None:
            return f"Regla automática por reparación: {repair.name} · variante: {variant.name}."

    return f"Regla automática por reparación: {repair.name}."


def _ensure_order_is_listo(connection, service_order_id: int):
    row = connection.execute(
        """
        SELECT
            id,
            folio,
            client_id,
            price,
            advance,
            balance,
            currency_code,
            failure_description,
            status,
            warranty_days,
            repair_type_id,
            repair_variant_id
        FROM service_orders
        WHERE id = ?
        """,
        (service_order_id,),
    ).fetchone()

    if row is None:
        raise ValueError("El expediente no existe.")

    if row[8] != STATUS_LISTO:
        raise ValueError(
            "La reparación solo puede cerrarse definitivamente cuando el expediente está LISTO."
        )

    return row


def _record_status_change(
    connection,
    service_order_id: int,
    changed_by: int | None,
    notes: str,
) -> None:
    connection.execute(
        """
        INSERT INTO service_order_status_history (
            service_order_id,
            status,
            changed_by,
            notes
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            service_order_id,
            STATUS_ENTREGADO,
            changed_by,
            notes,
        ),
    )


def finalize_repair(
    service_order_id: int,
    payment_lines: list[RepairPaymentLine] | None = None,
    discount: float = 0.0,
    promotion_id: int | None = None,
    fidelity_applied: bool = False,
    changed_by: int | None = None,
    print_ticket: bool = True,
    warranty_days_override: int | None = None,
    warranty_applies_override: bool | None = None,
    piece_source: str = PART_NONE,
    inventory_item_id: int | None = None,
    part_usages: list[dict] | None = None,
    technical_costs: list[dict] | None = None,
    technical_pricing_method: str = "DIRECT_COST",
    technical_profit_value: float = 0.0,
    technical_technician_user_id: int | None = None,
    technical_notes: str = "",
    connection=None,
) -> RepairFinalizationResult:
    """Cierra comercialmente una reparación de forma atómica.

    En una sola transacción:
    1. valida LISTO y el cobro;
    2. crea la operación financiera;
    3. registra pagos y movimientos de caja;
    4. cambia el expediente a ENTREGADO;
    5. crea la garantía oficial, si corresponde;
    6. cierra la operación financiera.

    Si cualquier paso falla, toda la operación se revierte.
    """

    # Fidelidad y promociones son beneficios alternativos: no se apilan.
    fidelity_discount = 0.0
    if fidelity_applied:
        preview_order = get_service_order(service_order_id, connection=connection)
        if preview_order is None or not preview_order.client_id:
            raise ValueError("Fidelidad requiere un cliente registrado en el expediente.")
        if not commercial_rules_service.get_fidelity_eligibility(
            preview_order.client_id, purchase_amount=_money(preview_order.price)
        ):
            raise ValueError("El cliente ya no cumple las condiciones de Fidelidad.")
        fidelity_discount = commercial_rules_service.calculate_fidelity_benefit(
            _money(preview_order.price)
        )
        if fidelity_discount <= 0:
            raise ValueError("Fidelidad está habilitada, pero no tiene un beneficio válido configurado.")
        if promotion_id is not None or _money(discount) > 0:
            raise ValueError("No se pueden combinar Fidelidad y una promoción en el mismo cobro.")

    # Primero validamos la captura temporal del POS. Esto no persiste nada.
    draft = repair_pos_service.prepare_repair_pos(
        service_order_id,
        payment_lines=payment_lines,
        discount=_money(discount + fidelity_discount),
        print_ticket=print_ticket,
        piece_source=piece_source,
        inventory_item_id=inventory_item_id,
        connection=connection,
    )

    if not draft.is_fully_paid:
        raise ValueError("La reparación no está completamente pagada.")

    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()

    savepoint_created = False
    try:
        # Si la conexión externa todavía no tiene transacción, iniciarla
        # explícitamente: liberar un savepoint exterior confirmaría los cambios
        # en SQLite y quitaría al llamador el control de la transacción.
        if not owns_connection and not connection.in_transaction:
            connection.execute("BEGIN")
        connection.execute("SAVEPOINT repair_finalization")
        savepoint_created = True

        order = _ensure_order_is_listo(connection, service_order_id)

        # Revalidamos importes contra la fila que será actualizada dentro
        # de esta misma transacción, evitando cerrar un expediente cambiado
        # mientras el POS estaba abierto.
        subtotal = _money(order[3])
        advance = _money(order[4])
        currency_code = (order[6] or "MXN").strip().upper()

        if _money(draft.subtotal) != subtotal:
            raise ValueError("El precio de la reparación cambió mientras el POS estaba abierto.")

        if _money(draft.advance_recognized) != advance:
            raise ValueError("El anticipo del expediente cambió mientras el POS estaba abierto.")

        if draft.currency_code != currency_code:
            raise ValueError("La moneda del expediente cambió mientras el POS estaba abierto.")

        total = _money(draft.total)
        balance_due = _money(total - advance)

        if _money(draft.balance_due) != balance_due:
            raise ValueError("El saldo de la reparación cambió mientras el POS estaba abierto.")

        if draft.total_applied + 0.005 < balance_due:
            raise ValueError("El pago es insuficiente para liquidar la reparación.")

        if _money(discount) > 0 and promotion_id is None and not fidelity_applied:
            raise ValueError(
                "El descuento promocional debe provenir de una promoción elegible."
            )

        if fidelity_applied:
            if not order[2] or not commercial_rules_service.get_fidelity_eligibility(
                order[2], purchase_amount=subtotal, connection=connection
            ):
                raise ValueError("El cliente ya no cumple las condiciones de Fidelidad.")
            expected_fidelity_discount = commercial_rules_service.calculate_fidelity_benefit(subtotal)
            if expected_fidelity_discount <= 0 or abs(expected_fidelity_discount - fidelity_discount) > 0.005:
                raise ValueError("El beneficio de Fidelidad cambió mientras el POS estaba abierto.")
        elif fidelity_discount > 0:
            raise ValueError("El beneficio de Fidelidad no fue confirmado para este cobro.")

        if promotion_id is not None:
            eligible = (
                promotion_service.get_eligible_promotions(
                    order[2],
                    purchase_amount=subtotal,
                    connection=connection,
                )
                if order[2]
                else []
            )
            promotion = next(
                (item for item in eligible if item.id == promotion_id),
                None,
            )
            if promotion is None:
                raise ValueError(
                    "La promoción seleccionada ya no es elegible para este cliente."
                )
            expected_discount = promotion_service.calculate_discount(
                promotion,
                subtotal,
            )
            if abs(expected_discount - _money(discount)) > 0.005:
                raise ValueError(
                    "El beneficio de la promoción cambió mientras el POS estaba abierto."
                )

        operation = financial_service.create_operation(
            FinancialOperation(
                operation_type=OPERATION_TYPE,
                service_order_id=service_order_id,
                client_id=order[2],
                currency_code=currency_code,
                subtotal=subtotal,
                discount=_money(draft.discount),
                total=total,
                advance_recognized=advance,
                final_payment=balance_due,
                total_paid=_money(total),
                created_by=changed_by,
            ),
            connection,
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

            # Caja registra lo efectivamente recibido. El cambio entregado
            # se registra como salida para que el corte pueda cuadrar.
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

        connection.execute(
            """
            UPDATE service_orders
            SET
                status = ?,
                balance = 0,
                payment_method = ?,
                delivered_at = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                STATUS_ENTREGADO,
                "MIXTO" if len(draft.payments) > 1 else (
                    draft.payments[0].payment_method if draft.payments else "LIQUIDADO"
                ),
                now,
                now,
                service_order_id,
            ),
        )

        _record_status_change(
            connection,
            service_order_id,
            changed_by,
            f"Cierre definitivo de reparación. Operación {operation.operation_number}.",
        )

        # C3: la evidencia faltante se determina dentro de la misma
        # transacción del cierre. La marca es histórica y no se recalcula.
        evidence_count = get_service_order_evidence_count(
            service_order_id,
            connection=connection,
        )
        if evidence_count == 0:
            connection.execute(
                """
                UPDATE service_orders
                SET final_evidence_missing = 1
                WHERE id = ? AND final_evidence_missing = 0
                """,
                (service_order_id,),
            )

        if warranty_days_override is not None:
            warranty_days = max(int(warranty_days_override), 0)
            warranty_applies = (
                bool(warranty_applies_override)
                if warranty_applies_override is not None
                else warranty_days > 0
            )
            rule = None
        else:
            rule, warranty_days, warranty_applies = (
                warranty_rule_service.resolve_warranty_for_service(
                    order[7] or "",
                    fallback_days=max(int(order[9] or 0), 0),
                    connection=connection,
                    repair_type_id=order[10],
                    repair_variant_id=order[11],
                )
            )

        warranty = None
        configured_conditions = ""
        if order[10]:
            configured_conditions = get_repair_warranty_conditions(
                repair_type_id=order[10],
                variant_id=order[11],
                connection=connection,
            )

        if warranty_applies and warranty_days > 0:
            warranty_notes = (
                (
                    "Garantía ajustada manualmente desde el POS para esta venta."
                    + (
                        f"\\n\\nCondiciones: {configured_conditions}"
                        if configured_conditions
                        else ""
                    )
                )
                if warranty_days_override is not None
                else (
                    configured_conditions
                    or (
                        f"Regla automática: {rule.code}"
                        if rule is not None
                        else _automatic_warranty_note(
                            repair_type_id=order[10],
                            repair_variant_id=order[11],
                            connection=connection,
                        )
                    )
                )
            )
            labor_warranty_days = warranty_days
            piece_warranty_days = warranty_days
            if piece_source == PART_EXTERNAL:
                # La pieza del cliente no recibe garantía de pieza del taller.
                # La garantía de mano de obra se mantiene según la regla aplicada.
                piece_warranty_days = 0
                warranty_notes += (
                    "\n\nPieza proporcionada por el cliente. "
                    "La garantía, si aplica, cubre únicamente la mano de obra. "
                    "El cliente asume la responsabilidad por defectos de fábrica de la pieza."
                )

            warranty = apply_final_warranty(
                service_order_id=service_order_id,
                warranty_days=warranty_days,
                labor_warranty_days=labor_warranty_days,
                piece_warranty_days=piece_warranty_days,
                source=_source_for_rule(rule),
                notes=warranty_notes,
                connection=connection,
            )

        # Sincronizamos el resumen del expediente con la garantía que acaba
        # de quedar oficialmente registrada. La fecha exacta vive en
        # service_order_warranties, pero warranty_days debe quedar disponible
        # también en el expediente para búsquedas, listados y compatibilidad.
        connection.execute(
            """
            UPDATE service_orders
            SET warranty_days = ?
            WHERE id = ?
            """,
            (warranty_days if warranty_applies else 0, service_order_id),
        )

        # Conserva esta selección incluso si el servicio no tiene garantía,
        # porque la advertencia también debe aparecer en el ticket.
        order_columns = {
            column[1]
            for column in connection.execute(
                "PRAGMA table_info(service_orders)"
            ).fetchall()
        }
        if "customer_provided_piece" in order_columns:
            connection.execute(
                "UPDATE service_orders SET customer_provided_piece = ? WHERE id = ?",
                (1 if piece_source == PART_EXTERNAL else 0, service_order_id),
            )

        closed_operation = financial_service.close_operation(
            operation.id,
            closed_by=changed_by,
            connection=connection,
        )

        if promotion_id is not None:
            promotion_service.record_promotion_application(
                promotion_id,
                order[2],
                closed_operation.id,
                _money(discount),
                connection=connection,
            )

        if fidelity_applied:
            fidelity_config = commercial_rules_service.get_fidelity_config()
            connection.execute(
                """
                INSERT INTO fidelity_applications (
                    client_id, financial_operation_id, benefit_type,
                    benefit_value, discount_amount
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    order[2],
                    closed_operation.id,
                    fidelity_config.benefit_type,
                    fidelity_config.benefit_value,
                    _money(fidelity_discount),
                ),
            )

        audit_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_log'"
        ).fetchone()
        if audit_table:
            audit_service.log_event(
                user_id=changed_by,
                module="REPARACION",
                entity_type="SERVICE_ORDER",
                entity_id=service_order_id,
                action="REPAIR_CLOSE",
                new_value={
                    "status": STATUS_ENTREGADO,
                    "operation_number": closed_operation.operation_number,
                    "total": total,
                    "warranty_days": warranty_days if warranty_applies else 0,
                },
                reference=closed_operation.operation_number,
                connection=connection,
            )
            if warranty_days_override is not None:
                audit_service.log_event(
                    user_id=changed_by,
                    module="GARANTIAS",
                    entity_type="SERVICE_ORDER",
                    entity_id=service_order_id,
                    action="WARRANTY_OVERRIDE",
                    old_value={
                        "days": int(order[9] or 0),
                    },
                    new_value={
                        "days": warranty_days,
                        "applies": warranty_applies,
                    },
                    reference=closed_operation.operation_number,
                    reason="Override de garantía aplicado durante el cierre.",
                    connection=connection,
                )

        connection.execute("RELEASE SAVEPOINT repair_finalization")
        savepoint_created = False
        if owns_connection:
            connection.commit()

        return RepairFinalizationResult(
            service_order_id=service_order_id,
            financial_operation_id=closed_operation.id,
            operation_number=closed_operation.operation_number,
            status=STATUS_ENTREGADO,
            warranty_id=warranty.id if warranty else None,
            warranty_days=warranty_days if warranty_applies else 0,
            warranty_applies=bool(warranty_applies and warranty_days > 0),
            total=total,
            advance_recognized=advance,
            final_payment=balance_due,
            total_received=_money(draft.total_received_base),
            total_change=_money(draft.total_change_base),
            print_ticket=bool(print_ticket),
            technical_pending=True,
        )

    except Exception:
        if savepoint_created:
            connection.execute("ROLLBACK TO SAVEPOINT repair_finalization")
            connection.execute("RELEASE SAVEPOINT repair_finalization")
            savepoint_created = False
        if owns_connection:
            connection.rollback()
        raise

    finally:
        if owns_connection:
            connection.close()
