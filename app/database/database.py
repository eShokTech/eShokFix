from pathlib import Path
import sqlite3


# Carpeta raíz del proyecto
BASE_DIR = Path(__file__).resolve().parents[2]

# Ubicación de la base de datos
DATABASE_DIR = BASE_DIR / "data"
DATABASE_FILE = DATABASE_DIR / "eshokfix.db"


def get_connection():
    """
    Crea y devuelve una conexión a la base de datos de eShokFix.
    """

    DATABASE_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DATABASE_FILE,
        autocommit=False
    )

    connection.execute("PRAGMA foreign_keys = ON;")

    return connection