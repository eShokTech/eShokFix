import hashlib
import hmac
import secrets

from app.database.database import get_connection


DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "12345"


def hash_password(password: str, salt: bytes | None = None) -> str:
    """Genera un hash seguro para una contraseña."""

    if salt is None:
        salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        120_000,
    )

    return f"pbkdf2_sha256$120000${salt.hex()}${password_hash.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Comprueba una contraseña contra el hash almacenado."""

    try:
        algorithm, iterations, salt_hex, hash_hex = stored_hash.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        salt = bytes.fromhex(salt_hex)

        calculated_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            int(iterations),
        )

        return hmac.compare_digest(
            calculated_hash.hex(),
            hash_hex,
        )

    except (ValueError, TypeError):
        return False


def ensure_default_admin():
    """Crea el usuario ADMIN inicial si todavía no existe."""

    connection = get_connection()

    try:
        existing_user = connection.execute(
            """
            SELECT id
            FROM users
            WHERE username = ?
            """,
            (DEFAULT_ADMIN_USERNAME,),
        ).fetchone()

        if existing_user is None:
            password_hash = hash_password(DEFAULT_ADMIN_PASSWORD)

            connection.execute(
                """
                INSERT INTO users (
                    username,
                    password_hash,
                    role,
                    active,
                    must_change_password
                )
                VALUES (?, ?, 'ADMIN', 1, 1)
                """,
                (
                    DEFAULT_ADMIN_USERNAME,
                    password_hash,
                ),
            )

            connection.commit()

    finally:
        connection.close()


def authenticate_admin_password(password: str):
    """Valida una contraseña contra cualquier administrador activo."""
    if not password:
        return None

    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT id, username, password_hash, role, active
            FROM users
            WHERE role = 'ADMIN' AND active = 1
            ORDER BY id ASC
            """
        ).fetchall()

        for row in rows:
            if verify_password(password, row[2]):
                return {
                    "id": row[0],
                    "username": row[1],
                    "role": row[3],
                }
        return None
    finally:
        connection.close()


def authenticate(username: str, password: str):
    """Autentica un usuario y devuelve sus datos si son válidos."""

    username = username.strip()

    if not username or not password:
        return None

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                id,
                username,
                password_hash,
                role,
                active,
                must_change_password
            FROM users
            WHERE username = ?
            """,
            (username,),
        ).fetchone()

        if row is None:
            return None

        (
            user_id,
            stored_username,
            stored_password_hash,
            role,
            active,
            must_change_password,
        ) = row

        if not active:
            return None

        if not verify_password(password, stored_password_hash):
            return None

        return {
            "id": user_id,
            "username": stored_username,
            "role": role,
            "must_change_password": bool(must_change_password),
        }

    finally:
        connection.close()