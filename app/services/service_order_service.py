import secrets
from datetime import datetime

from app.database.database import get_connection
from app.models.service_order import ServiceOrder


# Estados canónicos del servicio.
STATUS_REGISTRADO = "REGISTRADO"
STATUS_DIAGNOSTICO = "DIAGNÓSTICO"
STATUS_ESPERANDO_AUTORIZACION = "ESPERANDO AUTORIZACIÓN"
STATUS_EN_REPARACION = "EN REPARACIÓN"
STATUS_LISTO = "LISTO"
STATUS_ENTREGADO = "ENTREGADO"
STATUS_CANCELADO = "CANCELADO"


VALID_STATUSES = {
    STATUS_REGISTRADO,
    STATUS_DIAGNOSTICO,
    STATUS_ESPERANDO_AUTORIZACION,
    STATUS_EN_REPARACION,
    STATUS_LISTO,
    STATUS_ENTREGADO,
    STATUS_CANCELADO,
}


# Acciones de negocio. La interfaz de escritorio, la futura app móvil
# y posteriormente cualquier API/asistente deben trabajar con estas acciones,
# no con cambios de estado directos sobre la base de datos.
ACTION_START_DIAGNOSIS = "INICIAR DIAGNÓSTICO"
ACTION_REQUEST_AUTHORIZATION = "SOLICITAR AUTORIZACIÓN"
ACTION_START_REPAIR = "INICIAR REPARACIÓN"
ACTION_MARK_READY = "MARCAR LISTO"
ACTION_DELIVER = "ENTREGAR"
ACTION_CANCEL = "CANCELAR"


VALID_ACTIONS = {
    ACTION_START_DIAGNOSIS,
    ACTION_REQUEST_AUTHORIZATION,
    ACTION_START_REPAIR,
    ACTION_MARK_READY,
    ACTION_DELIVER,
    ACTION_CANCEL,
}


# Flujo normal del servicio.
# DIAGNÓSTICO puede pasar directamente a EN REPARACIÓN cuando no se requiere
# autorización. LISTO puede regresar a EN REPARACIÓN para permitir retrabajo
# antes de la entrega.
ALLOWED_TRANSITIONS = {
    STATUS_REGISTRADO: {
        STATUS_DIAGNOSTICO,
        STATUS_CANCELADO,
    },
    STATUS_DIAGNOSTICO: {
        STATUS_ESPERANDO_AUTORIZACION,
        STATUS_EN_REPARACION,
        STATUS_CANCELADO,
    },
    STATUS_ESPERANDO_AUTORIZACION: {
        STATUS_EN_REPARACION,
        STATUS_CANCELADO,
    },
    STATUS_EN_REPARACION: {
        STATUS_LISTO,
        STATUS_CANCELADO,
    },
    STATUS_LISTO: {
        STATUS_EN_REPARACION,
        STATUS_ENTREGADO,
        STATUS_CANCELADO,
    },
    STATUS_ENTREGADO: set(),
    STATUS_CANCELADO: set(),
}


ACTION_TARGET_STATUS = {
    ACTION_START_DIAGNOSIS: STATUS_DIAGNOSTICO,
    ACTION_REQUEST_AUTHORIZATION: STATUS_ESPERANDO_AUTORIZACION,
    ACTION_START_REPAIR: STATUS_EN_REPARACION,
    ACTION_MARK_READY: STATUS_LISTO,
    ACTION_DELIVER: STATUS_ENTREGADO,
    ACTION_CANCEL: STATUS_CANCELADO,
}


def generate_folio(connection) -> str:
    """Genera el siguiente folio de expediente."""

    row = connection.execute(
        """
        SELECT folio
        FROM service_orders
        ORDER BY id DESC
        LIMIT 1
        """
    ).fetchone()

    if row is None:
        next_number = 1
    else:
        last_folio = row[0] or ""

        try:
            next_number = int(last_folio.split("-")[-1]) + 1
        except (ValueError, IndexError):
            next_number = 1

    while True:
        folio = f"ORD-{next_number:05d}"

        exists = connection.execute(
            """
            SELECT 1
            FROM service_orders
            WHERE folio = ?
            """,
            (folio,),
        ).fetchone()

        if exists is None:
            return folio

        next_number += 1


def generate_public_token() -> str:
    """Genera un identificador seguro para el expediente."""

    return secrets.token_urlsafe(24)


