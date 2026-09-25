from dataclasses import dataclass


@dataclass
class CashMovement:
    id: int | None = None
    financial_operation_id: int | None = None
    movement_type: str = ""
    payment_method: str = ""
    currency_code: str = "MXN"
    amount: float = 0.0
    reference: str = ""
    created_by: int | None = None
    created_at: str = ""
