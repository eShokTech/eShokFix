import sqlite3

import pytest

from eshokfix_pc.services.desktop import DesktopService
from eshokfix_pc.storage.backup import DatabaseBackup
from eshokfix_pc.storage.database import Database


def test_backup_and_restore_round_trip(tmp_path):
    database = Database(tmp_path / "active.sqlite3")
    service = DesktopService(database)
    original_id = service.save_record("clients", {"name": "Cliente respaldado"})
    backup_path = tmp_path / "backups" / "eshokfix-backup.sqlite3"
    backups = DatabaseBackup(database)

    assert backups.create_backup(backup_path) == backup_path.resolve()

    service.save_record("clients", {"name": "Cliente posterior"})
    backups.restore_backup(backup_path)

    with database.connect() as connection:
        names = [
            row[0]
            for row in connection.execute("SELECT name FROM clients ORDER BY name")
        ]
    assert names == ["Cliente respaldado"]
    assert service.list_rows("clients")[0]["id"] == original_id
    assert database.health_check()


def test_restore_rejects_corrupt_file_without_changing_active_database(tmp_path):
    database = Database(tmp_path / "active.sqlite3")
    service = DesktopService(database)
    service.save_record("clients", {"name": "Debe conservarse"})
    invalid_backup = tmp_path / "broken.sqlite3"
    invalid_backup.write_bytes(b"esto no es sqlite")

    with pytest.raises(ValueError, match="SQLite válida"):
        DatabaseBackup(database).restore_backup(invalid_backup)

    assert service.list_rows("clients")[0]["name"] == "Debe conservarse"
    assert database.health_check()


def test_backup_cannot_overwrite_active_database(tmp_path):
    database = Database(tmp_path / "active.sqlite3")

    with pytest.raises(ValueError, match="sobrescribir"):
        DatabaseBackup(database).create_backup(database.path)


def test_restore_rejects_unrelated_sqlite_database(tmp_path):
    database = Database(tmp_path / "active.sqlite3")
    unrelated = tmp_path / "unrelated.sqlite3"
    with sqlite3.connect(unrelated) as connection:
        connection.execute("CREATE TABLE unrelated (id INTEGER PRIMARY KEY)")

    with pytest.raises(ValueError, match="no corresponde"):
        DatabaseBackup(database).restore_backup(unrelated)



def test_database_connection_closes_after_context_manager(tmp_path):
    database = Database(tmp_path / "connection.sqlite3")

    with database.connect() as connection:
        connection.execute("SELECT 1")

    with pytest.raises(sqlite3.ProgrammingError, match="closed database"):
        connection.execute("SELECT 1")