def calculate_balance(price: float, advance: float) -> float:
    """Calcula el saldo pendiente."""

    price = max(float(price), 0.0)
    advance = max(float(advance), 0.0)

    balance = price - advance

    return max(balance, 0.0)


def _normalize_status(status: str | None) -> str:
    """Normaliza el nombre histórico RECIBIDO al estado canónico REGISTRADO."""

    status = (status or "").strip()

    if status == "RECIBIDO":
        return STATUS_REGISTRADO

    return status


def _validate_transition(previous_status: str, new_status: str) -> None:
    """Valida que un cambio de estado sea permitido por el flujo de negocio."""

    previous_status = _normalize_status(previous_status)
    new_status = _normalize_status(new_status)

    if new_status not in VALID_STATUSES:
        raise ValueError("El estado del expediente no es válido.")

    if previous_status == new_status:
        return

    allowed = ALLOWED_TRANSITIONS.get(previous_status, set())

    if new_status not in allowed:
        raise ValueError(
            f"No se puede cambiar el expediente de "
            f"{previous_status} a {new_status}."
        )


def get_available_actions(status: str) -> list[str]:
    """Devuelve las acciones de negocio disponibles para un estado."""

    status = _normalize_status(status)

    available_actions = []

    for action, target_status in ACTION_TARGET_STATUS.items():
        if target_status in ALLOWED_TRANSITIONS.get(status, set()):
            available_actions.append(action)

    return available_actions


def apply_service_order_action(
    order_id: int,
    action: str,
    notes: str = "",
    changed_by: int | None = None,
) -> ServiceOrder:
    """Aplica una acción de negocio y registra el cambio de estado.

    Esta es la entrada central para cambiar estados desde cualquier interfaz.
    """

    action = (action or "").strip().upper()

    if action not in VALID_ACTIONS:
        raise ValueError("La acción del expediente no es válida.")

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT status
            FROM service_orders
            WHERE id = ?
            """,
            (order_id,),
        ).fetchone()

        if row is None:
            raise ValueError("El expediente no existe.")

        previous_status = _normalize_status(row[0])
        new_status = ACTION_TARGET_STATUS[action]

        _validate_transition(previous_status, new_status)

        now = datetime.now().isoformat(timespec="seconds")

        connection.execute(
            """
            UPDATE service_orders
            SET
                status = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                new_status,
                now,
                order_id,
            ),
        )

        history_notes = notes.strip()

        if not history_notes:
            history_notes = f"Acción aplicada: {action}."

        connection.execute(
            """
            INSERT INTO service_order_status_history (
                service_order_id,
                status,
                changed_by,
                notes
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                order_id,
                new_status,
                changed_by,
                history_notes,
            ),
        )

        connection.commit()

        updated_order = get_service_order(order_id, connection)

        if updated_order is None:
            raise RuntimeError(
                "El estado fue actualizado pero el expediente no pudo recuperarse."
            )

        return updated_order

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def _row_to_service_order(row) -> ServiceOrder:
    """Convierte una fila SQLite en un objeto ServiceOrder."""

    return ServiceOrder(
        id=row[0],
        folio=row[1],
        client_id=row[2],
        device_id=row[3],
        failure_description=row[4] or "",
        diagnosis=row[5] or "",
        technician=row[6] or "",
        status=_normalize_status(row[7]) or STATUS_REGISTRADO,
        price=float(row[8] or 0),
        advance=float(row[9] or 0),
        balance=float(row[10] or 0),
        currency_code=row[11] or "MXN",
        payment_method=row[12] or "",
        received_at=row[13] or "",
        estimated_delivery_at=row[14] or "",
        warranty_days=int(row[15] or 0),
        completed_at=row[16] or "",
        delivered_at=row[17] or "",
        notes=row[18] or "",
        created_at=row[19] or "",
        updated_at=row[20] or "",
        customer_name=row[21] or "",
        customer_phone=row[22] or "",
        public_token=row[23] or "",
        include_qr=bool(row[24]),
    )


def create_service_order(order: ServiceOrder) -> ServiceOrder:
    """Crea un nuevo expediente."""

    if order.device_id is None:
        raise ValueError("El expediente necesita un equipo.")

    if not order.failure_description.strip():
        raise ValueError("La falla o servicio solicitado es obligatorio.")

    order.status = _normalize_status(order.status) or STATUS_REGISTRADO

    if order.status not in VALID_STATUSES:
        raise ValueError("El estado del expediente no es válido.")

    if order.status != STATUS_REGISTRADO:
        raise ValueError(
            "Un expediente nuevo debe comenzar en REGISTRADO."
        )

    price = max(float(order.price), 0.0)
    advance = max(float(order.advance), 0.0)

    if advance > price:
        raise ValueError(
            "El anticipo no puede ser mayor que el precio."
        )

    balance = calculate_balance(price, advance)

    currency_code = (order.currency_code or "MXN").strip().upper()

    if currency_code not in {"MXN", "USD"}:
        raise ValueError("La moneda del expediente no es válida.")

    connection = get_connection()

    try:
        folio = order.folio.strip() or generate_folio(connection)
        public_token = order.public_token.strip() or generate_public_token()

        now = datetime.now().isoformat(timespec="seconds")

        cursor = connection.execute(
            """
            INSERT INTO service_orders (
                folio,
                client_id,
                device_id,
                failure_description,
                diagnosis,
                technician,
                status,
                price,
                advance,
                balance,
                currency_code,
                payment_method,
                estimated_delivery_at,
                warranty_days,
                notes,
                customer_name,
                customer_phone,
                public_token,
                include_qr,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                folio,
                order.client_id,
                order.device_id,
                order.failure_description.strip(),
                order.diagnosis.strip(),
                order.technician.strip(),
                order.status,
                price,
                advance,
                balance,
                currency_code,
                order.payment_method.strip(),
                order.estimated_delivery_at.strip(),
                max(int(order.warranty_days or 0), 0),
                order.notes.strip(),
                order.customer_name.strip(),
                order.customer_phone.strip(),
                public_token,
                1 if order.include_qr else 0,
                now,
                now,
            ),
        )

        order_id = cursor.lastrowid

        connection.execute(
            """
            INSERT INTO service_order_status_history (
                service_order_id,
                status,
                changed_by,
                notes
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                order_id,
                order.status,
                None,
                "Expediente creado.",
            ),
        )

        connection.commit()

        created_order = get_service_order(order_id, connection)

        if created_order is None:
            raise RuntimeError(
                "El expediente fue creado pero no pudo recuperarse."
            )

        return created_order

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()



def get_service_order_status_history(order_id: int) -> list[dict]:
    """Obtiene la línea de tiempo de estados de un expediente."""
    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                status,
                changed_by,
                notes,
                created_at
            FROM service_order_status_history
            WHERE service_order_id = ?
            ORDER BY id ASC
            """,
            (order_id,),
        ).fetchall()

        return [
            {
                "id": row[0],
                "status": row[1],
                "changed_by": row[2],
                "notes": row[3] or "",
                "created_at": row[4] or "",
            }
            for row in rows
        ]

    finally:
        connection.close()



