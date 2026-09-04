from app.database.database import get_connection


def is_initial_setup_completed() -> bool:
    """Comprueba si la configuración inicial ya fue completada."""

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT value
            FROM app_settings
            WHERE key = 'initial_setup_completed'
            """
        ).fetchone()

        return row is not None and row[0] == "1"

    finally:
        connection.close()