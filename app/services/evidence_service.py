from datetime import datetime

from app.database.database import get_connection
from app.models.evidence import ServiceOrderEvidence


def _row_to_evidence(row) -> ServiceOrderEvidence:
    """Convierte una fila SQLite en un objeto ServiceOrderEvidence."""

    return ServiceOrderEvidence(
        id=row[0],
        service_order_id=row[1],
        file_path=row[2] or "",
        evidence_type=row[3] or "",
        description=row[4] or "",
        created_by=row[5],
        created_at=row[6] or "",
    )


def _validate_service_order_id(service_order_id: int) -> None:
    """Valida que el ID del expediente sea válido."""

    if service_order_id is None:
        raise ValueError("El expediente es obligatorio.")

    if int(service_order_id) <= 0:
        raise ValueError("El expediente no es válido.")


def _validate_file_path(file_path: str) -> str:
    """Valida y normaliza la ruta física de la evidencia."""

    file_path = (file_path or "").strip()

    if not file_path:
        raise ValueError("La ruta del archivo de evidencia es obligatoria.")

    return file_path


def create_evidence(
    evidence: ServiceOrderEvidence,
) -> ServiceOrderEvidence:
    """Registra una evidencia asociada a un expediente."""

    _validate_service_order_id(evidence.service_order_id)

    file_path = _validate_file_path(evidence.file_path)

    connection = get_connection()

    try:
        order_exists = connection.execute(
            """
            SELECT 1
            FROM service_orders
            WHERE id = ?
            """,
            (evidence.service_order_id,),
        ).fetchone()

        if order_exists is None:
            raise ValueError("El expediente no existe.")

        now = datetime.now().isoformat(timespec="seconds")

        cursor = connection.execute(
            """
            INSERT INTO service_order_evidence (
                service_order_id,
                file_path,
                evidence_type,
                description,
                created_by,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                evidence.service_order_id,
                file_path,
                (evidence.evidence_type or "").strip(),
                (evidence.description or "").strip(),
                evidence.created_by,
                now,
            ),
        )

        evidence_id = cursor.lastrowid

        connection.commit()

        created_evidence = get_evidence(
            evidence_id,
            connection,
        )

        if created_evidence is None:
            raise RuntimeError(
                "La evidencia fue registrada pero no pudo recuperarse."
            )

        return created_evidence

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_evidence(
    evidence_id: int,
    connection=None,
) -> ServiceOrderEvidence | None:
    """Obtiene una evidencia por ID."""

    if evidence_id is None:
        return None

    owns_connection = connection is None

    if owns_connection:
        connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                id,
                service_order_id,
                file_path,
                evidence_type,
                description,
                created_by,
                created_at
            FROM service_order_evidence
            WHERE id = ?
            """,
            (evidence_id,),
        ).fetchone()

        if row is None:
            return None

        return _row_to_evidence(row)

    finally:
        if owns_connection:
            connection.close()


def get_service_order_evidence(
    service_order_id: int,
) -> list[ServiceOrderEvidence]:
    """Obtiene todas las evidencias de un expediente."""

    _validate_service_order_id(service_order_id)

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                service_order_id,
                file_path,
                evidence_type,
                description,
                created_by,
                created_at
            FROM service_order_evidence
            WHERE service_order_id = ?
            ORDER BY id ASC
            """,
            (service_order_id,),
        ).fetchall()

        return [
            _row_to_evidence(row)
            for row in rows
        ]

    finally:
        connection.close()


def update_evidence(
    evidence: ServiceOrderEvidence,
) -> ServiceOrderEvidence:
    """Actualiza los datos descriptivos de una evidencia."""

    if evidence.id is None:
        raise ValueError(
            "No se puede actualizar una evidencia sin ID."
        )

    _validate_service_order_id(evidence.service_order_id)

    file_path = _validate_file_path(evidence.file_path)

    connection = get_connection()

    try:
        existing = connection.execute(
            """
            SELECT 1
            FROM service_order_evidence
            WHERE id = ?
            """,
            (evidence.id,),
        ).fetchone()

        if existing is None:
            raise ValueError("La evidencia no existe.")

        now = datetime.now().isoformat(timespec="seconds")

        connection.execute(
            """
            UPDATE service_order_evidence
            SET
                service_order_id = ?,
                file_path = ?,
                evidence_type = ?,
                description = ?
            WHERE id = ?
            """,
            (
                evidence.service_order_id,
                file_path,
                (evidence.evidence_type or "").strip(),
                (evidence.description or "").strip(),
                evidence.id,
            ),
        )

        connection.commit()

        updated_evidence = get_evidence(
            evidence.id,
            connection,
        )

        if updated_evidence is None:
            raise RuntimeError(
                "La evidencia fue actualizada pero no pudo recuperarse."
            )

        return updated_evidence

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_service_order_evidence_count(service_order_id: int, connection=None) -> int:
    """Cuenta las evidencias registradas para un expediente."""

    _validate_service_order_id(service_order_id)

    owns_connection = connection is None

    if owns_connection:
        connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT COUNT(*)
            FROM service_order_evidence
            WHERE service_order_id = ?
            """,
            (service_order_id,),
        ).fetchone()

        return int(row[0] or 0) if row is not None else 0

    finally:
        if owns_connection:
            connection.close()


def delete_evidence(evidence_id: int) -> None:
    """Elimina el registro de una evidencia."""

    if evidence_id is None:
        raise ValueError("La evidencia es obligatoria.")

    connection = get_connection()

    try:
        existing = connection.execute(
            """
            SELECT 1
            FROM service_order_evidence
            WHERE id = ?
            """,
            (evidence_id,),
        ).fetchone()

        if existing is None:
            raise ValueError("La evidencia no existe.")

        connection.execute(
            """
            DELETE FROM service_order_evidence
            WHERE id = ?
            """,
            (evidence_id,),
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()