def get_latest_service_order_by_device(device_id: int) -> ServiceOrder | None:
    """Obtiene el expediente más reciente asociado a un equipo."""
    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT id
            FROM service_orders
            WHERE device_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (device_id,),
        ).fetchone()

        if row is None:
            return None

        return get_service_order(row[0], connection)

    finally:
        connection.close()


def get_service_order(order_id: int, connection=None) -> ServiceOrder | None:
    """Obtiene un expediente por ID."""

    owns_connection = connection is None

    if owns_connection:
        connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                id,
                folio,
                client_id,
                device_id,
                failure_description,
                diagnosis,
                technician,
                status,
                price,
                advance,
                balance,
                currency_code,
                payment_method,
                received_at,
                estimated_delivery_at,
                warranty_days,
                completed_at,
                delivered_at,
                notes,
                created_at,
                updated_at,
                customer_name,
                customer_phone,
                public_token,
                include_qr
            FROM service_orders
            WHERE id = ?
            """,
            (order_id,),
        ).fetchone()

        if row is None:
            return None

        return _row_to_service_order(row)

    finally:
        if owns_connection:
            connection.close()


def get_service_order_by_folio(folio: str) -> ServiceOrder | None:
    """Obtiene un expediente por folio."""

    folio = folio.strip()

    if not folio:
        return None

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                id,
                folio,
                client_id,
                device_id,
                failure_description,
                diagnosis,
                technician,
                status,
                price,
                advance,
                balance,
                currency_code,
                payment_method,
                received_at,
                estimated_delivery_at,
                warranty_days,
                completed_at,
                delivered_at,
                notes,
                created_at,
                updated_at,
                customer_name,
                customer_phone,
                public_token,
                include_qr
            FROM service_orders
            WHERE folio = ?
            """,
            (folio,),
        ).fetchone()

        if row is None:
            return None

        return _row_to_service_order(row)

    finally:
        connection.close()


