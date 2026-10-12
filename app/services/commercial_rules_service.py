from dataclasses import dataclass

from app.services.config_service import get_setting

BENEFIT_PERCENTAGE = "PERCENTAGE"
BENEFIT_FIXED = "FIXED"

FIDELITY_ENABLED = "commercial.fidelity.enabled"
FIDELITY_BENEFIT_TYPE = "commercial.fidelity.benefit_type"
FIDELITY_BENEFIT_VALUE = "commercial.fidelity.benefit_value"
FIDELITY_MIN_PURCHASE = "commercial.fidelity.min_purchase_amount"
FIDELITY_MIN_OPERATIONS = "commercial.fidelity.min_completed_operations"
FIDELITY_MIN_TOTAL_SPEND = "commercial.fidelity.min_total_spend"
FIDELITY_MAX_USES_PER_CLIENT = "commercial.fidelity.max_uses_per_client"
FIDELITY_MIN_PURCHASE_ENABLED = "commercial.fidelity.min_purchase_enabled"
FIDELITY_MIN_OPERATIONS_ENABLED = "commercial.fidelity.min_operations_enabled"
FIDELITY_MIN_TOTAL_SPEND_ENABLED = "commercial.fidelity.min_total_spend_enabled"
FIDELITY_MAX_USES_ENABLED = "commercial.fidelity.max_uses_enabled"

CREDIT_ENABLED = "commercial.credit.enabled"
CREDIT_LIMIT = "commercial.credit.limit"


@dataclass(frozen=True)
class FidelityConfig:
    enabled: bool = False
    benefit_type: str = BENEFIT_PERCENTAGE
    benefit_value: float = 0.0
    min_purchase_amount: float = 0.0
    min_completed_operations: int = 0
    min_total_spend: float = 0.0
    max_uses_per_client: int | None = None
    min_purchase_enabled: bool = False
    min_operations_enabled: bool = False
    min_total_spend_enabled: bool = False
    max_uses_enabled: bool = False


@dataclass(frozen=True)
class CreditConfig:
    enabled: bool = False
    limit: float = 0.0


def _as_bool(value, default=False):
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "si", "sí"}


def _as_money(value, default=0.0):
    try:
        return max(0.0, round(float(value or 0), 2))
    except (TypeError, ValueError):
        return default


def get_fidelity_config() -> FidelityConfig:
    benefit_type = get_setting(
        FIDELITY_BENEFIT_TYPE,
        BENEFIT_PERCENTAGE,
    )
    if benefit_type not in {BENEFIT_PERCENTAGE, BENEFIT_FIXED}:
        benefit_type = BENEFIT_PERCENTAGE

    value = _as_money(get_setting(FIDELITY_BENEFIT_VALUE, "0"))
    if benefit_type == BENEFIT_PERCENTAGE:
        value = min(value, 100.0)

    raw_min_purchase = get_setting(FIDELITY_MIN_PURCHASE, "0")
    raw_min_operations = get_setting(FIDELITY_MIN_OPERATIONS, "0")
    raw_min_total_spend = get_setting(FIDELITY_MIN_TOTAL_SPEND, "0")
    raw_max_uses = get_setting(FIDELITY_MAX_USES_PER_CLIENT, "0")

    # Compatibilidad: si aún no existe el interruptor nuevo, conservar como
    # activa una condición que ya tenía un valor positivo configurado.
    min_purchase_enabled = _as_bool(
        get_setting(FIDELITY_MIN_PURCHASE_ENABLED, None),
        _as_money(raw_min_purchase) > 0,
    )
    min_operations_enabled = _as_bool(
        get_setting(FIDELITY_MIN_OPERATIONS_ENABLED, None),
        _as_money(raw_min_operations) > 0,
    )
    min_total_spend_enabled = _as_bool(
        get_setting(FIDELITY_MIN_TOTAL_SPEND_ENABLED, None),
        _as_money(raw_min_total_spend) > 0,
    )
    max_uses_enabled = _as_bool(
        get_setting(FIDELITY_MAX_USES_ENABLED, None),
        _as_money(raw_max_uses) > 0,
    )
    try:
        max_uses = int(raw_max_uses or 0)
    except (TypeError, ValueError):
        max_uses = 0
    max_uses = max_uses if max_uses > 0 else None

    try:
        min_operations = max(0, int(get_setting(FIDELITY_MIN_OPERATIONS, "0") or 0))
    except (TypeError, ValueError):
        min_operations = 0

    return FidelityConfig(
        enabled=_as_bool(get_setting(FIDELITY_ENABLED, "0")),
        benefit_type=benefit_type,
        benefit_value=value,
        min_purchase_amount=_as_money(raw_min_purchase) if min_purchase_enabled else 0.0,
        min_completed_operations=min_operations if min_operations_enabled else 0,
        min_total_spend=_as_money(raw_min_total_spend) if min_total_spend_enabled else 0.0,
        max_uses_per_client=max_uses if max_uses_enabled else None,
        min_purchase_enabled=min_purchase_enabled,
        min_operations_enabled=min_operations_enabled,
        min_total_spend_enabled=min_total_spend_enabled,
        max_uses_enabled=max_uses_enabled,
    )


def get_credit_config() -> CreditConfig:
    return CreditConfig(
        enabled=_as_bool(get_setting(CREDIT_ENABLED, "0")),
        limit=_as_money(get_setting(CREDIT_LIMIT, "0")),
    )


def get_fidelity_eligibility(client_id: int, purchase_amount: float = 0, *, connection=None) -> bool:
    """Evalúa las condiciones configuradas de Fidelidad para un cliente registrado."""
    if client_id is None:
        return False
    config = get_fidelity_config()
    if not config.enabled or purchase_amount < config.min_purchase_amount - 0.005:
        return False

    owns = connection is None
    if owns:
        from app.database.database import get_connection
        connection = get_connection()
    try:
        client = connection.execute(
            "SELECT id, is_active FROM clients WHERE id = ?", (int(client_id),)
        ).fetchone()
        if client is None or not client[1]:
            return False

        row = connection.execute(
            "SELECT COUNT(*), COALESCE(SUM(total), 0) FROM financial_operations "
            "WHERE client_id = ? AND status = 'CLOSED'",
            (int(client_id),),
        ).fetchone()
        if int(row[0] or 0) < config.min_completed_operations:
            return False
        if _as_money(row[1]) + 0.005 < config.min_total_spend:
            return False

        if config.max_uses_per_client is not None:
            used = connection.execute(
                "SELECT COUNT(*) FROM fidelity_applications WHERE client_id = ?",
                (int(client_id),),
            ).fetchone()[0]
            if int(used or 0) >= config.max_uses_per_client:
                return False
        return True
    finally:
        if owns:
            connection.close()


def calculate_fidelity_benefit(subtotal: float) -> float:
    config = get_fidelity_config()
    if not config.enabled or subtotal <= 0 or config.benefit_value <= 0:
        return 0.0

    subtotal = round(float(subtotal), 2)
    if config.benefit_type == BENEFIT_PERCENTAGE:
        amount = subtotal * config.benefit_value / 100
    else:
        amount = config.benefit_value

    return min(round(amount, 2), subtotal)


def can_use_credit(current_balance: float, requested_amount: float) -> bool:
    config = get_credit_config()
    if not config.enabled:
        return False

    current_balance = max(0.0, float(current_balance or 0))
    requested_amount = max(0.0, float(requested_amount or 0))
    return current_balance + requested_amount <= config.limit + 0.005
