from dataclasses import dataclass


@dataclass
class FinancialPayment:
    id: int | None = None
    financial_operation_id: int | None = None
    payment_method: str = ""
    currency_code: str = "MXN"
    received_amount: float = 0.0
    applied_amount: float = 0.0
    exchange_rate: float = 1.0
    reference: str = ""
    created_at: str = ""
