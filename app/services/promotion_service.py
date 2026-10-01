from dataclasses import dataclass
from datetime import datetime

from app.database.database import get_connection
from app.models.promotion import Promotion


BENEFIT_PERCENTAGE = "PERCENTAGE"
BENEFIT_FIXED = "FIXED"
OPERATION_CLOSED = "CLOSED"


@dataclass
class ClientBehavior:
    client_id: int
    completed_operations: int
    total_spend: float
    repair_operations: int
    normal_sales: int
    last_operation_at: str | None


def _money(value):
    return round(float(value or 0), 2)


def _promotion_from_row(row):
    return Promotion(
        id=row[0],
        name=row[1],
        description=row[2] or "",
        active=bool(row[3]),
        valid_from=row[4],
        valid_until=row[5],
        benefit_type=row[6],
        benefit_value=float(row[7] or 0),
        min_purchase_amount=float(row[8] or 0),
        min_completed_operations=int(row[9] or 0),
        min_total_spend=float(row[10] or 0),
        max_uses_per_client=(
            int(row[11]) if row[11] is not None else None
        ),
        created_by=row[12],
    )


def create_promotion(promotion: Promotion) -> int:
    if not promotion.name.strip():
        raise ValueError("El nombre de la promoción es obligatorio.")
    if promotion.benefit_type not in {BENEFIT_PERCENTAGE, BENEFIT_FIXED}:
        raise ValueError("El tipo de beneficio no es válido.")
    if promotion.benefit_value < 0:
        raise ValueError("El beneficio no puede ser negativo.")
    if promotion.benefit_type == BENEFIT_PERCENTAGE and promotion.benefit_value > 100:
        raise ValueError("El porcentaje no puede superar 100.")
    if promotion.max_uses_per_client is not None and promotion.max_uses_per_client <= 0:
        raise ValueError("El límite de usos debe ser mayor que cero.")

    connection = get_connection()
    try:
        cursor = connection.execute(
            """
            INSERT INTO promotions (
                name, description, active, valid_from, valid_until,
                benefit_type, benefit_value, min_purchase_amount,
                min_completed_operations, min_total_spend,
                max_uses_per_client, created_by
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                promotion.name.strip(),
                promotion.description.strip(),
                int(bool(promotion.active)),
                promotion.valid_from,
                promotion.valid_until,
                promotion.benefit_type,
                _money(promotion.benefit_value),
                _money(promotion.min_purchase_amount),
                int(promotion.min_completed_operations),
                _money(promotion.min_total_spend),
                promotion.max_uses_per_client,
                promotion.created_by,
            ),
        )
        connection.commit()
        return cursor.lastrowid
    finally:
        connection.close()


def get_promotion(promotion_id: int) -> Promotion | None:
    connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT id, name, description, active, valid_from, valid_until,
                   benefit_type, benefit_value, min_purchase_amount,
                   min_completed_operations, min_total_spend,
                   max_uses_per_client, created_by
            FROM promotions
            WHERE id = ?
            """,
            (promotion_id,),
        ).fetchone()
        return _promotion_from_row(row) if row else None
    finally:
        connection.close()


def list_promotions(*, active_only=False) -> list[Promotion]:
    connection = get_connection()
    try:
        where = "WHERE active = 1" if active_only else ""
        rows = connection.execute(
            f"""
            SELECT id, name, description, active, valid_from, valid_until,
                   benefit_type, benefit_value, min_purchase_amount,
                   min_completed_operations, min_total_spend,
                   max_uses_per_client, created_by
            FROM promotions
            {where}
            ORDER BY name COLLATE NOCASE
            """
        ).fetchall()
        return [_promotion_from_row(row) for row in rows]
    finally:
        connection.close()


def update_promotion(promotion: Promotion, *, connection=None) -> bool:
    if promotion.id is None:
        raise ValueError("La promoción requiere ID.")
    if not promotion.name.strip():
        raise ValueError("El nombre de la promoción es obligatorio.")
    if promotion.benefit_type not in {BENEFIT_PERCENTAGE, BENEFIT_FIXED}:
        raise ValueError("El tipo de beneficio no es válido.")
    if promotion.benefit_value < 0:
        raise ValueError("El beneficio no puede ser negativo.")
    if promotion.benefit_type == BENEFIT_PERCENTAGE and promotion.benefit_value > 100:
        raise ValueError("El porcentaje no puede superar 100.")
    if promotion.min_purchase_amount < 0:
        raise ValueError("El mínimo de compra no puede ser negativo.")
    if promotion.min_completed_operations < 0:
        raise ValueError("El mínimo de operaciones no puede ser negativo.")
    if promotion.min_total_spend < 0:
        raise ValueError("El gasto mínimo no puede ser negativo.")
    if promotion.max_uses_per_client is not None and promotion.max_uses_per_client <= 0:
        raise ValueError("El límite de usos debe ser mayor que cero.")

    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        cursor = connection.execute(
            """
            UPDATE promotions
            SET name = ?, description = ?, active = ?,
                valid_from = ?, valid_until = ?,
                benefit_type = ?, benefit_value = ?,
                min_purchase_amount = ?,
                min_completed_operations = ?,
                min_total_spend = ?,
                max_uses_per_client = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                promotion.name.strip(),
                promotion.description.strip(),
                int(bool(promotion.active)),
                promotion.valid_from,
                promotion.valid_until,
                promotion.benefit_type,
                _money(promotion.benefit_value),
                _money(promotion.min_purchase_amount),
                int(promotion.min_completed_operations),
                _money(promotion.min_total_spend),
                promotion.max_uses_per_client,
                promotion.id,
            ),
        )
        if owns:
            connection.commit()
        return cursor.rowcount > 0
    finally:
        if owns:
            connection.close()


def get_client_behavior(client_id: int, *, connection=None) -> ClientBehavior:
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT
                COUNT(*) AS completed_operations,
                COALESCE(SUM(total), 0) AS total_spend,
                COALESCE(SUM(
                    CASE WHEN service_order_id IS NOT NULL THEN 1 ELSE 0 END
                ), 0) AS repair_operations,
                COALESCE(SUM(
                    CASE WHEN operation_type = 'VENTA' THEN 1 ELSE 0 END
                ), 0) AS normal_sales,
                MAX(closed_at) AS last_operation_at
            FROM financial_operations
            WHERE client_id = ?
              AND status = ?
            """,
            (client_id, OPERATION_CLOSED),
        ).fetchone()

        return ClientBehavior(
            client_id=client_id,
            completed_operations=int(row[0] or 0),
            total_spend=_money(row[1]),
            repair_operations=int(row[2] or 0),
            normal_sales=int(row[3] or 0),
            last_operation_at=row[4],
        )
    finally:
        if owns:
            connection.close()


