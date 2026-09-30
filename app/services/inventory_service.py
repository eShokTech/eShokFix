from datetime import datetime

from app.database.database import get_connection
from app.models.inventory_item import InventoryItem


MOVEMENT_IN = "ENTRADA"
MOVEMENT_OUT = "SALIDA"
MOVEMENT_ADJUSTMENT = "AJUSTE"
PART_NONE = "NONE"
PART_INVENTORY = "INVENTORY"
PART_EXTERNAL = "EXTERNAL"


def _money(value: float) -> float:
    return round(float(value or 0), 2)


def _qty(value: float) -> float:
    return round(float(value or 0), 3)


def _row_to_item(row) -> InventoryItem:
    return InventoryItem(
        id=row[0], sku=row[1] or "", name=row[2] or "",
        category=row[3] or "GENERAL", stock=float(row[4] or 0),
        minimum_stock=float(row[5] or 0), unit_cost=float(row[6] or 0),
        active=bool(row[7]), created_at=row[8] or "", updated_at=row[9] or "",
    )


def get_inventory_items(active_only: bool = True, connection=None) -> list[InventoryItem]:
    owns = connection is None
    if owns:
        owns = connection is None
    if owns:
        connection = get_connection()
    try:
        where = "WHERE active = 1" if active_only else ""
        rows = connection.execute(
            f"""
            SELECT id, sku, name, category, stock, minimum_stock, unit_cost,
                   active, created_at, updated_at
            FROM inventory_items
            {where}
            ORDER BY name COLLATE NOCASE, id
            """
        ).fetchall()
        return [_row_to_item(row) for row in rows]
    finally:
        if owns:
            connection.close()


