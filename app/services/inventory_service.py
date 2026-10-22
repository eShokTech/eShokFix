from datetime import datetime

from app.database.database import get_connection
from app.models.inventory_item import InventoryItem


MOVEMENT_IN = "ENTRADA"
MOVEMENT_OUT = "SALIDA"
MOVEMENT_ADJUSTMENT = "AJUSTE"
PART_NONE = "NONE"
PART_INVENTORY = "INVENTORY"
PART_EXTERNAL = "EXTERNAL"
PART_SUPPLIER = "SUPPLIER"
USAGE_PART = "PART"
USAGE_SHRINKAGE = "SHRINKAGE"


def _money(value: float) -> float:
    return round(float(value or 0), 2)


def _qty(value: float) -> float:
    return round(float(value or 0), 3)


def _has_column(connection, table: str, column: str) -> bool:
    return any(
        row[1] == column
        for row in connection.execute(f"PRAGMA table_info({table})").fetchall()
    )


def _inventory_columns(connection):
    columns = [
        "id", "sku", "name", "category", "stock",
        "minimum_stock", "unit_cost",
    ]
    for column in ("sale_price", "description", "sale_unit", "requires_inventory"):
        if _has_column(connection, "inventory_items", column):
            columns.append(column)
    columns.extend(["active", "created_at", "updated_at"])
    return columns


def _row_to_item(row, columns) -> InventoryItem:
    values = dict(zip(columns, row))
    return InventoryItem(
        id=values.get("id"),
        sku=values.get("sku") or "",
        name=values.get("name") or "",
        category=values.get("category") or "GENERAL",
        stock=float(values.get("stock") or 0),
        minimum_stock=float(values.get("minimum_stock") or 0),
        unit_cost=float(values.get("unit_cost") or 0),
        sale_price=float(values.get("sale_price") or 0),
        description=values.get("description") or "",
        sale_unit=values.get("sale_unit") or "UNIDAD",
        requires_inventory=bool(values.get("requires_inventory", 1)),
        active=bool(values.get("active")),
        created_at=values.get("created_at") or "",
        updated_at=values.get("updated_at") or "",
    )


def _has_sale_price_column(connection):
    return _has_column(connection, "inventory_items", "sale_price")


def get_inventory_categories(connection=None, active_only: bool = True) -> list[str]:
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='inventory_categories'"
        ).fetchone()
        if not exists:
            legacy = connection.execute(
                "SELECT DISTINCT TRIM(category) FROM inventory_items "
                "WHERE TRIM(COALESCE(category, '')) <> '' ORDER BY 1 COLLATE NOCASE"
            ).fetchall()
            return [row[0] for row in legacy] or ["GENERAL"]
        where = "WHERE active = 1" if active_only else ""
        rows = connection.execute(
            f"SELECT name FROM inventory_categories {where} ORDER BY name COLLATE NOCASE"
        ).fetchall()
        return [row[0] for row in rows]
    finally:
        if owns:
            connection.close()


def create_inventory_category(name: str, created_by: int | None = None) -> str:
    name = " ".join((name or "").strip().split())
    if not name:
        raise ValueError("Escribe el nombre de la categoría.")
    if len(name) > 60:
        raise ValueError("La categoría no puede superar 60 caracteres.")
    connection = get_connection()
    try:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='inventory_categories'"
        ).fetchone()
        if not exists:
            raise RuntimeError("La tabla de categorías no está disponible. Reinicia eShokFix para aplicar las migraciones.")
        connection.execute(
            "INSERT INTO inventory_categories (name, created_by) VALUES (?, ?)",
            (name, created_by),
        )
        connection.commit()
        return name
    except Exception as exc:
        connection.rollback()
        if "UNIQUE" in str(exc).upper():
            raise ValueError("Ya existe una categoría con ese nombre.") from exc
        raise
    finally:
        connection.close()


def get_inventory_items(active_only: bool = True, connection=None) -> list[InventoryItem]:
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        where = "WHERE active = 1" if active_only else ""
        columns = _inventory_columns(connection)
        rows = connection.execute(
            f"SELECT {', '.join(columns)} FROM inventory_items {where} "
            "ORDER BY name COLLATE NOCASE, id"
        ).fetchall()
        return [_row_to_item(row, columns) for row in rows]
    finally:
        if owns:
            connection.close()


