from __future__ import annotations

import os
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

from eshokfix_pc.storage.database import Database


class DatabaseBackup:
    """Create and restore consistent SQLite backups without copying live WAL files."""

    REQUIRED_TABLES = {"app_meta", "clients", "service_orders", "inventory_items", "users"}

    def __init__(self, database: Database) -> None:
        self.database = database

    @staticmethod
    def _validate(path: Path) -> None:
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError("El archivo de respaldo está vacío o no existe.")
        uri = f"file:{path.resolve().as_posix()}?mode=ro"
        try:
            with closing(sqlite3.connect(uri, uri=True, timeout=15)) as connection:
                result = connection.execute("PRAGMA quick_check").fetchone()
                if not result or result[0] != "ok":
                    raise ValueError("La base de datos no superó la comprobación de integridad.")
                tables = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    )
                }
                missing = DatabaseBackup.REQUIRED_TABLES - tables
                if missing:
                    raise ValueError("El respaldo no corresponde a eShokFix o está incompleto.")
        except sqlite3.DatabaseError as exc:
            raise ValueError("El archivo no es una base de datos SQLite válida.") from exc

    def create_backup(self, destination: Path) -> Path:
        target = Path(destination).expanduser().resolve()
        source = self.database.path.resolve()
        if target == source:
            raise ValueError("El respaldo no puede sobrescribir la base de datos activa.")
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
        try:
            with closing(self.database.connect()) as origin:
                with closing(sqlite3.connect(temporary)) as backup:
                    origin.backup(backup)
                    result = backup.execute("PRAGMA integrity_check").fetchone()
                    if not result or result[0] != "ok":
                        raise ValueError("El respaldo generado no superó la comprobación de integridad.")
            self._validate(temporary)
            os.replace(temporary, target)
            return target
        finally:
            temporary.unlink(missing_ok=True)

    def restore_backup(self, source: Path) -> Path:
        backup_path = Path(source).expanduser().resolve()
        target = self.database.path.resolve()
        if backup_path == target:
            raise ValueError("Selecciona un archivo de respaldo distinto a la base activa.")
        self._validate(backup_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.restore")
        try:
            source_uri = f"file:{backup_path.as_posix()}?mode=ro"
            with closing(sqlite3.connect(source_uri, uri=True, timeout=15)) as origin:
                with closing(sqlite3.connect(temporary)) as restored:
                    origin.backup(restored)
                    result = restored.execute("PRAGMA integrity_check").fetchone()
                    if not result or result[0] != "ok":
                        raise ValueError("La restauración temporal no superó la comprobación de integridad.")
            self._validate(temporary)
            os.replace(temporary, target)
            Path(f"{target}-wal").unlink(missing_ok=True)
            Path(f"{target}-shm").unlink(missing_ok=True)
            return target
        finally:
            temporary.unlink(missing_ok=True)
