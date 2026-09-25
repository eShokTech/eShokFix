from dataclasses import dataclass


@dataclass
class WarrantyRule:
    """Regla configurable que determina la garantía de una reparación."""

    id: int | None = None
    code: str = ""
    name: str = ""
    match_terms: str = ""
    warranty_days: int = 0
    applies_warranty: bool = True
    active: bool = True
    priority: int = 100
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""
