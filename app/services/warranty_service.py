from datetime import datetime, timedelta

from app.database.database import get_connection
from app.models.warranty import Warranty
from app.services.config_service import get_setting, set_setting
from app.services.service_order_service import STATUS_ENTREGADO


DEFAULT_WARRANTY_DAYS_SETTING = "warranty_default_days"
EXTERNAL_PIECE_WARRANTY_DAYS_SETTING = "warranty_external_piece_days"
WARRANTY_SOURCE_DEFAULT = "DEFAULT"
WARRANTY_SOURCE_CUSTOM = "CUSTOM"


def get_default_warranty_days() -> int:
    """Obtiene la duración predeterminada configurada por el negocio."""

    value = get_setting(DEFAULT_WARRANTY_DAYS_SETTING, "0")

    try:
        days = int(value or 0)
    except (TypeError, ValueError):
        return 0

    return max(days, 0)


def get_external_piece_warranty_days() -> int:
    value = get_setting(EXTERNAL_PIECE_WARRANTY_DAYS_SETTING, "0")
    try:
        return max(int(value or 0), 0)
    except (TypeError, ValueError):
        return 0


def set_external_piece_warranty_days(days: int) -> None:
    days = int(days)
    if days < 0:
        raise ValueError("La garantía de pieza externa no puede ser negativa.")
    set_setting(EXTERNAL_PIECE_WARRANTY_DAYS_SETTING, str(days))


def set_default_warranty_days(days: int) -> None:
    """Guarda la duración predeterminada para futuras operaciones POS."""

    days = int(days)

    if days < 0:
        raise ValueError("La duración predeterminada no puede ser negativa.")

    set_setting(DEFAULT_WARRANTY_DAYS_SETTING, str(days))


def _row_to_warranty(row) -> Warranty:
    return Warranty(
        id=row[0],
        service_order_id=row[1],
        warranty_days=int(row[2] or 0),
        labor_warranty_days=int(row[3] or row[2] or 0),
        piece_warranty_days=int(row[4] or 0),
        starts_at=row[5] or "",
        expires_at=row[4] or "",
        source=row[5] or WARRANTY_SOURCE_CUSTOM,
        notes=row[6] or "",
        created_at=row[7] or "",
    )


def get_current_warranty(service_order_id: int) -> Warranty | None:
    """Obtiene la garantía oficial más reciente del expediente."""

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                id,
                service_order_id,
                warranty_days,
                labor_warranty_days,
                piece_warranty_days,
                starts_at,
                expires_at,
                source,
                notes,
                created_at
            FROM service_order_warranties
            WHERE service_order_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (service_order_id,),
        ).fetchone()

        return _row_to_warranty(row) if row else None

    finally:
        connection.close()


def get_service_order_warranties(service_order_id: int | None = None) -> list[Warranty]:
    """Obtiene el historial oficial de garantías, opcionalmente por expediente."""

    connection = get_connection()

    try:
        if service_order_id is None:
            rows = connection.execute(
                """
                SELECT
                    id,
                    service_order_id,
                    warranty_days,
                    starts_at,
                    expires_at,
                    source,
                    notes,
                    created_at
                FROM service_order_warranties
                ORDER BY id DESC
                """
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT
                    id,
                    service_order_id,
                    warranty_days,
                    starts_at,
                    expires_at,
                    source,
                    notes,
                    created_at
                FROM service_order_warranties
                WHERE service_order_id = ?
                ORDER BY id DESC
                """,
                (service_order_id,),
            ).fetchall()

        return [_row_to_warranty(row) for row in rows]

    finally:
        connection.close()


def apply_final_warranty(
    service_order_id: int,
    warranty_days: int,
    source: str = WARRANTY_SOURCE_CUSTOM,
    notes: str = "",
    connection=None,
    labor_warranty_days: int | None = None,
    piece_warranty_days: int | None = None,
) -> Warranty:
    """Crea el registro oficial de garantía durante el cierre definitivo.

    Esta función deliberadamente no representa el selector temporal del POS.
    Solo acepta un expediente ya ENTREGADO, por lo que la garantía oficial
    no puede nacer mientras la operación siga abierta o pueda cancelarse.
    """

    warranty_days = int(warranty_days)

    if warranty_days < 0:
        raise ValueError("La duración de la garantía no puede ser negativa.")

    if warranty_days == 0:
        raise ValueError("No se puede crear una garantía oficial de 0 días.")

    labor_warranty_days = warranty_days if labor_warranty_days is None else max(int(labor_warranty_days), 0)
    piece_warranty_days = warranty_days if piece_warranty_days is None else max(int(piece_warranty_days), 0)

    source = (source or WARRANTY_SOURCE_CUSTOM).strip().upper()

    if source not in {
        WARRANTY_SOURCE_DEFAULT,
        WARRANTY_SOURCE_CUSTOM,
    }:
        raise ValueError("El origen de la garantía no es válido.")

    owns_connection = connection is None

    if owns_connection:
        connection = get_connection()

    try:
        order = connection.execute(
            """
            SELECT status, delivered_at
            FROM service_orders
            WHERE id = ?
            """,
            (service_order_id,),
        ).fetchone()

        if order is None:
            raise ValueError("El expediente no existe.")

        if order[0] != STATUS_ENTREGADO:
            raise ValueError(
                "La garantía oficial solo puede crearse al finalizar la operación y entregar el servicio."
            )

        starts_at = order[1] or datetime.now().isoformat(timespec="seconds")
        start_dt = datetime.fromisoformat(starts_at)
        expires_at = (
            start_dt + timedelta(days=warranty_days)
        ).isoformat(timespec="seconds")

        # Si el expediente fue reabierto y vuelto a entregar, conservamos
        # el historial y la nueva garantía pasa a ser la vigente más reciente.
        cursor = connection.execute(
            """
            INSERT INTO service_order_warranties (
                service_order_id,
                warranty_days,
                labor_warranty_days,
                piece_warranty_days,
                starts_at,
                expires_at,
                source,
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                service_order_id,
                warranty_days,
                labor_warranty_days,
                piece_warranty_days,
                starts_at,
                expires_at,
                source,
                notes.strip(),
            ),
        )

        if owns_connection:
            connection.commit()

        row = connection.execute(
            """
            SELECT
                id,
                service_order_id,
                warranty_days,
                starts_at,
                expires_at,
                source,
                notes,
                created_at
            FROM service_order_warranties
            WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()

        if row is None:
            raise RuntimeError(
                "La garantía fue creada pero no pudo recuperarse."
            )

        return _row_to_warranty(row)

    except Exception:
        if owns_connection:
            connection.rollback()
        raise

    finally:
        if owns_connection:
            connection.close()



def get_warranty_by_id(warranty_id: int) -> Warranty | None:
    connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT
                id,
                service_order_id,
                warranty_days,
                starts_at,
                expires_at,
                source,
                notes,
                created_at
            FROM service_order_warranties
            WHERE id = ?
            """,
            (warranty_id,),
        ).fetchone()
        return _row_to_warranty(row) if row else None
    finally:
        connection.close()
