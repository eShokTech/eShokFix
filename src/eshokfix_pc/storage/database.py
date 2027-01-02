from __future__ import annotations

import sqlite3
from pathlib import Path

from platformdirs import user_data_path

APP_VERSION = 1
SCHEMA = r"""
CREATE TABLE IF NOT EXISTS app_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS clients (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT, whatsapp TEXT, email TEXT,
 address TEXT, notes TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 version INTEGER NOT NULL DEFAULT 1, deleted_at TEXT
);
CREATE TABLE IF NOT EXISTS suppliers (id TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT, whatsapp TEXT, email TEXT, address TEXT, notes TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1, deleted_at TEXT);
CREATE TABLE IF NOT EXISTS supplier_catalog_items (
 id TEXT PRIMARY KEY, supplier_id TEXT NOT NULL REFERENCES suppliers(id),
 name TEXT NOT NULL, barcode TEXT NOT NULL DEFAULT '', sku TEXT NOT NULL DEFAULT '',
 category TEXT NOT NULL DEFAULT 'Refacciones', stock REAL NOT NULL DEFAULT 0,
 cost REAL NOT NULL DEFAULT 0, markup_type TEXT NOT NULL DEFAULT 'PERCENT',
 markup_value REAL NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1,
 updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_supplier_catalog_supplier ON supplier_catalog_items(supplier_id,active,name);
CREATE TABLE IF NOT EXISTS devices (
 id TEXT PRIMARY KEY, client_id TEXT NOT NULL REFERENCES clients(id), brand TEXT,
 model TEXT, color TEXT, imei TEXT, serial TEXT, accessories TEXT,
 condition_note TEXT, notes TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 version INTEGER NOT NULL DEFAULT 1, deleted_at TEXT
);
CREATE TABLE IF NOT EXISTS service_orders (
 id TEXT PRIMARY KEY, folio TEXT NOT NULL UNIQUE, client_id TEXT NOT NULL REFERENCES clients(id),
 device_id TEXT REFERENCES devices(id), status TEXT NOT NULL, failure_description TEXT NOT NULL,
 diagnosis TEXT NOT NULL DEFAULT '', technician TEXT NOT NULL DEFAULT '', received_at TEXT NOT NULL,
 estimated_delivery_at TEXT, delivered_at TEXT, labor REAL NOT NULL DEFAULT 0,
 parts_total REAL NOT NULL DEFAULT 0, discount REAL NOT NULL DEFAULT 0, total REAL NOT NULL DEFAULT 0,
 paid REAL NOT NULL DEFAULT 0, deposit REAL NOT NULL DEFAULT 0, warranty_days INTEGER NOT NULL DEFAULT 30,
 notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
 version INTEGER NOT NULL DEFAULT 1, deleted_at TEXT
);
CREATE TABLE IF NOT EXISTS order_events (
 id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES service_orders(id), from_status TEXT,
 to_status TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
 actor TEXT NOT NULL DEFAULT 'Administrador'
);
CREATE TABLE IF NOT EXISTS evidences (
 id TEXT PRIMARY KEY, order_id TEXT NOT NULL REFERENCES service_orders(id), file_path TEXT NOT NULL,
 file_hash TEXT, caption TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL DEFAULT 'photo', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS payments (
 id TEXT PRIMARY KEY, order_id TEXT REFERENCES service_orders(id), amount REAL NOT NULL,
 method TEXT NOT NULL, reference TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inventory_items (
 id TEXT PRIMARY KEY, sku TEXT UNIQUE, name TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'General',
 stock REAL NOT NULL DEFAULT 0, min_stock REAL NOT NULL DEFAULT 0, cost REAL NOT NULL DEFAULT 0,
 price REAL NOT NULL DEFAULT 0, wholesale_price REAL, location TEXT NOT NULL DEFAULT '',
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL, version INTEGER NOT NULL DEFAULT 1, deleted_at TEXT
);
CREATE TABLE IF NOT EXISTS inventory_price_history (
 id TEXT PRIMARY KEY, inventory_item_id TEXT NOT NULL REFERENCES inventory_items(id),
 old_price REAL NOT NULL, new_price REAL NOT NULL, changed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS inventory_movements (
 id TEXT PRIMARY KEY, item_id TEXT NOT NULL REFERENCES inventory_items(id), movement_type TEXT NOT NULL,
 quantity REAL NOT NULL, reason TEXT NOT NULL DEFAULT '', related_order_id TEXT,
 created_at TEXT NOT NULL, device_id TEXT
);
CREATE TABLE IF NOT EXISTS sales (
 id TEXT PRIMARY KEY, folio TEXT NOT NULL UNIQUE, client_id TEXT REFERENCES clients(id),
 subtotal REAL NOT NULL, discount REAL NOT NULL DEFAULT 0, total REAL NOT NULL,
 payment_method TEXT NOT NULL, amount_paid REAL NOT NULL, notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS purchases (id TEXT PRIMARY KEY, folio TEXT NOT NULL UNIQUE, supplier_id TEXT REFERENCES suppliers(id), subtotal REAL NOT NULL, discount REAL NOT NULL DEFAULT 0, total REAL NOT NULL, status TEXT NOT NULL DEFAULT 'RECIBIDA', payment_method TEXT NOT NULL DEFAULT 'PENDIENTE', amount_paid REAL NOT NULL DEFAULT 0, notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS purchase_items (id TEXT PRIMARY KEY, purchase_id TEXT NOT NULL REFERENCES purchases(id), item_id TEXT REFERENCES inventory_items(id), description TEXT NOT NULL, quantity REAL NOT NULL, unit_cost REAL NOT NULL, line_total REAL NOT NULL);
CREATE TABLE IF NOT EXISTS purchase_payments (id TEXT PRIMARY KEY, purchase_id TEXT NOT NULL REFERENCES purchases(id), amount REAL NOT NULL, method TEXT NOT NULL, reference TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sale_items (
 id TEXT PRIMARY KEY, sale_id TEXT NOT NULL REFERENCES sales(id), item_id TEXT REFERENCES inventory_items(id),
 description TEXT NOT NULL, quantity REAL NOT NULL, unit_price REAL NOT NULL, line_total REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS purchase_return_items (
 id TEXT PRIMARY KEY, return_id TEXT NOT NULL REFERENCES purchase_returns(id),
 purchase_item_id TEXT NOT NULL, item_id TEXT, quantity REAL NOT NULL, amount REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sale_returns (
 id TEXT PRIMARY KEY, sale_id TEXT NOT NULL REFERENCES sales(id), amount REAL NOT NULL,
 reason TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sale_return_items (
 id TEXT PRIMARY KEY, return_id TEXT NOT NULL REFERENCES sale_returns(id),
 sale_item_id TEXT NOT NULL, item_id TEXT, quantity REAL NOT NULL, amount REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS purchase_returns (
 id TEXT PRIMARY KEY, purchase_id TEXT NOT NULL REFERENCES purchases(id), amount REAL NOT NULL,
 reason TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cash_movements (
 id TEXT PRIMARY KEY, movement_type TEXT NOT NULL, amount REAL NOT NULL, concept TEXT NOT NULL,
 reference TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, related_order_id TEXT, related_sale_id TEXT
);
CREATE TABLE IF NOT EXISTS quotations (
 id TEXT PRIMARY KEY, folio TEXT NOT NULL UNIQUE, client_id TEXT REFERENCES clients(id),
 status TEXT NOT NULL DEFAULT 'PENDIENTE', subtotal REAL NOT NULL DEFAULT 0,
 discount REAL NOT NULL DEFAULT 0, total REAL NOT NULL DEFAULT 0,
 valid_until TEXT, notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quotation_items (
 id TEXT PRIMARY KEY, quotation_id TEXT NOT NULL REFERENCES quotations(id),
 item_id TEXT, description TEXT NOT NULL, quantity REAL NOT NULL,
 unit_price REAL NOT NULL, line_total REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS cash_cuts (
 id TEXT PRIMARY KEY, opened_at TEXT NOT NULL, closed_at TEXT NOT NULL, expected REAL NOT NULL,
 counted REAL NOT NULL, difference REAL NOT NULL, notes TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS warranties (
 id TEXT PRIMARY KEY, order_id TEXT NOT NULL UNIQUE REFERENCES service_orders(id),
 starts_at TEXT NOT NULL, ends_at TEXT NOT NULL, days INTEGER NOT NULL, terms TEXT NOT NULL DEFAULT '',
 status TEXT NOT NULL DEFAULT 'VIGENTE'
);
CREATE TABLE IF NOT EXISTS users (
 id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, display_name TEXT NOT NULL,
 role TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
 password_salt TEXT, password_hash TEXT, permissions_json TEXT NOT NULL DEFAULT '[]',
 failed_attempts INTEGER NOT NULL DEFAULT 0, locked_until TEXT, last_login_at TEXT
);
CREATE TABLE IF NOT EXISTS auth_sessions (
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
 token_hash TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, last_seen_at TEXT NOT NULL,
 expires_at TEXT NOT NULL, revoked_at TEXT
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_log (
 id TEXT PRIMARY KEY, entity TEXT NOT NULL, entity_id TEXT, action TEXT NOT NULL,
 detail TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL, actor TEXT NOT NULL DEFAULT 'Administrador'
);
CREATE TABLE IF NOT EXISTS sync_outbox (
 event_id TEXT PRIMARY KEY, entity TEXT NOT NULL, entity_id TEXT NOT NULL, operation TEXT NOT NULL,
 payload TEXT NOT NULL, created_at TEXT NOT NULL, sync_state TEXT NOT NULL DEFAULT 'PENDING',
 attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT
);
CREATE TABLE IF NOT EXISTS lectura_entity_map (entity TEXT NOT NULL, local_id TEXT NOT NULL, remote_id TEXT NOT NULL, last_sequence INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(entity,local_id), UNIQUE(entity,remote_id));
CREATE TABLE IF NOT EXISTS lectura_sync_state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS lectura_inbox (event_id TEXT PRIMARY KEY, sequence INTEGER NOT NULL, entity_type TEXT NOT NULL, remote_entity_id TEXT NOT NULL, action TEXT NOT NULL, payload TEXT NOT NULL, received_at TEXT NOT NULL, applied_at TEXT);
CREATE TABLE IF NOT EXISTS sync_inbox (
 event_id TEXT PRIMARY KEY, received_at TEXT NOT NULL, applied_at TEXT
);
CREATE TABLE IF NOT EXISTS sync_conflicts (
 id TEXT PRIMARY KEY, entity TEXT NOT NULL, entity_id TEXT NOT NULL, local_payload TEXT NOT NULL,
 remote_payload TEXT NOT NULL, detected_at TEXT NOT NULL, resolution TEXT
);
CREATE INDEX IF NOT EXISTS idx_orders_status ON service_orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_client ON service_orders(client_id);
CREATE INDEX IF NOT EXISTS idx_outbox_state ON sync_outbox(sync_state, created_at);
CREATE INDEX IF NOT EXISTS idx_inventory_sku ON inventory_items(sku);
CREATE INDEX IF NOT EXISTS idx_cash_created ON cash_movements(created_at);
"""


