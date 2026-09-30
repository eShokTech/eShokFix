from datetime import datetime

from app.database.database import get_connection
from app.models.repair_type import RepairType, RepairTypeVariant


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _row_variant(row):
    return RepairTypeVariant(
        id=row[0], repair_type_id=row[1], code=row[2] or "", name=row[3] or "",
        warranty_days=int(row[4] or 0), applies_warranty=bool(row[5]), active=bool(row[6]),
        warranty_conditions=row[7] or "", notes=row[8] or "", created_at=row[9] or "", updated_at=row[10] or "",
    )


def _row_type(row, variants=None):
    return RepairType(
        id=row[0], code=row[1] or "", name=row[2] or "", has_variants=bool(row[3]),
        warranty_days=int(row[4] or 0), applies_warranty=bool(row[5]), active=bool(row[6]),
        warranty_conditions=row[7] or "", notes=row[8] or "", created_at=row[9] or "", updated_at=row[10] or "",
        variants=variants or [],
    )


def _validate_type(repair_type):
    repair_type.code = (repair_type.code or "").strip().upper()
    repair_type.name = (repair_type.name or "").strip()
    repair_type.warranty_days = max(int(repair_type.warranty_days or 0), 0)
    repair_type.warranty_conditions = (repair_type.warranty_conditions or "").strip()
    repair_type.warranty_conditions = (repair_type.warranty_conditions or "").strip()
    repair_type.notes = (repair_type.notes or "").strip()
    if not repair_type.code:
        raise ValueError("El código de la reparación es obligatorio.")
    if not repair_type.name:
        raise ValueError("El nombre de la reparación es obligatorio.")