def get_service_order_by_token(
    public_token: str,
) -> ServiceOrder | None:
    """Obtiene un expediente mediante su identificador público."""

    public_token = public_token.strip()

    if not public_token:
        return None

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                id,
                folio,
                client_id,
                device_id,
                failure_description,
                diagnosis,
                technician,
                status,
                price,
                advance,
                balance,
                currency_code,
                payment_method,
                received_at,
                estimated_delivery_at,
                warranty_days,
                completed_at,
                delivered_at,
                notes,
                created_at,
                updated_at,
                customer_name,
                customer_phone,
                public_token,
                include_qr
            FROM service_orders
            WHERE public_token = ?
            """,
            (public_token,),
        ).fetchone()

        if row is None:
            return None

        return _row_to_service_order(row)

    finally:
        connection.close()


def get_service_orders() -> list[ServiceOrder]:
    """Obtiene todos los expedientes."""

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                service_orders.id,
                service_orders.folio,
                service_orders.client_id,
                service_orders.device_id,
                service_orders.failure_description,
                service_orders.diagnosis,
                service_orders.technician,
                service_orders.status,
                service_orders.price,
                service_orders.advance,
                service_orders.balance,
                service_orders.currency_code,
                service_orders.payment_method,
                service_orders.received_at,
                service_orders.estimated_delivery_at,
                service_orders.warranty_days,
                service_orders.completed_at,
                service_orders.delivered_at,
                service_orders.notes,
                service_orders.created_at,
                service_orders.updated_at,
                COALESCE(
                    NULLIF(service_orders.customer_name, ''),
                    clients.name,
                    ''
                ) AS customer_name,
                service_orders.customer_phone,
                service_orders.public_token,
                service_orders.include_qr
            FROM service_orders
            LEFT JOIN clients
                ON clients.id = service_orders.client_id
            ORDER BY service_orders.id DESC
            """
        ).fetchall()

        return [
            _row_to_service_order(row)
            for row in rows
        ]

    finally:
        connection.close()


