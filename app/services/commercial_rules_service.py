from dataclasses import dataclass

from app.services.config_service import get_setting

BENEFIT_PERCENTAGE = "PERCENTAGE"
BENEFIT_FIXED = "FIXED"

FIDELITY_ENABLED = "commercial.fidelity.enabled"
FIDELITY_BENEFIT_TYPE = "commercial.fidelity.benefit_type"
FIDELITY_BENEFIT_VALUE = "commercial.fidelity.benefit_value"

CREDIT_ENABLED = "commercial.credit.enabled"
CREDIT_LIMIT = "commercial.credit.limit"


@dataclass(frozen=True)
class FidelityConfig:
    enabled: bool = False
    benefit_type: str = BENEFIT_PERCENTAGE
    benefit_value: float = 0.0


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

    return FidelityConfig(
        enabled=_as_bool(get_setting(FIDELITY_ENABLED, "0")),
        benefit_type=benefit_type,
        benefit_value=value,
    )


def get_credit_config() -> CreditConfig:
    return CreditConfig(
        enabled=_as_bool(get_setting(CREDIT_ENABLED, "0")),
        limit=_as_money(get_setting(CREDIT_LIMIT, "0")),
    )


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
