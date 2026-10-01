import json
from datetime import datetime

from app.database.database import get_connection


DELICATE_ACTIONS = {
    "WARRANTY_OVERRIDE",
    "REVERSAL",
    "REFUND",
    "TECHNICAL_CORRECTION",
    "INVENTORY_ADJUSTMENT",
    "SENSITIVE_CONFIG_CHANGE",
    "USER_PERMISSION_CHANGE",
    "ADMIN_CANCELLATION",
}


def _serialize(value):
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def is_delicate_action(action):
    return (action or "").strip().upper() in DELICATE_ACTIONS


def require_reason(action, reason):
    if is_delicate_action(action) and not (reason or "").strip():
        raise ValueError("Esta acción administrativa requiere un motivo.")


def log_event(
    *,
    user_id=None,
    module,
    entity_type,
    entity_id=None,
    action,
    old_value=None,
    new_value=None,
    reference=None,
    reason=None,
    connection=None,
):
    module = (module or "").strip()
    entity_type = (entity_type or "").strip()
    action = (action or "").strip().upper()

    if not module or not entity_type or not action:
        raise ValueError("Módulo, entidad y acción son obligatorios.")

    require_reason(action, reason)

    owns = connection is None
    if owns:
        connection = get_connection()

    try:
        now = datetime.now().isoformat(timespec="seconds")
        cursor = connection.execute(
            """
            INSERT INTO audit_log
                (user_id, module, entity_type, entity_id, action,
                 old_value, new_value, reference, reason, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                module,
                entity_type,
                None if entity_id is None else str(entity_id),
                action,
                _serialize(old_value),
                _serialize(new_value),
                reference,
                (reason or "").strip() or None,
                now,
            ),
        )
        if owns:
            connection.commit()
        return cursor.lastrowid
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def get_events(*, module=None, user_id=None, action=None, entity_type=None,
               entity_id=None, reference=None, date_from=None, date_to=None,
               connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        clauses = []
        params = []

        for column, value in (
            ("module", module),
            ("user_id", user_id),
            ("action", action.upper() if isinstance(action, str) else action),
            ("entity_type", entity_type),
            ("entity_id", None if entity_id is None else str(entity_id)),
            ("reference", reference),
        ):
            if value is not None and value != "":
                clauses.append(f"{column} = ?")
                params.append(value)

        if date_from:
            clauses.append("created_at >= ?")
            params.append(str(date_from)[:10] + "T00:00:00")
        if date_to:
            clauses.append("created_at <= ?")
            params.append(str(date_to)[:10] + "T23:59:59")

        where = " WHERE " + " AND ".join(clauses) if clauses else ""
        rows = connection.execute(
            f"""
            SELECT id, user_id, module, entity_type, entity_id, action,
                   old_value, new_value, reference, reason, created_at
            FROM audit_log
            {where}
            ORDER BY id DESC
            """,
            params,
        ).fetchall()

        return [
            {
                "id": row[0],
                "user_id": row[1],
                "module": row[2],
                "entity_type": row[3],
                "entity_id": row[4],
                "action": row[5],
                "old_value": row[6],
                "new_value": row[7],
                "reference": row[8] or "",
                "reason": row[9] or "",
                "created_at": row[10] or "",
            }
            for row in rows
        ]
    finally:
        if owns:
            connection.close()
