"""Centralized permission definitions and enforcement for eShokFix."""

from app.database.database import get_connection


# Permissions are enforced at the action entry point, not only by hiding UI.
PERMISSION_GROUPS = {
    "Inicio": [
        ("home.view", "Abrir Inicio"),
    ],
    "Clientes": [
        ("clients.view", "Acceder a Clientes"),
        ("clients.create", "Crear clientes"),
        ("clients.edit", "Editar datos de clientes"),
        ("clients.delete", "Eliminar clientes"),
    ],
    "Servicios y expedientes": [
        ("services.view", "Acceder a Servicios y expedientes"),
        ("services.create", "Crear expedientes"),
        ("services.edit", "Editar expedientes"),
        ("services.change_status", "Cambiar estado de expedientes"),
        ("services.assign", "Asignar técnico"),
        ("services.close", "Marcar reparación como lista para entrega"),
        ("services.discount.apply", "Aplicar promociones o descuentos en reparaciones"),
        ("services.fidelity.apply", "Aplicar o retirar beneficios de Fidelidad en reparaciones"),
        ("services.warranty.override", "Modificar la garantía de un cobro"),
    ],
    "Inventario": [
        ("inventory.view", "Acceder a Inventario"),
        ("inventory.create", "Crear productos"),
        ("inventory.edit", "Editar productos y precios"),
        ("inventory.delete", "Desactivar o eliminar productos"),
        ("inventory.stock.adjust", "Ajustar existencias manualmente"),
    ],
    "POS y ventas": [
        ("pos.view", "Acceder al punto de venta"),
        ("pos.sale.create", "Registrar ventas"),
        ("pos.discount.apply", "Aplicar descuentos manuales en ventas"),
        ("pos.price.override", "Modificar el precio de una venta"),
        ("pos.sale.cancel", "Cancelar ventas"),
        ("pos.sale.return", "Procesar devoluciones"),
        ("pos.fidelity.apply", "Aplicar beneficios de Fidelidad en ventas"),
    ],
    "Caja": [
        ("cash_cut.view", "Acceder al corte de caja"),
        ("cash_cut.close", "Realizar y cerrar corte de caja"),
        ("cash.movement.create", "Registrar entradas o salidas manuales de caja"),
    ],
    "Reportes": [
        ("reports.view", "Acceder a Reportes"),
        ("reports.export", "Exportar reportes"),
    ],
    "Garantías": [
        ("warranties.view", "Acceder al centro de garantías"),
        ("warranties.resolve", "Resolver o cerrar reclamaciones de garantía"),
    ],
    "Configuración": [
        ("settings.manage", "Modificar configuración del taller"),
        ("users.manage", "Administrar usuarios y permisos"),
        ("commercial_rules.manage", "Modificar reglas comerciales y Fidelidad"),
        ("promotions.manage", "Crear o modificar promociones"),
        ("payments.manage", "Modificar métodos de pago y monedas"),
    ],
}

ALL_PERMISSION_KEYS = tuple(
    key for entries in PERMISSION_GROUPS.values() for key, _label in entries
)

ROLE_DEFAULTS = {
    "ADMIN": set(ALL_PERMISSION_KEYS),
    "CAJERO": {
        "home.view", "clients.view", "clients.create", "clients.edit",
        "services.view", "pos.view", "pos.sale.create", "cash_cut.view",
        "pos.fidelity.apply",
    },
    "TECNICO": {
        "home.view", "services.view", "services.edit", "services.change_status",
        "services.assign", "warranties.view",
    },
    "USER": {"home.view"},
}


def default_permissions_for_role(role: str) -> set[str]:
    return set(ROLE_DEFAULTS.get((role or "USER").upper(), ROLE_DEFAULTS["USER"]))


def get_user_permissions(user_id: int) -> set[str]:
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT permission_key FROM user_permissions WHERE user_id = ? AND allowed = 1",
            (int(user_id),),
        ).fetchall()
        return {row[0] for row in rows}
    finally:
        connection.close()


def replace_user_permissions(user_id: int, permissions) -> None:
    chosen = set(permissions or ())
    unknown = chosen.difference(ALL_PERMISSION_KEYS)
    if unknown:
        raise ValueError("Se intentó guardar un permiso desconocido.")

    connection = get_connection()
    try:
        exists = connection.execute(
            "SELECT id FROM users WHERE id = ?", (int(user_id),)
        ).fetchone()
        if not exists:
            raise ValueError("El usuario ya no existe.")

        connection.execute("DELETE FROM user_permissions WHERE user_id = ?", (int(user_id),))
        connection.executemany(
            """
            INSERT INTO user_permissions (user_id, permission_key, allowed, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """,
            [(int(user_id), key, 1 if key in chosen else 0) for key in ALL_PERMISSION_KEYS],
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def has_permission(user, permission_key: str) -> bool:
    """Return whether a logged-in user may perform a protected action."""
    if not user:
        return False
    role = str(user.get("role") or "USER").upper()
    if role == "ADMIN":
        return True
    if permission_key not in ALL_PERMISSION_KEYS:
        return False

    user_id = user.get("id")
    if user_id is not None:
        connection = get_connection()
        try:
            row = connection.execute(
                "SELECT allowed FROM user_permissions WHERE user_id = ? AND permission_key = ?",
                (int(user_id), permission_key),
            ).fetchone()
            if row is not None:
                return bool(row[0])
            any_saved = connection.execute(
                "SELECT 1 FROM user_permissions WHERE user_id = ? LIMIT 1",
                (int(user_id),),
            ).fetchone()
            if any_saved:
                return False
        finally:
            connection.close()
    return permission_key in default_permissions_for_role(role)
