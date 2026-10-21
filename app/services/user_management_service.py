"""User administration operations for the Settings > Users module."""

from app.database.database import get_connection
from app.services.auth_service import hash_password
from app.services.permission_service import replace_user_permissions
from app.services.role_service import get_role, list_roles


def valid_role_keys():
    return tuple(role['role_key'] for role in list_roles())


def list_users():
    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT id, username, role, active, must_change_password, created_at
            FROM users
            ORDER BY CASE role WHEN 'ADMIN' THEN 0 WHEN 'CAJERO' THEN 1
                     WHEN 'TECNICO' THEN 2 WHEN 'USER' THEN 3 ELSE 4 END,
                     username COLLATE NOCASE
            """
        ).fetchall()
        return [
            {
                "id": row[0], "username": row[1], "role": row[2],
                "active": bool(row[3]), "must_change_password": bool(row[4]),
                "created_at": row[5],
            }
            for row in rows
        ]
    finally:
        connection.close()


def get_user(user_id: int):
    return next((u for u in list_users() if u["id"] == int(user_id)), None)


def create_user(username: str, password: str, role: str, permissions=None):
    username = (username or "").strip()
    role = (role or "USER").upper()
    if len(username) < 3:
        raise ValueError("El usuario debe tener al menos 3 caracteres.")
    if len(password or "") < 6:
        raise ValueError("La contraseña debe tener al menos 6 caracteres.")
    if get_role(role) is None:
        raise ValueError("El rol seleccionado no existe o está desactivado.")

    connection = get_connection()
    try:
        connection.execute(
            """
            INSERT INTO users (username, password_hash, role, active, must_change_password)
            VALUES (?, ?, ?, 1, 1)
            """,
            (username, hash_password(password), role),
        )
        user_id = connection.execute("SELECT last_insert_rowid()").fetchone()[0]
        connection.commit()
    except Exception as exc:
        connection.rollback()
        if "UNIQUE" in str(exc).upper():
            raise ValueError("Ya existe un usuario con ese nombre.") from exc
        raise
    finally:
        connection.close()

    if role != "ADMIN":
        replace_user_permissions(user_id, set(permissions or ()))
    return get_user(user_id)


def update_user(user_id: int, role: str, permissions, active: bool, new_password: str = ""):
    user_id = int(user_id)
    role = (role or "USER").upper()
    if get_role(role) is None:
        raise ValueError("El rol seleccionado no existe o está desactivado.")

    connection = get_connection()
    try:
        target = connection.execute(
            "SELECT id, role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not target:
            raise ValueError("El usuario ya no existe.")

        if target[1] == "ADMIN" and (role != "ADMIN" or not active):
            active_admins = connection.execute(
                "SELECT COUNT(*) FROM users WHERE role = 'ADMIN' AND active = 1"
            ).fetchone()[0]
            if active_admins <= 1:
                raise ValueError("No puedes desactivar o degradar al último administrador activo.")

        connection.execute(
            "UPDATE users SET role = ?, active = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (role, 1 if active else 0, user_id),
        )
        if new_password:
            if len(new_password) < 6:
                raise ValueError("La nueva contraseña debe tener al menos 6 caracteres.")
            connection.execute(
                """
                UPDATE users SET password_hash = ?, must_change_password = 1,
                    updated_at = CURRENT_TIMESTAMP WHERE id = ?
                """,
                (hash_password(new_password), user_id),
            )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    # Los permisos de una cuenta existente se guardan únicamente desde
    # la acción explícita «Guardar permisos» de la interfaz.
    if role == "ADMIN":
        connection = get_connection()
        try:
            connection.execute("DELETE FROM user_permissions WHERE user_id = ?", (user_id,))
            connection.commit()
        finally:
            connection.close()
    return get_user(user_id)
