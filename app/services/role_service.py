"""CRUD de roles predefinidos y personalizados."""

import re
import unicodedata

from app.database.database import get_connection
from app.services.permission_service import (
    ALL_PERMISSION_KEYS,
    ROLE_DEFAULTS,
    default_permissions_for_role,
)


BUILTIN_NAMES = {
    "ADMIN": "Administrador",
    "CAJERO": "Cajero",
    "TECNICO": "Técnico",
    "USER": "Personal personalizado",
}


def _ensure_builtin_roles(connection):
    for key, name in BUILTIN_NAMES.items():
        connection.execute(
            "INSERT OR IGNORE INTO roles (role_key, name, is_system, active) VALUES (?, ?, 1, 1)",
            (key, name),
        )
    for key, name in BUILTIN_NAMES.items():
        count = connection.execute(
            "SELECT COUNT(*) FROM role_permissions WHERE role_key = ?", (key,)
        ).fetchone()[0]
        if count == 0 and key != "USER":
            allowed = ROLE_DEFAULTS.get(key, set())
            connection.executemany(
                """
                INSERT OR IGNORE INTO role_permissions
                    (role_key, permission_key, allowed, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                """,
                [(key, permission, int(permission in allowed)) for permission in ALL_PERMISSION_KEYS],
            )
    connection.commit()


def list_roles(include_inactive=False):
    connection = get_connection()
    try:
        _ensure_builtin_roles(connection)
        where = "" if include_inactive else "WHERE active = 1"
        rows = connection.execute(
            f"SELECT role_key, name, is_system, active FROM roles {where} ORDER BY "
            "CASE role_key WHEN 'ADMIN' THEN 0 WHEN 'CAJERO' THEN 1 "
            "WHEN 'TECNICO' THEN 2 WHEN 'USER' THEN 3 ELSE 4 END, name"
        ).fetchall()
        return [
            {"role_key": row[0], "name": row[1], "is_system": bool(row[2]), "active": bool(row[3])}
            for row in rows
        ]
    finally:
        connection.close()


def get_role(role_key):
    key = str(role_key or "").strip().upper()
    connection = get_connection()
    try:
        _ensure_builtin_roles(connection)
        row = connection.execute(
            "SELECT role_key, name, is_system, active FROM roles WHERE role_key = ?",
            (key,),
        ).fetchone()
        if not row:
            return None
        return {"role_key": row[0], "name": row[1], "is_system": bool(row[2]), "active": bool(row[3])}
    finally:
        connection.close()


def get_role_permissions(role_key):
    key = str(role_key or "USER").strip().upper()
    if key == "ADMIN":
        return set(ALL_PERMISSION_KEYS)
    if key == "USER":
        return set()

    connection = get_connection()
    try:
        _ensure_builtin_roles(connection)
        rows = connection.execute(
            "SELECT permission_key, allowed FROM role_permissions WHERE role_key = ?",
            (key,),
        ).fetchall()
        if not rows:
            return default_permissions_for_role(key)
        return {permission for permission, allowed in rows if allowed and permission in ALL_PERMISSION_KEYS}
    finally:
        connection.close()


def _save_role_permissions(connection, role_key, permissions):
    chosen = set(permissions or ())
    unknown = chosen.difference(ALL_PERMISSION_KEYS)
    if unknown:
        raise ValueError("El rol contiene permisos que no existen en el catálogo.")
    connection.execute("DELETE FROM role_permissions WHERE role_key = ?", (role_key,))
    connection.executemany(
        """
        INSERT INTO role_permissions (role_key, permission_key, allowed, updated_at)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
        """,
        [(role_key, permission, int(permission in chosen)) for permission in ALL_PERMISSION_KEYS],
    )


def create_role(name, permissions):
    clean_name = " ".join(str(name or "").split())
    if len(clean_name) < 3:
        raise ValueError("El nombre del rol debe tener al menos 3 caracteres.")
    chosen = set(permissions or ())
    if not chosen:
        raise ValueError("Selecciona al menos una acción para el rol.")
    normalized = unicodedata.normalize("NFKD", clean_name).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^A-Za-z0-9]+", "_", normalized).strip("_").upper() or "ROL"
    connection = get_connection()
    try:
        _ensure_builtin_roles(connection)
        existing = connection.execute(
            "SELECT role_key FROM roles WHERE lower(name) = lower(?)", (clean_name,)
        ).fetchone()
        if existing:
            raise ValueError("Ya existe un rol con ese nombre.")
        base = "CUSTOM_" + slug[:36]
        key = base
        suffix = 2
        while connection.execute("SELECT 1 FROM roles WHERE role_key = ?", (key,)).fetchone():
            key = f"{base[:40]}_{suffix}"
            suffix += 1
        connection.execute(
            "INSERT INTO roles (role_key, name, is_system, active) VALUES (?, ?, 0, 1)",
            (key, clean_name),
        )
        _save_role_permissions(connection, key, chosen)
        connection.commit()
        return get_role(key)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def update_role(role_key, name, permissions):
    key = str(role_key or "").strip().upper()
    clean_name = " ".join(str(name or "").split())
    if key in {"ADMIN", "USER"}:
        raise ValueError("Los roles Administrador y Personal personalizado tienen reglas especiales y no se editan aquí.")
    if len(clean_name) < 3:
        raise ValueError("El nombre del rol debe tener al menos 3 caracteres.")
    chosen = set(permissions or ())
    if not chosen:
        raise ValueError("Selecciona al menos una acción para el rol.")

    connection = get_connection()
    try:
        _ensure_builtin_roles(connection)
        existing = connection.execute(
            "SELECT role_key FROM roles WHERE lower(name) = lower(?) AND role_key <> ?",
            (clean_name, key),
        ).fetchone()
        if existing:
            raise ValueError("Ya existe otro rol con ese nombre.")
        row = connection.execute("SELECT is_system FROM roles WHERE role_key = ?", (key,)).fetchone()
        if not row:
            raise ValueError("El rol seleccionado ya no existe.")
        connection.execute(
            "UPDATE roles SET name = ?, updated_at = CURRENT_TIMESTAMP WHERE role_key = ?",
            (clean_name, key),
        )
        _save_role_permissions(connection, key, chosen)
        connection.commit()
        return get_role(key)
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