def get_inventory_item(item_id: int, connection=None) -> InventoryItem | None:
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        columns = _inventory_columns(connection)
        row = connection.execute(
            f"SELECT {', '.join(columns)} FROM inventory_items WHERE id = ?",
            (item_id,),
        ).fetchone()
        return _row_to_item(row, columns) if row else None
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
    sale_price: float = 0,
    description: str = "",
    sale_unit: str = "UNIDAD",
    requires_inventory: bool = True,
    changed_by: int | None = None,
    connection=None,
) -> InventoryItem:
    name = (name or "").strip()
    sku = (sku or "").strip().upper()
    category = (category or "GENERAL").strip() or "GENERAL"
    description = (description or "").strip()
    sale_unit = (sale_unit or "UNIDAD").strip().upper()
    if sale_unit not in {"UNIDAD", "PAQUETE"}:
        raise ValueError("Selecciona si el producto se vende por unidad o paquete.")
    stock = _qty(stock)
    minimum_stock = _qty(minimum_stock)
    unit_cost = _money(unit_cost)
    sale_price = _money(sale_price)
    if not name:
        raise ValueError("El nombre de la pieza es obligatorio.")
    if stock < 0 or minimum_stock < 0 or unit_cost < 0 or sale_price < 0:
        raise ValueError("Los valores de inventario no pueden ser negativos.")

    owns = connection is None
    if owns:
        connection = get_connection()

    savepoint_created = False
    try:
        connection.execute("SAVEPOINT create_inventory_item")
        savepoint_created = True

        now = datetime.now().isoformat(timespec="seconds")
        columns = [
            "sku", "name", "category", "stock", "minimum_stock", "unit_cost",
        ]
        values = [sku, name, category, stock, minimum_stock, unit_cost]
        if _has_column(connection, "inventory_items", "sale_price"):
            columns.append("sale_price")
            values.append(sale_price)
        if _has_column(connection, "inventory_items", "description"):
            columns.append("description")
            values.append(description)
        if _has_column(connection, "inventory_items", "sale_unit"):
            columns.append("sale_unit")
            values.append(sale_unit)
        if _has_column(connection, "inventory_items", "requires_inventory"):
            columns.append("requires_inventory")
            values.append(1 if requires_inventory else 0)
        columns.extend(["active", "created_at", "updated_at"])
        values.extend([1, now, now])
        placeholders = ", ".join("?" for _ in values)
        cursor = connection.execute(
            f"INSERT INTO inventory_items ({', '.join(columns)}) VALUES ({placeholders})",
            values,
        )
        item_id = cursor.lastrowid
        if stock > 0:
            connection.execute(
                """
                INSERT INTO inventory_movements
                    (inventory_item_id, movement_type, quantity, stock_before, stock_after, reference, created_by, created_at)
                VALUES (?, ?, ?, 0, ?, ?, ?, ?)
                """,
                (item_id, MOVEMENT_IN, stock, stock, "Alta inicial de inventario", changed_by, now),
            )
        audit_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_log'"
        ).fetchone()
        if audit_table:
            from app.services import audit_service
            audit_service.log_event(
                user_id=changed_by,
                module="INVENTARIO",
                entity_type="INVENTORY_ITEM",
                entity_id=item_id,
                action="CREATE",
                new_value={
                    "sku": sku, "name": name, "category": category,
                    "stock": stock, "minimum_stock": minimum_stock,
                    "unit_cost": unit_cost, "sale_price": sale_price,
                    "description": description, "sale_unit": sale_unit,
                    "requires_inventory": bool(requires_inventory),
                },
                reference="Alta de inventario",
                connection=connection,
            )
        item = get_inventory_item(item_id, connection)
        if item is None:
            raise RuntimeError("La pieza fue creada pero no pudo recuperarse.")

        connection.execute("RELEASE SAVEPOINT create_inventory_item")
        savepoint_created = False
        if owns:
            connection.commit()
        return item
    except Exception:
        if savepoint_created:
            connection.execute("ROLLBACK TO SAVEPOINT create_inventory_item")
            connection.execute("RELEASE SAVEPOINT create_inventory_item")
            savepoint_created = False
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def set_inventory_sale_price(
    item_id: int,
    sale_price: float,
    changed_by: int | None = None,
    reason: str = "",
    connection=None,
) -> InventoryItem:
    sale_price = _money(sale_price)
    if sale_price < 0:
        raise ValueError("El precio de venta no puede ser negativo.")
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            "SELECT sale_price, active FROM inventory_items WHERE id = ?",
            (item_id,),
        ).fetchone()
        if row is None:
            raise ValueError("El producto de inventario no existe.")
        if not row[1]:
            raise ValueError("El producto de inventario está inactivo.")
        old_price = _money(row[0])
        if abs(old_price - sale_price) > 0.005:
            now = datetime.now().isoformat(timespec="seconds")
            connection.execute(
                "UPDATE inventory_items SET sale_price = ?, updated_at = ? WHERE id = ?",
                (sale_price, now, item_id),
            )
            has_history = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='inventory_price_history'"
            ).fetchone()
            if has_history:
                connection.execute(
                    """
                    INSERT INTO inventory_price_history
                        (inventory_item_id, old_price, new_price, changed_by, reason, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (item_id, old_price, sale_price, changed_by, (reason or "").strip(), now),
                )
        if owns:
            connection.commit()
        item = get_inventory_item(item_id, connection)
        if item is None:
            raise RuntimeError("El precio se actualizó pero el producto no pudo recuperarse.")
        return item
    except Exception:
        if owns:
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
    # TODO AUDITORÍA DE USUARIOS: validar autorización en el servicio.
    # ENTRADA puede tener permiso distinto; AJUSTE y SALIDA deben ser exclusivos de ADMIN.
    quantity = _qty(quantity)
    movement_type = (movement_type or "").strip().upper()
    if movement_type not in {MOVEMENT_IN, MOVEMENT_OUT, MOVEMENT_ADJUSTMENT}:
        raise ValueError("El tipo de movimiento de inventario no es válido.")
    if quantity < 0 or (quantity == 0 and movement_type != MOVEMENT_ADJUSTMENT):
        raise ValueError("La cantidad debe ser mayor que cero, salvo un ajuste para dejar la existencia en cero.")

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
        clean_reference = (reference or "").strip()
        connection.execute(
            """
            INSERT INTO inventory_movements
                (inventory_item_id, movement_type, quantity, stock_before, stock_after, reference, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (item_id, movement_type, quantity, before, after, clean_reference, created_by, now),
        )
        audit_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_log'"
        ).fetchone()
        if audit_table:
            from app.services import audit_service
            audit_service.log_event(
                user_id=created_by,
                module="INVENTARIO",
                entity_type="INVENTORY_ITEM",
                entity_id=item_id,
                action="INVENTORY_ADJUSTMENT" if movement_type == MOVEMENT_ADJUSTMENT else "INVENTORY_MOVEMENT",
                old_value={"stock": before},
                new_value={
                    "stock": after,
                    "movement_type": movement_type,
                    "quantity": quantity,
                },
                reference=clean_reference,
                reason=clean_reference,
                connection=connection,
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


def update_inventory_item(
    item_id: int,
    *,
    name: str,
    sku: str = "",
    category: str = "GENERAL",
    minimum_stock: float = 0,
    unit_cost: float = 0,
    sale_price: float = 0,
    description: str = "",
    sale_unit: str = "UNIDAD",
    requires_inventory: bool = True,
    changed_by: int | None = None,
    reason: str = "",
) -> InventoryItem:
    """Actualiza datos comerciales sin alterar existencias ni movimientos históricos."""
    # TODO AUDITORÍA DE USUARIOS: esta operación debe rechazar usuarios no ADMIN.
    name = (name or "").strip()
    sku = (sku or "").strip().upper()
    category = (category or "GENERAL").strip() or "GENERAL"
    description = (description or "").strip()
    sale_unit = (sale_unit or "UNIDAD").strip().upper()
    if sale_unit not in {"UNIDAD", "PAQUETE"}:
        raise ValueError("Selecciona si el producto se vende por unidad o paquete.")
    minimum_stock = _qty(minimum_stock)
    unit_cost = _money(unit_cost)
    sale_price = _money(sale_price)
    reason = (reason or "").strip()

    if not name:
        raise ValueError("El nombre del producto es obligatorio.")
    if minimum_stock < 0 or unit_cost < 0 or sale_price < 0:
        raise ValueError("Los valores no pueden ser negativos.")
    if not reason:
        raise ValueError("Escribe el motivo del cambio para conservar la trazabilidad.")

    connection = get_connection()
    try:
        has_sale_price = _has_sale_price_column(connection)
        sale_column = ", sale_price" if has_sale_price else ""
        row = connection.execute(
            f"""
            SELECT sku, name, category, minimum_stock, unit_cost{sale_column}, active
            FROM inventory_items WHERE id = ?
            """,
            (item_id,),
        ).fetchone()
        if row is None:
            raise ValueError("El producto de inventario no existe.")
        active_index = 6 if has_sale_price else 5
        if not row[active_index]:
            raise ValueError("No se puede editar un producto inactivo.")

        previous_item = get_inventory_item(item_id, connection)
        old_value = {
            "sku": previous_item.sku if previous_item else (row[0] or ""),
            "name": previous_item.name if previous_item else (row[1] or ""),
            "category": previous_item.category if previous_item else (row[2] or "GENERAL"),
            "minimum_stock": previous_item.minimum_stock if previous_item else float(row[3] or 0),
            "unit_cost": previous_item.unit_cost if previous_item else _money(row[4]),
            "sale_price": previous_item.sale_price if previous_item else (_money(row[5]) if has_sale_price else 0),
            "description": previous_item.description if previous_item else "",
            "sale_unit": previous_item.sale_unit if previous_item else "UNIDAD",
            "requires_inventory": previous_item.requires_inventory if previous_item else True,
        }
        now = datetime.now().isoformat(timespec="seconds")
        update_fields = [
            ("sku", sku), ("name", name), ("category", category),
            ("minimum_stock", minimum_stock), ("unit_cost", unit_cost),
        ]
        if _has_column(connection, "inventory_items", "description"):
            update_fields.append(("description", description))
        if _has_column(connection, "inventory_items", "sale_unit"):
            update_fields.append(("sale_unit", sale_unit))
        if _has_column(connection, "inventory_items", "requires_inventory"):
            update_fields.append(("requires_inventory", 1 if requires_inventory else 0))
        assignments = ", ".join(f"{column} = ?" for column, _value in update_fields)
        parameters = [value for _column, value in update_fields]
        assignments += ", updated_at = ?"
        parameters.extend([now, item_id])
        connection.execute(
            f"UPDATE inventory_items SET {assignments} WHERE id = ?",
            parameters,
        )
        if _has_sale_price_column(connection):
            set_inventory_sale_price(
                item_id, sale_price, changed_by=changed_by,
                reason=reason, connection=connection,
            )

        audit_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_log'"
        ).fetchone()
        new_value = {
            "sku": sku, "name": name, "category": category,
            "minimum_stock": minimum_stock, "unit_cost": unit_cost,
            "sale_price": sale_price,
            "description": description,
            "sale_unit": sale_unit,
            "requires_inventory": bool(requires_inventory),
        }
        if audit_table:
            from app.services import audit_service
            audit_service.log_event(
                user_id=changed_by,
                module="INVENTARIO",
                entity_type="INVENTORY_ITEM",
                entity_id=item_id,
                action="INVENTORY_ADJUSTMENT",
                old_value=old_value,
                new_value=new_value,
                reference=name,
                reason=reason,
                connection=connection,
            )
        connection.commit()
        item = get_inventory_item(item_id, connection)
        if item is None:
            raise RuntimeError("El producto se actualizó pero no pudo recuperarse.")
        return item
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def set_inventory_item_active(
    item_id: int,
    active: bool,
    *,
    changed_by: int | None = None,
    reason: str = "",
) -> InventoryItem:
    """Desactiva o reactiva un artículo sin borrar su historial."""
    reason = (reason or "").strip()
    if not reason:
        raise ValueError("Escribe el motivo del cambio para conservar la trazabilidad.")

    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT name, active, stock FROM inventory_items WHERE id = ?",
            (item_id,),
        ).fetchone()
        if row is None:
            raise ValueError("El producto de inventario no existe.")
        old_active = bool(row[1])
        new_active = bool(active)
        if old_active != new_active:
            now = datetime.now().isoformat(timespec="seconds")
            connection.execute(
                "UPDATE inventory_items SET active = ?, updated_at = ? WHERE id = ?",
                (1 if new_active else 0, now, item_id),
            )
            audit_table = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='audit_log'"
            ).fetchone()
            if audit_table:
                from app.services import audit_service
                audit_service.log_event(
                    user_id=changed_by,
                    module="INVENTARIO",
                    entity_type="INVENTORY_ITEM",
                    entity_id=item_id,
                    action="INVENTORY_ADJUSTMENT",
                    old_value={"active": old_active, "stock": float(row[2] or 0)},
                    new_value={"active": new_active, "stock": float(row[2] or 0)},
                    reference=row[0] or str(item_id),
                    reason=reason,
                    connection=connection,
                )
        connection.commit()
        item = get_inventory_item(item_id, connection)
        if item is None:
            raise RuntimeError("No se pudo recuperar el producto actualizado.")
        return item
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_inventory_movements(item_id: int | None = None, limit: int = 250) -> list[dict]:
    """Consulta movimientos históricos sin modificar el inventario."""
    connection = get_connection()
    try:
        limit = max(1, min(int(limit), 1000))
        clauses = []
        params = []
        if item_id is not None:
            clauses.append("m.inventory_item_id = ?")
            params.append(int(item_id))
        where = "WHERE " + " AND ".join(clauses) if clauses else ""
        rows = connection.execute(
            f"""
            SELECT m.id, m.inventory_item_id, i.name, i.sku,
                   m.movement_type, m.quantity, m.stock_before, m.stock_after,
                   m.reference, m.service_order_id, m.created_by, m.created_at
            FROM inventory_movements m
            JOIN inventory_items i ON i.id = m.inventory_item_id
            {where}
            ORDER BY m.id DESC
            LIMIT ?
            """,
            (*params, limit),
        ).fetchall()
        return [
            {
                "id": row[0], "item_id": row[1], "name": row[2] or "",
                "sku": row[3] or "", "movement_type": row[4] or "",
                "quantity": float(row[5] or 0), "stock_before": float(row[6] or 0),
                "stock_after": float(row[7] or 0), "reference": row[8] or "",
                "service_order_id": row[9], "created_by": row[10],
                "created_at": row[11] or "",
            }
            for row in rows
        ]
    finally:
        connection.close()