class ClosingConnection(sqlite3.Connection):
    """Commit or roll back a context-managed connection, then release it."""

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


class Database:
    def __init__(self, path: Path | None = None) -> None:
        root = Path(user_data_path("eShokFix", "eShokTech"))
        root.mkdir(parents=True, exist_ok=True)
        self.path = path or root / "eshokfix_desktop.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=15, factory=ClosingConnection)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA busy_timeout = 15000")
        return db

    def initialize(self) -> None:
        with self.connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(SCHEMA)
            self._ensure_columns(db)
            db.execute(
                "INSERT INTO app_meta(key, value) VALUES('schema_version', ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (str(APP_VERSION),),
            )

    @staticmethod
    def _ensure_columns(db: sqlite3.Connection) -> None:
        additions = {
            "inventory_items": {"barcode": "TEXT", "active": "INTEGER NOT NULL DEFAULT 1"},
            "devices": {"device_type": "TEXT NOT NULL DEFAULT 'Teléfono'", "color": "TEXT", "imei": "TEXT", "serial": "TEXT", "accessories": "TEXT", "condition_note": "TEXT"},
            "service_orders": {"deposit": "REAL NOT NULL DEFAULT 0", "delivered_at": "TEXT"},
            "purchases": {"paid": "REAL NOT NULL DEFAULT 0", "received_at": "TEXT"},
            "purchase_items": {"received_quantity": "REAL NOT NULL DEFAULT 0", "returned_quantity": "REAL NOT NULL DEFAULT 0"},
            "sale_items": {"returned_quantity": "REAL NOT NULL DEFAULT 0"},
            "sales": {"status": "TEXT NOT NULL DEFAULT 'COMPLETED'"},
            "cash_movements": {"payment_method": "TEXT", "related_purchase_id": "TEXT"},
            "users": {"password_salt": "TEXT", "password_hash": "TEXT", "permissions_json": "TEXT NOT NULL DEFAULT '[]'", "failed_attempts": "INTEGER NOT NULL DEFAULT 0", "locked_until": "TEXT", "last_login_at": "TEXT"},
        }
        for table, columns in additions.items():
            existing = {row[1] for row in db.execute(f"PRAGMA table_info({table})").fetchall()}
            for column, declaration in columns.items():
                if column not in existing:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {declaration}")

    def health_check(self) -> bool:
        with self.connect() as db:
            return db.execute("PRAGMA quick_check").fetchone()[0] == "ok"
