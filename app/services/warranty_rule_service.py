import re

from app.database.database import get_connection
from app.models.warranty_rule import WarrantyRule
from app.services.repair_type_service import resolve_repair_warranty


def _normalize_text(value: str | None) -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"\s+", " ", value)
    return value


def _normalize_terms(value: str | None) -> list[str]:
    terms = []
    for term in (value or "").split(","):
        normalized = _normalize_text(term)
        if normalized and normalized not in terms:
            terms.append(normalized)
    return terms


def _row_to_rule(row) -> WarrantyRule:
    return WarrantyRule(
        id=row[0],
        code=row[1] or "",
        name=row[2] or "",
        match_terms=row[3] or "",
        warranty_days=int(row[4] or 0),
        applies_warranty=bool(row[5]),
        active=bool(row[6]),
        priority=int(row[7] or 100),
        notes=row[8] or "",
        created_at=row[9] or "",
        updated_at=row[10] or "",
    )


def _validate_rule(rule: WarrantyRule) -> None:
    rule.code = (rule.code or "").strip().upper()
    rule.name = (rule.name or "").strip()
    rule.match_terms = ",".join(_normalize_terms(rule.match_terms))
    rule.notes = (rule.notes or "").strip()
    rule.warranty_days = int(rule.warranty_days)
    rule.priority = int(rule.priority)

    if not rule.code:
        raise ValueError("El código de la regla es obligatorio.")

    if not rule.name:
        raise ValueError("El nombre de la regla es obligatorio.")

    if rule.warranty_days < 0:
        raise ValueError("La duración de garantía no puede ser negativa.")

    if rule.priority < 0:
        raise ValueError("La prioridad no puede ser negativa.")


def get_warranty_rules(
    active_only: bool = False,
    connection=None,
) -> list[WarrantyRule]:
    owns_connection = connection is None

    if owns_connection:
        connection = get_connection()

    try:
        query = """
            SELECT
                id,
                code,
                name,
                match_terms,
                warranty_days,
                applies_warranty,
                active,
                priority,
                notes,
                created_at,
                updated_at
            FROM warranty_rules
        """

        if active_only:
            query += " WHERE active = 1"

        query += " ORDER BY priority ASC, id ASC"

        rows = connection.execute(query).fetchall()
        return [_row_to_rule(row) for row in rows]

    finally:
        if owns_connection:
            connection.close()


def get_warranty_rule(rule_id: int, connection=None) -> WarrantyRule | None:
    owns_connection = connection is None

    if owns_connection:
        connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                id,
                code,
                name,
                match_terms,
                warranty_days,
                applies_warranty,
                active,
                priority,
                notes,
                created_at,
                updated_at
            FROM warranty_rules
            WHERE id = ?
            """,
            (rule_id,),
        ).fetchone()

        return _row_to_rule(row) if row else None

    finally:
        if owns_connection:
            connection.close()


def save_warranty_rule(
    rule: WarrantyRule,
    connection=None,
) -> WarrantyRule:
    _validate_rule(rule)

    owns_connection = connection is None

    if owns_connection:
        connection = get_connection()

    try:
        now = __import__("datetime").datetime.now().isoformat(timespec="seconds")

        if rule.id is None:
            cursor = connection.execute(
                """
                INSERT INTO warranty_rules (
                    code,
                    name,
                    match_terms,
                    warranty_days,
                    applies_warranty,
                    active,
                    priority,
                    notes,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rule.code,
                    rule.name,
                    rule.match_terms,
                    rule.warranty_days,
                    1 if rule.applies_warranty else 0,
                    1 if rule.active else 0,
                    rule.priority,
                    rule.notes,
                    now,
                ),
            )
            rule.id = cursor.lastrowid
        else:
            connection.execute(
                """
                UPDATE warranty_rules
                SET
                    code = ?,
                    name = ?,
                    match_terms = ?,
                    warranty_days = ?,
                    applies_warranty = ?,
                    active = ?,
                    priority = ?,
                    notes = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    rule.code,
                    rule.name,
                    rule.match_terms,
                    rule.warranty_days,
                    1 if rule.applies_warranty else 0,
                    1 if rule.active else 0,
                    rule.priority,
                    rule.notes,
                    now,
                    rule.id,
                ),
            )

        if owns_connection:
            connection.commit()

        saved = get_warranty_rule(rule.id, connection)

        if saved is None:
            raise RuntimeError("La regla de garantía no pudo recuperarse.")

        return saved

    except Exception:
        if owns_connection:
            connection.rollback()
        raise

    finally:
        if owns_connection:
            connection.close()


def delete_warranty_rule(rule_id: int, connection=None) -> None:
    owns_connection = connection is None

    if owns_connection:
        connection = get_connection()

    try:
        connection.execute(
            "DELETE FROM warranty_rules WHERE id = ?",
            (rule_id,),
        )

        if owns_connection:
            connection.commit()

    except Exception:
        if owns_connection:
            connection.rollback()
        raise

    finally:
        if owns_connection:
            connection.close()


def resolve_warranty_rule(
    repair_description: str,
    connection=None,
) -> WarrantyRule | None:
    """Selecciona la regla activa de mayor prioridad que coincida con el servicio.

    El texto evaluado es la descripción de la reparación/servicio. Esto permite
    que la lógica funcione desde el expediente actual sin exigir todavía un
    campo adicional de tipo de reparación en la UI.
    """

    text = _normalize_text(repair_description)

    if not text:
        return None

    rules = get_warranty_rules(active_only=True, connection=connection)

    for rule in rules:
        terms = _normalize_terms(rule.match_terms)

        for term in terms:
            if term in text:
                return rule

    return None


def resolve_warranty_for_service(
    repair_description: str = "",
    fallback_days: int = 0,
    connection=None,
    repair_type_id: int | None = None,
    repair_variant_id: int | None = None,
) -> tuple[WarrantyRule | None, int, bool]:
    """Resuelve garantía desde el catálogo explícito y conserva compatibilidad legacy.

    La ruta definitiva usa repair_type_id/repair_variant_id. Si un expediente
    antiguo todavía no tiene esos IDs, se conserva temporalmente la resolución
    anterior por texto y, finalmente, warranty_days como último fallback.
    """
    fallback_days = max(int(fallback_days or 0), 0)

    if repair_type_id is not None:
        repair, days, applies = resolve_repair_warranty(
            repair_type_id,
            variant_id=repair_variant_id,
            connection=connection,
        )
        return None, days, applies

    rule = resolve_warranty_rule(
        repair_description,
        connection=connection,
    )

    if rule is None:
        return None, fallback_days, fallback_days > 0

    return rule, rule.warranty_days, rule.applies_warranty
