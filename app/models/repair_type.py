from dataclasses import dataclass, field


@dataclass
class RepairTypeVariant:
    id: int | None = None
    repair_type_id: int | None = None
    code: str = ""
    name: str = ""
    warranty_days: int = 0
    applies_warranty: bool = True
    active: bool = True
    warranty_conditions: str = ""
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""


@dataclass
class RepairType:
    id: int | None = None
    code: str = ""
    name: str = ""
    has_variants: bool = False
    warranty_days: int = 0
    applies_warranty: bool = True
    active: bool = True
    warranty_conditions: str = ""
    notes: str = ""
    created_at: str = ""
    updated_at: str = ""
    variants: list[RepairTypeVariant] = field(default_factory=list)
