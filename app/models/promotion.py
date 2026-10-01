from dataclasses import dataclass


@dataclass
class Promotion:
    id: int | None = None
    name: str = ""
    description: str = ""
    active: bool = True

    valid_from: str | None = None
    valid_until: str | None = None

    benefit_type: str = "PERCENTAGE"
    benefit_value: float = 0.0

    min_purchase_amount: float = 0.0
    min_completed_operations: int = 0
    min_total_spend: float = 0.0
    max_uses_per_client: int | None = None

    created_by: int | None = None