def get_repair_types(active_only=False, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        query = "SELECT id, code, name, has_variants, warranty_days, applies_warranty, active, warranty_conditions, notes, created_at, updated_at FROM repair_types"
        if active_only:
            query += " WHERE active = 1"
        query += " ORDER BY active DESC, name COLLATE NOCASE ASC, id ASC"
        repairs = []
        for row in connection.execute(query).fetchall():
            variants = [
                _row_variant(item)
                for item in connection.execute(
                    """
                    SELECT
                        id,
                        repair_type_id,
                        code,
                        name,
                        warranty_days,
                        applies_warranty,
                        active,
                        warranty_conditions,
                        notes,
                        created_at,
                        updated_at
                    FROM repair_type_variants
                    WHERE repair_type_id = ?
                    ORDER BY active DESC, name COLLATE NOCASE ASC, id ASC
                    """,
                    (row[0],),
                ).fetchall()
            ]
            repairs.append(_row_type(row, variants))
        return repairs
    finally:
        if owns:
            connection.close()


def get_repair_type(repair_type_id, include_variants=True, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            "SELECT id, code, name, has_variants, warranty_days, applies_warranty, active, warranty_conditions, notes, created_at, updated_at FROM repair_types WHERE id = ?",
            (repair_type_id,),
        ).fetchone()
        if not row:
            return None
        variants = []
        if include_variants:
            variants = [_row_variant(v) for v in connection.execute(
                "SELECT id, repair_type_id, code, name, warranty_days, applies_warranty, active, warranty_conditions, notes, created_at, updated_at FROM repair_type_variants WHERE repair_type_id = ? ORDER BY active DESC, name COLLATE NOCASE ASC, id ASC",
                (repair_type_id,),
            ).fetchall()]
        return _row_type(row, variants)
    finally:
        if owns:
            connection.close()


def save_repair_type(repair_type, connection=None):
    _validate_type(repair_type)
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        now = _now()
        if repair_type.id is None:
            cur = connection.execute(
                "INSERT INTO repair_types (code, name, has_variants, warranty_days, applies_warranty, active, warranty_conditions, notes, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (repair_type.code, repair_type.name, int(repair_type.has_variants), repair_type.warranty_days, int(bool(repair_type.applies_warranty)), int(bool(repair_type.active)), repair_type.warranty_conditions, repair_type.notes, now),
            )
            repair_type.id = cur.lastrowid
        else:
            connection.execute(
                "UPDATE repair_types SET code=?, name=?, has_variants=?, warranty_days=?, applies_warranty=?, active=?, warranty_conditions=?, notes=?, updated_at=? WHERE id=?",
                (repair_type.code, repair_type.name, int(repair_type.has_variants), repair_type.warranty_days, int(bool(repair_type.applies_warranty)), int(bool(repair_type.active)), repair_type.warranty_conditions, repair_type.notes, now, repair_type.id),
            )
        if owns:
            connection.commit()
        return get_repair_type(repair_type.id, connection=connection)
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def save_repair_variant(variant, connection=None):
    variant.code = (variant.code or "").strip().upper()
    variant.name = (variant.name or "").strip()
    variant.warranty_days = max(int(variant.warranty_days or 0), 0)
    variant.notes = (variant.notes or "").strip()
    if not variant.repair_type_id:
        raise ValueError("La variante necesita una reparación padre.")
    if not variant.code or not variant.name:
        raise ValueError("La variante necesita código y nombre.")
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        now = _now()
        if variant.id is None:
            cur = connection.execute(
                "INSERT INTO repair_type_variants (repair_type_id, code, name, warranty_days, applies_warranty, active, warranty_conditions, notes, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (variant.repair_type_id, variant.code, variant.name, variant.warranty_days, int(bool(variant.applies_warranty)), int(bool(variant.active)), variant.warranty_conditions, variant.notes, now),
            )
            variant.id = cur.lastrowid
        else:
            connection.execute(
                "UPDATE repair_type_variants SET code=?, name=?, warranty_days=?, applies_warranty=?, active=?, warranty_conditions=?, notes=?, updated_at=? WHERE id=?",
                (variant.code, variant.name, variant.warranty_days, int(bool(variant.applies_warranty)), int(bool(variant.active)), variant.warranty_conditions, variant.notes, now, variant.id),
            )
        if owns:
            connection.commit()
        return _row_variant(connection.execute("SELECT id, repair_type_id, code, name, warranty_days, applies_warranty, active, warranty_conditions, notes, created_at, updated_at FROM repair_type_variants WHERE id=?", (variant.id,)).fetchone())
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def activate_repair_type(repair_type_id, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        now = _now()
        connection.execute("UPDATE repair_types SET active=1, updated_at=? WHERE id=?", (now, repair_type_id))
        connection.execute("UPDATE repair_type_variants SET active=1, updated_at=? WHERE repair_type_id=?", (now, repair_type_id))
        if owns:
            connection.commit()
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def deactivate_repair_type(repair_type_id, connection=None):
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        connection.execute("UPDATE repair_types SET active=0, updated_at=? WHERE id=?", (_now(), repair_type_id))
        connection.execute("UPDATE repair_type_variants SET active=0, updated_at=? WHERE repair_type_id=?", (_now(), repair_type_id))
        if owns:
            connection.commit()
    except Exception:
        if owns:
            connection.rollback()
        raise
    finally:
        if owns:
            connection.close()


def resolve_repair_warranty(repair_type_id, variant_id=None, connection=None):
    repair = get_repair_type(repair_type_id, connection=connection)
    if repair is None or not repair.active:
        return None, 0, False
    if variant_id is not None:
        variant = next((v for v in repair.variants if v.id == variant_id and v.active), None)
        if variant is None:
            return repair, 0, False
        return repair, variant.warranty_days, bool(variant.applies_warranty)
    return repair, repair.warranty_days, bool(repair.applies_warranty)


def get_repair_warranty_conditions(repair_type_id, variant_id=None, connection=None):
    repair = get_repair_type(repair_type_id, connection=connection)
    if repair is None or not repair.active:
        return ""
    if variant_id is not None:
        variant = next((v for v in repair.variants if v.id == variant_id and v.active), None)
        if variant is not None and variant.warranty_conditions.strip():
            return variant.warranty_conditions.strip()
    return repair.warranty_conditions.strip()


def get_repair_warranty_conditions(repair_type_id, variant_id=None, connection=None):
    repair = get_repair_type(repair_type_id, connection=connection)
    if repair is None or not repair.active:
        return ""
    if variant_id is not None:
        variant = next((v for v in repair.variants if v.id == variant_id and v.active), None)
        if variant is not None and variant.warranty_conditions.strip():
            return variant.warranty_conditions.strip()
    return repair.warranty_conditions.strip()
