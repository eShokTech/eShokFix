from pathlib import Path

from app.database.database import get_connection


BASE_DIR = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = BASE_DIR / "migrations"


def get_migration_files():
    """Devuelve las migraciones SQL ordenadas por nombre."""
    return sorted(MIGRATIONS_DIR.glob("*.sql"))


def get_applied_versions(connection):
    """Obtiene las versiones que ya fueron aplicadas."""
    try:
        rows = connection.execute(
            "SELECT version FROM schema_version ORDER BY version"
        ).fetchall()

        return {row[0] for row in rows}

    except Exception:
        return set()


def get_migration_version(migration_file):
    """Obtiene el número de versión del nombre del archivo."""
    return int(migration_file.stem.split("_")[0])


def run_migrations():
    """Ejecuta todas las migraciones pendientes."""

    connection = get_connection()

    try:
        # La primera migración crea schema_version.
        schema_exists = connection.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'schema_version'
            """
        ).fetchone()

        applied_versions = (
            get_applied_versions(connection)
            if schema_exists
            else set()
        )

        migration_files = get_migration_files()

        for migration_file in migration_files:
            version = get_migration_version(migration_file)

            if version in applied_versions:
                print(f"Migración {version:03d} ya estaba aplicada.")
                continue

            sql = migration_file.read_text(encoding="utf-8")

            # Ejecutamos el SQL de la migración.
            connection.executescript(sql)

            # Registramos la migración aplicada.
            connection.execute(
                """
                INSERT INTO schema_version (version)
                VALUES (?)
                """,
                (version,)
            )

            connection.commit()

            print(
                f"Migración {version:03d} aplicada correctamente."
            )

        print("Migraciones completadas correctamente.")

    except Exception as error:
        connection.rollback()
        print(f"ERROR: no se pudo completar la migración.")
        print(f"Detalle: {error}")
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    run_migrations()