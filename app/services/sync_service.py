"""Persistence primitives for eShokFix offline synchronization.

This module deliberately does not mutate business tables. A future sync
endpoint must validate permissions and invoke the relevant domain service
before recording a successful inbox result.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from typing import Any, Iterable


class SyncProtocolError(ValueError):
    """Raised when an event violates the sync protocol."""


def initialize_sync_schema(connection: sqlite3.Connection) -> None:
    """Create sync tables, useful for isolated tests and controlled bootstrap."""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS sync_outbox (
            event_id TEXT PRIMARY KEY,
            device_id TEXT NOT NULL,
            entity_type TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            operation TEXT NOT NULL CHECK (operation IN ('upsert', 'delete')),
            payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            delivered_at TEXT,
            attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
            last_error TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_sync_outbox_pending
            ON sync_outbox(device_id, delivered_at, created_at);
        CREATE TABLE IF NOT EXISTS sync_inbox (
            event_id TEXT PRIMARY KEY,
            device_id TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            received_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            result_json TEXT NOT NULL DEFAULT '{}'
        );
        CREATE TABLE IF NOT EXISTS sync_checkpoints (
            device_id TEXT PRIMARY KEY,
            last_server_cursor TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )


def enqueue_event(
    connection: sqlite3.Connection,
    *,
    event_id: str,
    device_id: str,
    entity_type: str,
    entity_id: str,
    operation: str,
    payload: dict[str, Any],
) -> bool:
    """Persist an outgoing event once. Returns False for an identical retry."""
    values = (event_id, device_id, entity_type, entity_id, operation)
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise SyncProtocolError("Los identificadores y el tipo de operación son obligatorios.")
    if operation not in {"upsert", "delete"}:
        raise SyncProtocolError("La operación debe ser 'upsert' o 'delete'.")
    if not isinstance(payload, dict):
        raise SyncProtocolError("El contenido del evento debe ser un objeto JSON.")

    payload_json = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    existing = connection.execute(
        "SELECT device_id, entity_type, entity_id, operation, payload_json "
        "FROM sync_outbox WHERE event_id = ?",
        (event_id,),
    ).fetchone()
    expected = (device_id, entity_type, entity_id, operation, payload_json)
    if existing is not None:
        if tuple(existing) != expected:
            raise SyncProtocolError("El event_id ya existe con contenido diferente.")
        return False

    connection.execute(
        """
        INSERT INTO sync_outbox
            (event_id, device_id, entity_type, entity_id, operation, payload_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (event_id, device_id, entity_type, entity_id, operation, payload_json),
    )
    return True


def pending_events(
    connection: sqlite3.Connection, *, device_id: str, limit: int = 100
) -> list[dict[str, Any]]:
    if not device_id.strip():
        raise SyncProtocolError("El dispositivo es obligatorio.")
    if not 1 <= limit <= 500:
        raise SyncProtocolError("El límite debe estar entre 1 y 500.")
    rows = connection.execute(
        """
        SELECT event_id, device_id, entity_type, entity_id, operation,
               payload_json, created_at, attempts
        FROM sync_outbox
        WHERE device_id = ? AND delivered_at IS NULL
        ORDER BY created_at, event_id
        LIMIT ?
        """,
        (device_id, limit),
    ).fetchall()
    return [
        {
            "event_id": row[0],
            "device_id": row[1],
            "entity_type": row[2],
            "entity_id": row[3],
            "operation": row[4],
            "payload": json.loads(row[5]),
            "created_at": row[6],
            "attempts": row[7],
        }
        for row in rows
    ]


def acknowledge_event(
    connection: sqlite3.Connection, *, event_id: str, device_id: str
) -> bool:
    """Mark one device-owned event delivered; returns False if already acked."""
    cursor = connection.execute(
        """
        UPDATE sync_outbox
        SET delivered_at = COALESCE(delivered_at, CURRENT_TIMESTAMP),
            last_error = NULL
        WHERE event_id = ? AND device_id = ? AND delivered_at IS NULL
        """,
        (event_id, device_id),
    )
    return cursor.rowcount == 1


def record_inbox_event(
    connection: sqlite3.Connection,
    *,
    event_id: str,
    device_id: str,
    payload: dict[str, Any],
    result: dict[str, Any] | None = None,
) -> bool:
    """Record a successfully processed event idempotently.

    Returns False when an identical event was already processed. Reusing an
    event_id with a different payload or device is a protocol error.
    """
    if not event_id.strip() or not device_id.strip():
        raise SyncProtocolError("event_id y device_id son obligatorios.")
    if not isinstance(payload, dict):
        raise SyncProtocolError("El contenido del evento debe ser un objeto JSON.")
    payload_json = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    digest = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
    existing = connection.execute(
        "SELECT device_id, payload_hash FROM sync_inbox WHERE event_id = ?",
        (event_id,),
    ).fetchone()
    if existing is not None:
        if existing[0] != device_id or existing[1] != digest:
            raise SyncProtocolError("El event_id ya fue recibido con origen o contenido diferente.")
        return False

    connection.execute(
        """
        INSERT INTO sync_inbox (event_id, device_id, payload_hash, result_json)
        VALUES (?, ?, ?, ?)
        """,
        (
            event_id,
            device_id,
            digest,
            json.dumps(result or {}, ensure_ascii=False, sort_keys=True),
        ),
    )
    return True


def update_checkpoint(
    connection: sqlite3.Connection, *, device_id: str, cursor: str
) -> None:
    if not device_id.strip():
        raise SyncProtocolError("El dispositivo es obligatorio.")
    connection.execute(
        """
        INSERT INTO sync_checkpoints (device_id, last_server_cursor, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(device_id) DO UPDATE SET
            last_server_cursor = excluded.last_server_cursor,
            updated_at = CURRENT_TIMESTAMP
        """,
        (device_id, cursor),
    )


def get_checkpoint(connection: sqlite3.Connection, *, device_id: str) -> str:
    row = connection.execute(
        "SELECT last_server_cursor FROM sync_checkpoints WHERE device_id = ?",
        (device_id,),
    ).fetchone()
    return row[0] if row else ""
