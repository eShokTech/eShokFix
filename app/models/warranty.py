from dataclasses import dataclass


@dataclass
class Warranty:
    """Representa una garantía oficial ya aplicada a un servicio finalizado."""

    id: int | None = None
    service_order_id: int | None = None
    warranty_days: int = 0
    labor_warranty_days: int = 0
    piece_warranty_days: int = 0
    starts_at: str = ""
    expires_at: str = ""
    source: str = "CUSTOM"
    notes: str = ""
    created_at: str = ""