def validate_part_selection(
    source_type: str,
    inventory_item_id: int | None,
    connection=None,
) -> InventoryItem | None:
    source = (source_type or PART_NONE).strip().upper()
    if source not in {PART_NONE, PART_INVENTORY, PART_EXTERNAL, PART_SUPPLIER}:
        raise ValueError("La fuente de la pieza no es válida.")
    if source == PART_NONE:
        if inventory_item_id is not None:
            raise ValueError("Una reparación sin pieza no puede tener inventario seleccionado.")
        return None
    if source in {PART_EXTERNAL, PART_SUPPLIER}:
        if inventory_item_id is not None:
            raise ValueError("Una pieza externa o de proveedor no puede descontar una pieza de inventario.")
        return None
    if inventory_item_id is None:
        raise ValueError("Selecciona la pieza de inventario que se instalará.")
    item = get_inventory_item(inventory_item_id, connection)
    if item is None or not item.active:
        raise ValueError("La pieza de inventario seleccionada no existe o está inactiva.")
    if item.stock < 1:
        raise ValueError(f"La pieza '{item.name}' no tiene existencia disponible.")
    return item


def consume_parts_for_repair(
    service_order_id: int,
    usages: list[dict] | None,
    created_by: int | None = None,
    connection=None,
) -> list[InventoryItem]:
    """Consume las piezas definitivas dentro de la transacción de cierre."""
    rows = list(usages or [])
    if not rows:
        return []

    if connection is None:
        raise ValueError("El consumo definitivo requiere la transacción del cierre.")

    consumed = []
    now = datetime.now().isoformat(timespec="seconds")

    for usage in rows:
        source = (usage.get("source_type") or PART_NONE).strip().upper()
        inventory_item_id = usage.get("inventory_item_id")
        quantity = _qty(usage.get("quantity", 1))
        provider_name = (usage.get("provider_name") or "").strip()
        piece_name = (usage.get("piece_name") or "").strip()
        unit_cost = _money(usage.get("unit_cost", 0))
        usage_type = (usage.get("usage_type") or USAGE_PART).strip().upper()
        repair_item_id = usage.get("repair_item_id")

        if usage_type not in {USAGE_PART, USAGE_SHRINKAGE}:
            raise ValueError("El tipo de uso de pieza no es válido.")
        if usage_type == USAGE_SHRINKAGE and source != PART_INVENTORY:
            raise ValueError("La merma o daño debe corresponder a una pieza de inventario.")

        if quantity <= 0:
            raise ValueError("La cantidad de una pieza debe ser mayor que cero.")
        if source not in {PART_INVENTORY, PART_EXTERNAL, PART_SUPPLIER}:
            raise ValueError("La fuente de la pieza no es válida.")

        if source in {PART_EXTERNAL, PART_SUPPLIER}:
            if inventory_item_id is not None:
                raise ValueError("Una pieza externa o de proveedor no puede usar inventario.")
            if not piece_name:
                raise ValueError("La pieza requiere nombre.")
            if not provider_name:
                raise ValueError("La pieza requiere proveedor.")
            if unit_cost < 0:
                raise ValueError("El costo de la pieza no puede ser negativo.")

            connection.execute(
                """
                INSERT INTO repair_part_usage
                    (service_order_id, source_type, inventory_item_id, quantity,
                     provider_name, unit_cost, piece_name, repair_item_id,
                     created_by, created_at, usage_type)
                VALUES (?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    service_order_id, source, quantity, provider_name, unit_cost,
                    piece_name, repair_item_id, created_by, now, usage_type,
                ),
            )
            consumed.append(None)
            continue

        item = validate_part_selection(
            PART_INVENTORY,
            int(inventory_item_id) if inventory_item_id is not None else None,
            connection=connection,
        )
        if item is None:
            raise ValueError("Selecciona una pieza de inventario.")
        if item.stock < quantity:
            raise ValueError(
                f"No hay existencia suficiente de '{item.name}' para {quantity:g} pieza(s)."
            )

        # El costo queda congelado en el momento de la utilización.
        unit_cost = _money(item.unit_cost)
        before = _qty(item.stock)
        after = _qty(before - quantity)

        connection.execute(
            "UPDATE inventory_items SET stock = ?, updated_at = ? WHERE id = ?",
            (after, now, item.id),
        )
        movement_type = "MERMA" if usage_type == USAGE_SHRINKAGE else "SALIDA"
        movement_label = (
            f"Merma/daño reparación {service_order_id}"
            if usage_type == USAGE_SHRINKAGE
            else f"Consumo reparación {service_order_id}"
        )
        connection.execute(
            """
            INSERT INTO inventory_movements
                (inventory_item_id, movement_type, quantity, stock_before, stock_after,
                 reference, service_order_id, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.id, movement_type, quantity, before, after,
                movement_label, service_order_id, created_by, now,
            ),
        )
        connection.execute(
            """
            INSERT INTO repair_part_usage
                (service_order_id, source_type, inventory_item_id, quantity,
                 provider_name, unit_cost, repair_item_id, created_by, created_at, usage_type)
            VALUES (?, 'INVENTORY', ?, ?, '', ?, ?, ?, ?, ?)
            """,
            (
                service_order_id, item.id, quantity, unit_cost,
                repair_item_id, created_by, now, usage_type,
            ),
        )
        consumed.append(
            InventoryItem(
                id=item.id, sku=item.sku, name=item.name,
                category=item.category, stock=after,
                minimum_stock=item.minimum_stock, unit_cost=unit_cost,
                active=item.active, created_at=item.created_at, updated_at=now,
            )
        )

    return consumed


