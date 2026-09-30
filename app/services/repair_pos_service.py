import json
from dataclasses import replace

from app.models.repair_pos import RepairPaymentLine, RepairPOSDraft
from app.services.config_service import get_setting, set_setting
from app.services.inventory_service import (
    PART_EXTERNAL,
    PART_INVENTORY,
    PART_NONE,
    validate_part_selection,
)
from app.services.currency_service import (
    get_enabled_currencies,
    get_exchange_rate,
    get_main_currency,
)
from app.services.service_order_service import STATUS_LISTO, get_service_order


PAYMENT_METHODS_SETTING = "payment_methods_enabled"
DEFAULT_PAYMENT_METHODS = ("EFECTIVO", "TARJETA", "TRANSFERENCIA", "OTRO")


def get_usd_exchange_rate() -> float:
    """Compatibilidad temporal para código/UI anterior al motor multimoneda."""
    return get_exchange_rate("USD")


def _money(value: float) -> float:
    return round(float(value or 0), 2)


def _cash_change(value: float) -> float:
    """Redondea el cambio a efectivo manejable por el cajero."""
    amount = _money(value)
    if amount <= 0:
        return 0.0

    whole = int(amount)
    cents = int(round((amount - whole) * 100))

    if cents == 0:
        return float(whole)
    if cents < 55:
        return _money(whole + 0.50)
    return _money(whole + 1.00)


def get_enabled_payment_methods() -> list[str]:
    raw = get_setting(PAYMENT_METHODS_SETTING, None)
    if not raw:
        return list(DEFAULT_PAYMENT_METHODS)
    try:
        values = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return list(DEFAULT_PAYMENT_METHODS)
    if not isinstance(values, list):
        return list(DEFAULT_PAYMENT_METHODS)
    methods = []
    for value in values:
        method = str(value).strip().upper()
        if method and method not in methods:
            methods.append(method)
    return methods or list(DEFAULT_PAYMENT_METHODS)


def set_enabled_payment_methods(methods: list[str]) -> list[str]:
    normalized = []
    for value in methods:
        method = str(value).strip().upper()
        if method and method not in normalized:
            normalized.append(method)
    if not normalized:
        raise ValueError("Debe existir al menos un método de pago habilitado.")
    set_setting(PAYMENT_METHODS_SETTING, json.dumps(normalized, ensure_ascii=False))
    return normalized


def _validate_payment_line(line: RepairPaymentLine, base_currency: str) -> None:
    method = (line.payment_method or "").strip().upper()
    currency = (line.currency_code or "").strip().upper()
    enabled_currencies = get_enabled_currencies()

    if not method:
        raise ValueError("El método de pago es obligatorio.")
    if method not in get_enabled_payment_methods():
        raise ValueError(f"El método de pago {method} no está habilitado.")
    if currency not in enabled_currencies:
        raise ValueError(f"La moneda {currency} no está habilitada para este negocio.")
    if base_currency not in enabled_currencies:
        raise ValueError(f"La moneda base {base_currency} no está habilitada.")
    if line.received_amount <= 0:
        raise ValueError("El importe recibido debe ser mayor que cero.")

    # Las monedas distintas de la moneda base solo se aceptan en efectivo.
    # Transferencias y tarjetas permanecen en la moneda base del negocio.
    if currency != base_currency and method != "EFECTIVO":
        raise ValueError(
            "Una moneda distinta de la moneda principal solo puede cobrarse en efectivo."
        )

    if method in {"TRANSFERENCIA", "TARJETA"} and not (line.reference or "").strip():
        raise ValueError(
            f"{method.title()} requiere una referencia."
        )

    configured_rate = get_exchange_rate(currency, base_currency)
    if abs(line.exchange_rate - configured_rate) > 0.000001:
        raise ValueError(
            f"El tipo de cambio de {currency} debe usar el valor configurado en eShokFix."
        )


