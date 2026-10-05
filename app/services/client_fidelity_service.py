from dataclasses import dataclass

from app.database.database import get_connection


@dataclass
class PromotionApplicationHistory:
    id: int
    promotion_id: int
    client_id: int
    financial_operation_id: int
    promotion_name: str
    benefit_type: str
    benefit_value: float
    discount_amount: float
    applied_at: str


def get_client_promotion_history(
    client_id: int,
    *,
    limit: int = 20,
) -> list[PromotionApplicationHistory]:
    """Devuelve el historial inmutable de beneficios aplicados a un cliente."""
    if client_id is None:
        return []

    limit = max(1, min(int(limit), 100))

    connection = get_connection()
    try:
        rows = connection.execute(
            """
            SELECT
                id,
                promotion_id,
                client_id,
                financial_operation_id,
                promotion_name,
                benefit_type,
                benefit_value,
                discount_amount,
                applied_at
            FROM promotion_applications
            WHERE client_id = ?
            ORDER BY applied_at DESC, id DESC
            LIMIT ?
            """,
            (int(client_id), limit),
        ).fetchall()

        return [
            PromotionApplicationHistory(
                id=row[0],
                promotion_id=row[1],
                client_id=row[2],
                financial_operation_id=row[3],
                promotion_name=row[4],
                benefit_type=row[5],
                benefit_value=float(row[6] or 0),
                discount_amount=float(row[7] or 0),
                applied_at=row[8],
            )
            for row in rows
        ]
    finally:
        connection.close()


def record_fidelity_application(
    client_id: int,
    financial_operation_id: int,
    benefit_type: str,
    benefit_value: float,
    discount_amount: float,
    *,
    connection=None,
):
    """Guarda el uso de un beneficio de Fidelidad para respetar su límite."""
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        connection.execute(
            """
            INSERT INTO fidelity_applications (
                client_id, financial_operation_id,
                benefit_type, benefit_value, discount_amount
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                int(client_id),
                int(financial_operation_id),
                benefit_type,
                round(float(benefit_value or 0), 2),
                round(float(discount_amount or 0), 2),
            ),
        )
        if owns:
            connection.commit()
    finally:
        if owns:
            connection.close()


def get_fidelity_use_count(client_id: int, *, connection=None) -> int:
    if client_id is None:
        return 0
    owns = connection is None
    if owns:
        connection = get_connection()
    try:
        row = connection.execute(
            "SELECT COUNT(*) FROM fidelity_applications WHERE client_id = ?",
            (int(client_id),),
        ).fetchone()
        return int(row[0] or 0)
    finally:
        if owns:
            connection.close()