def consume_part_for_repair(
    service_order_id: int,
    source_type: str,
    inventory_item_id: int | None = None,
    created_by: int | None = None,
    connection=None,
) -> InventoryItem | None:
    """Compatibilidad para el cierre antiguo de una sola pieza."""
    source = (source_type or PART_NONE).strip().upper()
    if source == PART_NONE:
        return None

    usages = [{
        "source_type": source,
        "inventory_item_id": inventory_item_id,
        "quantity": 1,
        "provider_name": "",
        "unit_cost": 0,
    }]
    result = consume_parts_for_repair(
        service_order_id,
        usages,
        created_by=created_by,
        connection=connection,
    )
    return result[0] if result else None


def get_repair_part_usage(service_order_id: int, connection=None) -> dict | None:
    """Compatibilidad: devuelve la primera pieza registrada."""
    rows = get_repair_part_usages(service_order_id, connection=connection)
    return rows[0] if rows else None


def get_repair_part_usages(service_order_id: int, connection=None) -> list[dict]:
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT id, source_type, inventory_item_id, quantity,
                   provider_name, unit_cost, piece_name, repair_item_id,
                   created_by, created_at, usage_type
            FROM repair_part_usage
            WHERE service_order_id = ?
              AND active = 1
            ORDER BY id
            """,
            (service_order_id,),
        ).fetchall()

        result = []
        for row in rows:
            item = get_inventory_item(row[2], connection) if row[2] else None
            result.append({
                "id": row[0],
                "source_type": row[1],
                "inventory_item_id": row[2],
                "quantity": float(row[3] or 0),
                "provider_name": row[4] or "",
                "unit_cost": float(row[5] or 0),
                "piece_name": row[6] or "",
                "repair_item_id": row[7],
                "created_by": row[8],
                "created_at": row[9] or "",
                "usage_type": row[10] or "PART",
                "item": item,
            })
        return result
    finally:
        if owns:
            connection.close()