def _allocate_payments(
    lines: list[RepairPaymentLine],
    balance_due: float,
    base_currency: str,
) -> tuple[list[RepairPaymentLine], float, float, float]:
    remaining = _money(balance_due)
    total_received_base = 0.0
    total_change_base = 0.0
    allocated = []

    for source in lines:
        line = replace(source)
        line.payment_method = line.payment_method.strip().upper()
        line.currency_code = line.currency_code.strip().upper()
        _validate_payment_line(line, base_currency)

        received_base = _money(line.received_amount * line.exchange_rate)
        applied_base = _money(min(received_base, remaining))
        raw_change_base = _money(received_base - applied_base)

        # Tarjeta y transferencia no pueden generar cambio. Si se captura
        # de más, el cajero debe corregir el importe, no convertir el excedente
        # en una salida de caja asociada a una forma no efectiva.
        if raw_change_base > 0.005 and line.payment_method != "EFECTIVO":
            raise ValueError(
                f"{line.payment_method.title()} no puede generar cambio. Ajusta el importe recibido."
            )

        line.applied_amount = applied_base
        if raw_change_base > 0.005:
            # El cambio se redondea en la moneda que físicamente recibe el
            # cliente. Después se vuelve a expresar en moneda base para el
            # resumen financiero. Esto evita errores al pagar en USD.
            change_payment_currency = _cash_change(raw_change_base / line.exchange_rate)
            line.change_amount = change_payment_currency
            actual_change_base = _money(change_payment_currency * line.exchange_rate)
        else:
            line.change_amount = 0.0
            actual_change_base = 0.0

        remaining = _money(remaining - applied_base)
        total_received_base = _money(total_received_base + received_base)
        total_change_base = _money(total_change_base + actual_change_base)
        allocated.append(line)

    total_applied = _money(balance_due - remaining)
    return allocated, total_applied, total_received_base, total_change_base


def prepare_repair_pos(
    order_id: int,
    payment_lines: list[RepairPaymentLine] | None = None,
    discount: float = 0.0,
    print_ticket: bool = True,
    piece_source: str = PART_NONE,
    inventory_item_id: int | None = None,
    connection=None,
) -> RepairPOSDraft:
    order = get_service_order(order_id, connection=connection)
    if order is None:
        raise ValueError("El expediente no existe.")
    if order.status != STATUS_LISTO:
        raise ValueError("POS Reparación solo puede abrirse cuando el expediente está LISTO.")

    subtotal = _money(order.price)
    discount = _money(discount)
    if discount < 0 or discount > subtotal:
        raise ValueError("El descuento no es válido.")
    total = _money(subtotal - discount)
    advance = _money(order.advance)
    if advance > total:
        raise ValueError("El anticipo no puede superar el total de la reparación.")
    balance_due = _money(total - advance)

    piece_source = (piece_source or PART_NONE).strip().upper()
    validate_part_selection(piece_source, inventory_item_id, connection=connection)

    lines = list(payment_lines or [])
    if lines:
        allocated, applied, received, change = _allocate_payments(
            lines,
            balance_due,
            order.currency_code,
        )
    else:
        allocated, applied, received, change = [], 0.0, 0.0, 0.0

    # Un POS puede quedar parcialmente pagado mientras el cajero agrega
    # otra forma de pago. El cierre definitivo sigue exigiendo liquidar
    # el saldo completo, pero la preparación debe poder calcular saldos
    # parciales para efectivo, tarjeta, transferencia y otras monedas.
    return RepairPOSDraft(
        service_order_id=order.id,
        currency_code=order.currency_code,
        subtotal=subtotal,
        discount=discount,
        total=total,
        advance_recognized=advance,
        balance_due=balance_due,
        payments=allocated,
        total_applied=applied,
        total_received_base=received,
        total_change_base=change,
        print_ticket=bool(print_ticket),
        piece_source=piece_source,
        inventory_item_id=inventory_item_id,
    )


def cancel_repair_pos(draft: RepairPOSDraft) -> RepairPOSDraft:
    """Cancela el checkout temporal sin tocar caja, garantía ni estado del expediente."""
    return replace(
        draft,
        payments=[],
        total_applied=0.0,
        total_received_base=0.0,
        total_change_base=0.0,
    )
