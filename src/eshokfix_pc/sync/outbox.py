from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from eshokfix_pc.storage.database import Database


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Outbox:
    """Persists local mutations for safe, retryable synchronization."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def enqueue(self, entity: str, entity_id: str, operation: str, payload: dict[str, Any]) -> str:
        if not entity.strip() or not entity_id.strip():
            raise ValueError("entity and entity_id are required")
        if operation not in {"CREATE", "UPDATE", "DELETE", "EVENT"}:
            raise ValueError("unsupported sync operation")
        event_id = str(uuid.uuid4())
        serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        with self.database.connect() as db:
            db.execute(
                "INSERT INTO sync_outbox(event_id, entity, entity_id, operation, payload, created_at) "
                "VALUES(?, ?, ?, ?, ?, ?)",
                (event_id, entity, entity_id, operation, serialized, utc_now()),
            )
        return event_id

    def pending(self, limit: int = 100) -> list[dict[str, Any]]:
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        with self.database.connect() as db:
            rows = db.execute(
                "SELECT event_id, entity, entity_id, operation, payload, created_at, attempts "
                "FROM sync_outbox WHERE sync_state='PENDING' ORDER BY created_at, event_id LIMIT ?",
                (limit,),
            ).fetchall()
        return [{**dict(row), "payload": json.loads(row["payload"])} for row in rows]

    def mark_synced(self, event_ids: list[str]) -> None:
        if not event_ids:
            return
        with self.database.connect() as db:
            db.executemany(
                "UPDATE sync_outbox SET sync_state='SYNCED', last_error=NULL WHERE event_id=?",
                [(event_id,) for event_id in event_ids],
            )

    def mark_failed(self, event_ids: list[str], reason: str) -> None:
        safe_reason = reason[:500]
        with self.database.connect() as db:
            db.executemany(
                "UPDATE sync_outbox SET attempts=attempts+1, last_error=? WHERE event_id=?",
                [(safe_reason, event_id) for event_id in event_ids],
            )
