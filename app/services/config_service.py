from app.database.database import get_connection


def get_setting(
    key: str,
    default: str | None = None,
) -> str | None:
    """Obtiene una configuración guardada en app_settings."""

    key = (key or "").strip()

    if not key:
        raise ValueError("La clave de configuración es obligatoria.")

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT value
            FROM app_settings
            WHERE key = ?
            """,
            (key,),
        ).fetchone()

        if row is None:
            return default

        return row[0]

    finally:
        connection.close()


def set_setting(
    key: str,
    value: str,
) -> None:
    """Guarda o actualiza una configuración en app_settings."""

    key = (key or "").strip()

    if not key:
        raise ValueError("La clave de configuración es obligatoria.")

    if value is None:
        value = ""

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO app_settings (
                key,
                value
            )
            VALUES (?, ?)
            ON CONFLICT(key)
            DO UPDATE SET
                value = excluded.value
            """,
            (
                key,
                str(value),
            ),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_setting(key: str) -> None:
    """Elimina una configuración guardada."""

    key = (key or "").strip()

    if not key:
        raise ValueError("La clave de configuración es obligatoria.")

    connection = get_connection()

    try:
        connection.execute(
            """
            DELETE FROM app_settings
            WHERE key = ?
            """,
            (key,),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()