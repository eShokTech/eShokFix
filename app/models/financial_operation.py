from dataclasses import dataclass


@dataclass
class FinancialOperation:
    id: int | None = None
    operation_number: str = ""
    operation_type: str = ""
    service_order_id: int | None = None
    client_id: int | None = None
    currency_code: str = "MXN"
    subtotal: float = 0.0
    discount: float = 0.0
    total: float = 0.0
    advance_recognized: float = 0.0
    final_payment: float = 0.0
    total_paid: float = 0.0
    status: str = "OPEN"
    created_by: int | None = None
    closed_by: int | None = None
    created_at: str = ""
    closed_at: str = ""