def search_service_orders(search_text: str) -> list[ServiceOrder]:
    """Busca expedientes por folio, cliente, teléfono o descripción."""

    search_text = search_text.strip()

    if not search_text:
        return get_service_orders()

    pattern = f"%{search_text}%"

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                so.id,
                so.folio,
                so.client_id,
                so.device_id,
                so.failure_description,
                so.diagnosis,
                so.technician,
                so.status,
                so.price,
                so.advance,
                so.balance,
                so.currency_code,
                so.payment_method,
                so.received_at,
                so.estimated_delivery_at,
                so.warranty_days,
                so.completed_at,
                so.delivered_at,
                so.notes,
                so.created_at,
                so.updated_at,
                so.customer_name,
                so.customer_phone,
                so.public_token,
                so.include_qr
            FROM service_orders AS so
            LEFT JOIN clients AS c
                ON c.id = so.client_id
            LEFT JOIN devices AS d
                ON d.id = so.device_id
            WHERE
                so.folio LIKE ?
                OR so.customer_name LIKE ?
                OR so.customer_phone LIKE ?
                OR c.name LIKE ?
                OR c.phone LIKE ?
                OR d.imei LIKE ?
                OR d.imei2 LIKE ?
                OR d.serial_number LIKE ?
                OR so.failure_description LIKE ?
                OR so.diagnosis LIKE ?
            ORDER BY so.id DESC
            """,
            (
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
                pattern,
            ),
        ).fetchall()

        return [
            _row_to_service_order(row)
            for row in rows
        ]

    finally:
        connection.close()


def reopen_delivered_service_order(
    order_id: int,
    new_status: str,
) -> ServiceOrder:
    """Reabre un expediente entregado desde el modo de edición.

    Esta operación es deliberadamente independiente del flujo normal:
    la lista de Servicios nunca puede usarla y la UI de Expediente
    solo la expone después de activar Editar.
    """
    new_status = _normalize_status(new_status)

    allowed_reopen_statuses = {
        STATUS_REGISTRADO,
        STATUS_DIAGNOSTICO,
        STATUS_ESPERANDO_AUTORIZACION,
        STATUS_EN_REPARACION,
        STATUS_LISTO,
    }

    if new_status not in allowed_reopen_statuses:
        raise ValueError(
            "El estado de reapertura no es válido."
        )

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT status
            FROM service_orders
            WHERE id = ?
            """,
            (order_id,),
        ).fetchone()

        if row is None:
            raise ValueError("El expediente no existe.")

        previous_status = _normalize_status(row[0])

        if previous_status != STATUS_ENTREGADO:
            raise ValueError(
                "Solo un expediente ENTREGADO puede reabrirse mediante esta acción."
            )

        now = datetime.now().isoformat(timespec="seconds")

        connection.execute(
            """
            UPDATE service_orders
            SET
                status = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                new_status,
                now,
                order_id,
            ),
        )

        connection.execute(
            """
            INSERT INTO service_order_status_history (
                service_order_id,
                status,
                changed_by,
                notes
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                order_id,
                new_status,
                None,
                "Expediente reabierto desde Editar.",
            ),
        )

        connection.commit()

        updated_order = get_service_order(
            order_id,
            connection,
        )

        if updated_order is None:
            raise RuntimeError(
                "El expediente fue reabierto pero no pudo recuperarse."
            )

        return updated_order

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_service_order(order: ServiceOrder) -> ServiceOrder:
    """Actualiza los datos de un expediente existente."""

    if order.id is None:
        raise ValueError(
            "No se puede actualizar un expediente sin ID."
        )

    if order.device_id is None:
        raise ValueError("El expediente necesita un equipo.")

    if not order.failure_description.strip():
        raise ValueError("La falla o servicio solicitado es obligatorio.")

    order.status = _normalize_status(order.status)

    if order.status not in VALID_STATUSES:
        raise ValueError("El estado del expediente no es válido.")

    price = max(float(order.price), 0.0)
    advance = max(float(order.advance), 0.0)

    if advance > price:
        raise ValueError(
            "El anticipo no puede ser mayor que el precio."
        )

    balance = calculate_balance(price, advance)

    currency_code = (order.currency_code or "MXN").strip().upper()

    if currency_code not in {"MXN", "USD"}:
        raise ValueError("La moneda del expediente no es válida.")

    connection = get_connection()

    try:
        existing_row = connection.execute(
            """
            SELECT status
            FROM service_orders
            WHERE id = ?
            """,
            (order.id,),
        ).fetchone()

        if existing_row is None:
            raise ValueError(
                "El expediente no existe."
            )

        previous_status = _normalize_status(existing_row[0])

        if previous_status != order.status:
            _validate_transition(previous_status, order.status)

        now = datetime.now().isoformat(timespec="seconds")

        connection.execute(
            """
            UPDATE service_orders
            SET
                client_id = ?,
                device_id = ?,
                failure_description = ?,
                diagnosis = ?,
                technician = ?,
                status = ?,
                price = ?,
                advance = ?,
                balance = ?,
                currency_code = ?,
                payment_method = ?,
                estimated_delivery_at = ?,
                warranty_days = ?,
                notes = ?,
                customer_name = ?,
                customer_phone = ?,
                include_qr = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                order.client_id,
                order.device_id,
                order.failure_description.strip(),
                order.diagnosis.strip(),
                order.technician.strip(),
                order.status,
                price,
                advance,
                balance,
                currency_code,
                order.payment_method.strip(),
                order.estimated_delivery_at.strip(),
                max(int(order.warranty_days or 0), 0),
                order.notes.strip(),
                order.customer_name.strip(),
                order.customer_phone.strip(),
                1 if order.include_qr else 0,
                now,
                order.id,
            ),
        )

        if previous_status != order.status:
            connection.execute(
                """
                INSERT INTO service_order_status_history (
                    service_order_id,
                    status,
                    changed_by,
                    notes
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    order.id,
                    order.status,
                    None,
                    "Estado actualizado.",
                ),
            )

        connection.commit()

        updated_order = get_service_order(
            order.id,
            connection,
        )

        if updated_order is None:
            raise RuntimeError(
                "El expediente fue actualizado pero no pudo recuperarse."
            )

        return updated_order

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
