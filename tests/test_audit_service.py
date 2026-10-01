import sqlite3
from pathlib import Path

import pytest

from app.services import audit_service


ROOT = Path(__file__).resolve().parents[1]


def connection():
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password_hash TEXT
    );
    """)
    conn.executescript(
        (ROOT / "migrations" / "030_audit_log.sql").read_text(encoding="utf-8")
    )
    conn.execute("INSERT INTO users (username, password_hash) VALUES ('admin', 'x')")
    conn.commit()
    return conn


def test_audit_keeps_before_and_after_values():
    conn = connection()
    try:
        event_id = audit_service.log_event(
            user_id=1,
            module="POS_TECNICO",
            entity_type="REPAIR_TECHNICAL_OPERATION",
            entity_id=7,
            action="TECHNICAL_CLOSE",
            old_value={"status": "OPEN"},
            new_value={"status": "CLOSED", "result": 310},
            reference="ORD-00007",
            connection=conn,
        )
        event = audit_service.get_events(entity_type="REPAIR_TECHNICAL_OPERATION", connection=conn)[0]
        assert event["id"] == event_id
        assert '"status": "OPEN"' in event["old_value"]
        assert '"result": 310' in event["new_value"]
    finally:
        conn.close()


def test_delicate_action_requires_reason():
    conn = connection()
    try:
        with pytest.raises(ValueError, match="motivo"):
            audit_service.log_event(
                user_id=1,
                module="GARANTIAS",
                entity_type="SERVICE_ORDER",
                entity_id=1,
                action="WARRANTY_OVERRIDE",
                new_value={"days": 90},
                connection=conn,
            )
    finally:
        conn.close()
