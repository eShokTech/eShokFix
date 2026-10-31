from pathlib import Path

from app.database.database import get_connection


BASE_DIR = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = BASE_DIR / "migrations"

# These historical migration numbers collided. Existing installations may have
# recorded the number while applying only the first file with that prefix.
# Reconcile the known missing columns idempotently instead of rerunning ALTERs.
_LEGACY_DUPLICATE_COLUMNS = {
    "service_order_warranties": {
        "labor_warranty_days": "INTEGER NOT NULL DEFAULT 0",
        "piece_warranty_days": "INTEGER NOT NULL DEFAULT 0",
    },
    "service_orders": {
        "customer_provided_piece": "INTEGER NOT NULL DEFAULT 0",
    },
}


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


def _table_exists(connection, table_name):
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def _ensure_column(connection, table_name, column_name, definition):
    """Add a known compatibility column only when the table lacks it."""
    if not _table_exists(connection, table_name):
        return False
    columns = {
        row[1] for row in connection.execute(
            f'PRAGMA table_info("{table_name}")'
        ).fetchall()
    }
    if column_name in columns:
        return False
    # Table and column names come only from the fixed internal mapping above.
    connection.execute(
        f'ALTER TABLE "{table_name}" ADD COLUMN "{column_name}" {definition}'
    )
    return True


def _reconcile_legacy_duplicate_columns(connection):
    """Safely repair columns omitted by historical duplicate version numbers."""
    changed = []
    for table_name, columns in _LEGACY_DUPLICATE_COLUMNS.items():
        for column_name, definition in columns.items():
            if _ensure_column(connection, table_name, column_name, definition):
                changed.append(f"{table_name}.{column_name}")
    if changed:
        connection.commit()
        print("Compatibilidad de migraciones reparada: " + ", ".join(changed))


def run_migrations():
    """Ejecuta migraciones pendientes y repara colisiones históricas conocidas."""
    connection = get_connection()
    try:
        schema_exists = connection.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table'
            AND name = 'schema_version'
            """
        ).fetchone()

        applied_versions = (
            get_applied_versions(connection) if schema_exists else set()
        )

        for migration_file in get_migration_files():
            version = get_migration_version(migration_file)
            if version in applied_versions:
                print(f"Migración {version:03d} ya estaba aplicada.")
                continue

            sql = migration_file.read_text(encoding="utf-8")
            connection.executescript(sql)
            connection.execute(
                "INSERT INTO schema_version (version) VALUES (?)",
                (version,),
            )
            connection.commit()
            applied_versions.add(version)
            print(f"Migración {version:03d} aplicada correctamente.")

        _reconcile_legacy_duplicate_columns(connection)
        print("Migraciones completadas correctamente.")
    except Exception as error:
        connection.rollback()
        print("ERROR: no se pudo completar la migración.")
        print(f"Detalle: {error}")
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    run_migrations()
