from dataclasses import dataclass


@dataclass
class ServiceOrder:
    """Representa un expediente de servicio de eShokFix."""

    id: int | None = None
    folio: str = ""

    client_id: int | None = None
    device_id: int | None = None
    repair_type_id: int | None = None
    repair_variant_id: int | None = None

    customer_name: str = ""
    customer_phone: str = ""

    failure_description: str = ""
    diagnosis: str = ""
    technician: str = ""

    status: str = "REGISTRADO"

    price: float = 0.0
    advance: float = 0.0
    balance: float = 0.0
    currency_code: str = "MXN"

    payment_method: str = ""

    received_at: str = ""
    estimated_delivery_at: str = ""
    warranty_days: int = 0
    completed_at: str = ""
    delivered_at: str = ""

    notes: str = ""

    public_token: str = ""
    include_qr: bool = False

    created_at: str = ""
    updated_at: str = ""