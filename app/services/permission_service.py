"""Centralized permission definitions and enforcement for eShokFix."""

from app.database.database import get_connection


# Every permission is explicit. UI visibility is not the security boundary:
# call has_permission before opening a module or executing a protected action.
PERMISSION_GROUPS = {
    "General": [
        ("home.view", "Abrir Inicio"),
    ],
    "Clientes": [
        ("clients.view", "Consultar clientes"),
        ("clients.create", "Crear clientes"),
        ("clients.edit", "Editar clientes"),
        ("clients.delete", "Eliminar clientes"),
    ],
    "Servicios": [
        ("services.view", "Consultar órdenes de servicio"),
        ("services.create", "Crear órdenes de servicio"),
        ("services.edit", "Editar órdenes y diagnósticos"),
        ("services.deliver", "Entregar o cerrar reparaciones"),
    ],
    "Inventario": [
        ("inventory.view", "Consultar inventario"),
        ("inventory.manage", "Registrar entradas, salidas y ajustes"),
        ("inventory.edit_prices", "Modificar costos y precios"),
    ],
    "POS": [
        ("pos.view", "Abrir punto de venta"),
        ("pos.sell", "Registrar ventas y cobros"),
        ("pos.discount", "Aplicar descuentos"),
        ("pos.returns", "Procesar devoluciones"),
    ],
    "Reportes": [
        ("reports.view", "Consultar reportes"),
    ],
    "Garantías": [
        ("warranties.view", "Consultar garantías"),
        ("warranties.manage", "Administrar garantías"),
    ],
    "Caja": [
        ("cash_cut.view", "Consultar corte de caja"),
        ("cash_cut.close", "Cerrar corte de caja"),
    ],
    "Configuración": [
        ("settings.view", "Abrir configuración"),
        ("settings.manage", "Modificar configuración del taller"),
        ("users.manage", "Crear usuarios y modificar permisos"),
    ],
}

ALL_PERMISSION_KEYS = tuple(
    key
    for entries in PERMISSION_GROUPS.values()
    for key, _label in entries
)

# Role presets are starting points only. An administrator may customize each
# user's permissions independently in the user editor.
ROLE_DEFAULTS = {
    "ADMIN": set(ALL_PERMISSION_KEYS),
    "CAJERO": {
        "home.view", "clients.view", "clients.create", "clients.edit",
        "services.view", "pos.view", "pos.sell", "cash_cut.view",
    },
    "TECNICO": {
        "home.view", "clients.view", "services.view", "services.edit",
        "services.deliver", "warranties.view",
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
    """Return whether a logged-in user may perform an action.

    ADMIN is always allowed. Non-admins use explicit saved permissions when
    present; otherwise their role preset is used until an administrator saves
    a customized permission set.
    """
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
