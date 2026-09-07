from datetime import datetime

from app.database.database import get_connection
from app.services.service_order_service import (
    STATUS_DIAGNOSTICO,
    STATUS_EN_REPARACION,
    STATUS_ESPERANDO_AUTORIZACION,
    STATUS_LISTO,
    get_service_order,
)


DIAGNOSIS_EDITABLE_STATUSES = {
    STATUS_DIAGNOSTICO,
    STATUS_ESPERANDO_AUTORIZACION,
    STATUS_EN_REPARACION,
    STATUS_LISTO,
}


def get_service_diagnosis(order_id: int) -> str:
    """Obtiene el diagnóstico registrado de un expediente."""

    order = get_service_order(order_id)

    if order is None:
        raise ValueError("El expediente no existe.")

    return order.diagnosis or ""


def save_service_diagnosis(order_id: int, diagnosis: str) -> str:
    """Guarda el diagnóstico del expediente.

    El diagnóstico es información operativa del servicio y puede actualizarse
    mientras el servicio siga activo. El cambio no modifica por sí mismo el
    estado del expediente.
    """

    diagnosis = (diagnosis or "").strip()

    if not diagnosis:
        raise ValueError("El diagnóstico no puede estar vacío.")

    order = get_service_order(order_id)

    if order is None:
        raise ValueError("El expediente no existe.")

    if order.status not in DIAGNOSIS_EDITABLE_STATUSES:
        raise ValueError(
            "El diagnóstico ya no puede modificarse en este estado."
        )

    connection = get_connection()

    try:
        now = datetime.now().isoformat(timespec="seconds")

        connection.execute(
            """
            UPDATE service_orders
            SET diagnosis = ?, updated_at = ?
            WHERE id = ?
            """,
            (diagnosis, now, order_id),
        )

        connection.commit()
        return diagnosis

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