def _date_in_range(value, start, end):
    if not value:
        return True
    try:
        current = datetime.fromisoformat(value)
    except ValueError:
        current = datetime.fromisoformat(value.replace("Z", "+00:00"))

    if start:
        try:
            if current.date() < datetime.fromisoformat(start).date():
                return False
        except ValueError:
            pass

    if end:
        try:
            if current.date() > datetime.fromisoformat(end).date():
                return False
        except ValueError:
            pass

    return True


def _is_eligible(promotion, behavior, purchase_amount, uses):
    if not promotion.active:
        return False
    if promotion.min_purchase_amount > purchase_amount + 0.005:
        return False
    if behavior.completed_operations < promotion.min_completed_operations:
        return False
    if behavior.total_spend + 0.005 < promotion.min_total_spend:
        return False
    if (
        promotion.max_uses_per_client is not None
        and uses >= promotion.max_uses_per_client
    ):
        return False
    return True


def get_eligible_promotions(
    client_id: int,
    *,
    purchase_amount: float = 0,
    at=None,
    connection=None,
) -> list[Promotion]:
    if client_id is None:
        return []

    owns = connection is None
    if owns:
        connection = get_connection()

    try:
        client = connection.execute(
            "SELECT id, is_active FROM clients WHERE id = ?",
            (client_id,),
        ).fetchone()
        if client is None or not client[1]:
            return []

        behavior = get_client_behavior(client_id, connection=connection)
        when = at or datetime.now()

        rows = connection.execute(
            """
            SELECT id, name, description, active, valid_from, valid_until,
                   benefit_type, benefit_value, min_purchase_amount,
                   min_completed_operations, min_total_spend,
                   max_uses_per_client, created_by
            FROM promotions
            WHERE active = 1
            ORDER BY name COLLATE NOCASE
            """
        ).fetchall()

        eligible = []
        for row in rows:
            promotion = _promotion_from_row(row)
            when_text = when.isoformat(timespec="seconds")
            if not _date_in_range(
                when_text,
                promotion.valid_from,
                promotion.valid_until,
            ):
                continue

            uses = connection.execute(
                """
                SELECT COUNT(*)
                FROM promotion_applications
                WHERE promotion_id = ?
                  AND client_id = ?
                """,
                (promotion.id, client_id),
            ).fetchone()[0]

            if _is_eligible(
                promotion,
                behavior,
                _money(purchase_amount),
                int(uses),
            ):
                eligible.append(promotion)

        return eligible
    finally:
        if owns:
            connection.close()


def calculate_discount(promotion: Promotion, subtotal: float) -> float:
    subtotal = _money(subtotal)
    if subtotal <= 0:
        return 0.0

    if promotion.benefit_type == BENEFIT_PERCENTAGE:
        discount = subtotal * promotion.benefit_value / 100
    else:
        discount = promotion.benefit_value

    return min(_money(discount), subtotal)


def record_promotion_application(
    promotion_id: int,
    client_id: int,
    financial_operation_id: int,
    discount_amount: float,
    *,
    connection=None,
):
    owns = connection is None
    if owns:
        connection = get_connection()

    try:
        promotion = get_promotion(promotion_id) if owns else None
        if promotion is None:
            row = connection.execute(
                """
                SELECT id, name, description, active, valid_from, valid_until,
                       benefit_type, benefit_value, min_purchase_amount,
                       min_completed_operations, min_total_spend,
                       max_uses_per_client, created_by
                FROM promotions
                WHERE id = ?
                """,
                (promotion_id,),
            ).fetchone()
            promotion = _promotion_from_row(row) if row else None

        if promotion is None:
            raise ValueError("La promoción no existe.")

        client = connection.execute(
            "SELECT id, is_active FROM clients WHERE id = ?",
            (client_id,),
        ).fetchone()
        if client is None or not client[1]:
            raise ValueError("Solo clientes registrados pueden usar promociones.")

        if financial_operation_id is None:
            raise ValueError("La aplicación requiere una operación financiera.")

        connection.execute(
            """
            INSERT INTO promotion_applications (
                promotion_id, client_id, financial_operation_id,
                promotion_name, benefit_type, benefit_value, discount_amount
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                promotion.id,
                client_id,
                financial_operation_id,
                promotion.name,
                promotion.benefit_type,
                _money(promotion.benefit_value),
                _money(discount_amount),
            ),
        )

        if owns:
            connection.commit()
    finally:
        if owns:
            connection.close()
