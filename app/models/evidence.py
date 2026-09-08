from dataclasses import dataclass


@dataclass
class ServiceOrderEvidence:
    """Representa una evidencia asociada a un expediente de servicio."""

    id: int | None = None
    service_order_id: int | None = None
    file_path: str = ""
    evidence_type: str = ""
    description: str = ""
    created_by: int | None = None
    created_at: str = ""