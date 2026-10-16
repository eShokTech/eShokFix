from dataclasses import dataclass


@dataclass
class InventoryItem:
    id: int | None = None
    sku: str = ""
    name: str = ""
    category: str = "GENERAL"
    stock: float = 0.0
    minimum_stock: float = 0.0
    unit_cost: float = 0.0
    sale_price: float = 0.0
    description: str = ""
    sale_unit: str = "UNIDAD"
    requires_inventory: bool = True
    active: bool = True
    created_at: str = ""
    updated_at: str = ""
