from pathlib import Path
import sqlite3


BASE_DIR = Path(__file__).resolve().parents[2]
DATABASE_DIR = BASE_DIR / "data"
DATABASE_FILE = DATABASE_DIR / "eshokfix.db"


def get_connection():
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DATABASE_FILE,
        autocommit=True,
    )

    connection.execute("PRAGMA foreign_keys = ON;")

    connection.autocommit = False

    return connection