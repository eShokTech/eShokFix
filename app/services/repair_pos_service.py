import json
from dataclasses import replace

from app.models.repair_pos import RepairPaymentLine, RepairPOSDraft
from app.services.config_service import get_setting, set_setting
from app.services.service_order_service import STATUS_LISTO, get_service_order


PAYMENT_METHODS_SETTING = "payment_methods_enabled"
USD_EXCHANGE_RATE_SETTING = "usd_exchange_rate"
DEFAULT_PAYMENT_METHODS = ("EFECTIVO", "TARJETA", "TRANSFERENCIA", "OTRO")
SUPPORTED_CURRENCIES = {"MXN", "USD"}


def get_usd_exchange_rate() -> float:
    """Obtiene el tipo de cambio USD configurado por el negocio."""
    raw = get_setting(USD_EXCHANGE_RATE_SETTING, "1")
    try:
        rate = float(raw)
    except (TypeError, ValueError):
        rate = 1.0
    return rate if rate > 0 else 1.0


def _money(value: float) -> float:
    return round(float(value or 0), 2)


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
    if not method:
        raise ValueError("El método de pago es obligatorio.")
    if method not in get_enabled_payment_methods():
        raise ValueError(f"El método de pago {method} no está habilitado.")
    if currency not in SUPPORTED_CURRENCIES:
        raise ValueError("La moneda del pago no es compatible.")
    if base_currency not in SUPPORTED_CURRENCIES:
        raise ValueError("La moneda del expediente no es compatible.")
    if line.received_amount <= 0:
        raise ValueError("El importe recibido debe ser mayor que cero.")
    configured_rate = get_usd_exchange_rate()

    if currency == "USD":
        if abs(line.exchange_rate - configured_rate) > 0.000001:
            raise ValueError(
                "El tipo de cambio del dólar debe usar el valor configurado en eShokFix."
            )
    elif abs(line.exchange_rate - 1) > 0.000001:
        raise ValueError(
            "La moneda local no puede usar un tipo de cambio distinto de 1."
        )


def _allocate_payments(lines: list[RepairPaymentLine], balance_due: float, base_currency: str) -> tuple[list[RepairPaymentLine], float, float, float]:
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
        change_base = _money(received_base - applied_base)
        line.applied_amount = applied_base
        line.change_amount = _money(change_base / line.exchange_rate)
        remaining = _money(remaining - applied_base)
        total_received_base = _money(total_received_base + received_base)
        total_change_base = _money(total_change_base + change_base)
        allocated.append(line)

    total_applied = _money(balance_due - remaining)
    return allocated, total_applied, total_received_base, total_change_base


def prepare_repair_pos(order_id: int, payment_lines: list[RepairPaymentLine] | None = None, discount: float = 0.0, print_ticket: bool = True) -> RepairPOSDraft:
    order = get_service_order(order_id)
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

    lines = list(payment_lines or [])
    if lines:
        allocated, applied, received, change = _allocate_payments(lines, balance_due, order.currency_code)
    else:
        allocated, applied, received, change = [], 0.0, 0.0, 0.0

    if lines and applied + 0.005 < balance_due:
        raise ValueError("El pago es insuficiente para liquidar la reparación.")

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
    )


def cancel_repair_pos(draft: RepairPOSDraft) -> RepairPOSDraft:
    """Cancela el checkout temporal sin tocar caja, garantía ni estado del expediente."""
    return replace(draft, payments=[], total_applied=0.0, total_received_base=0.0, total_change_base=0.0)