def get_inventory_item(item_id: int, connection=None) -> InventoryItem | None:
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT id, sku, name, category, stock, minimum_stock, unit_cost,
                   active, created_at, updated_at
            FROM inventory_items WHERE id = ?
            """, (item_id,)
        ).fetchone()
        return _row_to_item(row) if row else None
    finally:
        if owns:
            connection.close()


def create_inventory_item(
    name: str,
    sku: str = "",
    category: str = "GENERAL",
    stock: float = 0,
    minimum_stock: float = 0,
    unit_cost: float = 0,
    connection=None,
) -> InventoryItem:
    name = (name or "").strip()
    sku = (sku or "").strip().upper()
    category = (category or "GENERAL").strip() or "GENERAL"
    stock = _qty(stock)
    minimum_stock = _qty(minimum_stock)
    unit_cost = _money(unit_cost)
    if not name:
        raise ValueError("El nombre de la pieza es obligatorio.")
    if stock < 0 or minimum_stock < 0 or unit_cost < 0:
        raise ValueError("Los valores de inventario no pueden ser negativos.")

    connection = get_connection()
    try:
        now = datetime.now().isoformat(timespec="seconds")
        cursor = connection.execute(
            """
            INSERT INTO inventory_items
                (sku, name, category, stock, minimum_stock, unit_cost, active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (sku, name, category, stock, minimum_stock, unit_cost, now, now),
        )
        item_id = cursor.lastrowid
        if stock > 0:
            connection.execute(
                """
                INSERT INTO inventory_movements
                    (inventory_item_id, movement_type, quantity, stock_before, stock_after, reference, created_at)
                VALUES (?, ?, ?, 0, ?, ?, ?)
                """,
                (item_id, MOVEMENT_IN, stock, stock, "Alta inicial de inventario", now),
            )
        connection.commit()
        item = get_inventory_item(item_id, connection)
        if item is None:
            raise RuntimeError("La pieza fue creada pero no pudo recuperarse.")
        return item
    except Exception:
        connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def adjust_inventory_stock(
    item_id: int,
    quantity: float,
    movement_type: str,
    reference: str = "",
    created_by: int | None = None,
) -> InventoryItem:
    quantity = _qty(quantity)
    movement_type = (movement_type or "").strip().upper()
    if quantity <= 0:
        raise ValueError("La cantidad debe ser mayor que cero.")
    if movement_type not in {MOVEMENT_IN, MOVEMENT_OUT, MOVEMENT_ADJUSTMENT}:
        raise ValueError("El tipo de movimiento de inventario no es válido.")

    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT stock, active FROM inventory_items WHERE id = ?", (item_id,)
        ).fetchone()
        if row is None:
            raise ValueError("La pieza de inventario no existe.")
        if not row[1]:
            raise ValueError("La pieza de inventario está inactiva.")

        before = _qty(row[0])
        if movement_type == MOVEMENT_IN:
            after = _qty(before + quantity)
        elif movement_type == MOVEMENT_OUT:
            after = _qty(before - quantity)
            if after < 0:
                raise ValueError("No hay existencia suficiente para realizar la salida.")
        else:
            after = quantity

        now = datetime.now().isoformat(timespec="seconds")
        connection.execute(
            "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
            (after, now, item_id),
        )
        connection.execute(
            """
            INSERT INTO inventory_movements
                (inventory_item_id, movement_type, quantity, stock_before, stock_after, reference, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (item_id, movement_type, quantity, before, after, (reference or "").strip(), created_by, now),
        )
        connection.commit()
        item = get_inventory_item(item_id, connection)
        if item is None:
            raise RuntimeError("El movimiento se registró pero la pieza no pudo recuperarse.")
        return item
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def validate_part_selection(
    source_type: str,
    inventory_item_id: int | None,
    connection=None,
) -> InventoryItem | None:
    source = (source_type or PART_NONE).strip().upper()
    if source not in {PART_NONE, PART_INVENTORY, PART_EXTERNAL}:
        raise ValueError("La fuente de la pieza no es válida.")
    if source == PART_NONE:
        if inventory_item_id is not None:
            raise ValueError("Una reparación sin pieza no puede tener inventario seleccionado.")
        return None
    if source == PART_EXTERNAL:
        if inventory_item_id is not None:
            raise ValueError("Una pieza externa no puede descontar una pieza de inventario.")
        return None
    if inventory_item_id is None:
        raise ValueError("Selecciona la pieza de inventario que se instalará.")
    item = get_inventory_item(inventory_item_id, connection)
    if item is None or not item.active:
        raise ValueError("La pieza de inventario seleccionada no existe o está inactiva.")
    if item.stock < 1:
        raise ValueError(f"La pieza '{item.name}' no tiene existencia disponible.")
    return item


def consume_part_for_repair(
    service_order_id: int,
    source_type: str,
    inventory_item_id: int | None = None,
    created_by: int | None = None,
    connection=None,
) -> InventoryItem | None:
    """Registra la pieza definitiva. Solo se llama dentro del cierre POS."""
    source = (source_type or PART_NONE).strip().upper()
    item = validate_part_selection(source, inventory_item_id, connection=connection)
    if source == PART_NONE:
        return None

    if connection is None:
        raise ValueError("El consumo definitivo requiere la transacción del cierre.")

    existing = connection.execute(
        "SELECT source_type, inventory_item_id FROM repair_part_usage WHERE service_order_id = ?",
        (service_order_id,),
    ).fetchone()
    if existing is not None:
        raise ValueError("La pieza de esta reparación ya fue registrada.")

    now = datetime.now().isoformat(timespec="seconds")
    if source == PART_EXTERNAL:
        connection.execute(
            """
            INSERT INTO repair_part_usage
                (service_order_id, source_type, inventory_item_id, quantity, created_by, created_at)
            VALUES (?, 'EXTERNAL', NULL, 1, ?, ?)
            """,
            (service_order_id, created_by, now),
        )
        return None

    # Revalidación dentro de la misma transacción para evitar doble descuento.
    row = connection.execute(
        "SELECT name, stock, active, sku, category, minimum_stock, unit_cost, created_at, updated_at FROM inventory_items WHERE id = ?",
        (inventory_item_id,),
    ).fetchone()
    if row is None or not row[2]:
        raise ValueError("La pieza de inventario ya no está disponible.")
    before = _qty(row[1])
    if before < 1:
        raise ValueError(f"La pieza '{row[0]}' se quedó sin existencia antes del cobro.")
    after = _qty(before - 1)
    connection.execute(
        "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
        (after, now, inventory_item_id),
    )
    connection.execute(
        """
        INSERT INTO inventory_movements
            (inventory_item_id, movement_type, quantity, stock_before, stock_after,
             reference, service_order_id, created_by, created_at)
        VALUES (?, 'SALIDA', 1, ?, ?, ?, ?, ?, ?)
        """,
        (inventory_item_id, before, after, f"Consumo reparación {service_order_id}", service_order_id, created_by, now),
    )
    connection.execute(
        """
        INSERT INTO repair_part_usage
            (service_order_id, source_type, inventory_item_id, quantity, created_by, created_at)
        VALUES (?, 'INVENTORY', ?, 1, ?, ?)
        """,
        (service_order_id, inventory_item_id, created_by, now),
    )
    return InventoryItem(
        id=inventory_item_id, sku=row[3] or "", name=row[0] or "",
        category=row[4] or "GENERAL", stock=after, minimum_stock=float(row[5] or 0),
        unit_cost=float(row[6] or 0), active=bool(row[2]),
        created_at=row[7] or "", updated_at=now,
    )


def get_repair_part_usage(service_order_id: int, connection=None) -> dict | None:
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT source_type, inventory_item_id, quantity, created_by, created_at
            FROM repair_part_usage WHERE service_order_id = ?
            """, (service_order_id,)
        ).fetchone()
        if row is None:
            return None
        item = get_inventory_item(row[1], connection) if row[1] else None
        return {
            "source_type": row[0], "inventory_item_id": row[1], "quantity": float(row[2] or 0),
            "created_by": row[3], "created_at": row[4] or "", "item": item,
        }
    finally:
        if owns:
            connection.close()
