from app.database.database import get_connection
from app.models.device import Device


def create_device(device: Device) -> int:
    """
    Crea un nuevo equipo y devuelve su ID interno.

    El número visible del equipo se asigna de forma permanente
    dentro del cliente al que pertenece.
    """

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT COALESCE(MAX(client_device_number), 0) + 1
            FROM devices
            WHERE client_id = ?
            """,
            (device.client_id,),
        ).fetchone()

        client_device_number = row[0]

        cursor = connection.execute(
            """
            INSERT INTO devices (
                client_id,
                brand,
                model,
                imei,
                imei2,
                serial_number,
                color,
                password_note,
                notes,
                client_device_number,
                is_active
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (
                device.client_id,
                device.brand,
                device.model,
                device.imei,
                device.imei2,
                device.serial_number,
                device.color,
                device.password_note,
                device.notes,
                client_device_number,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_devices() -> list[Device]:
    """
    Devuelve todos los equipos activos.
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                client_id,
                brand,
                model,
                imei,
                imei2,
                serial_number,
                color,
                password_note,
                notes,
                client_device_number,
                is_active
            FROM devices
            WHERE is_active = 1
            ORDER BY brand COLLATE NOCASE, model COLLATE NOCASE
            """
        ).fetchall()

        return [
            Device(
                id=row[0],
                client_id=row[1],
                brand=row[2],
                model=row[3],
                imei=row[4] or "",
                imei2=row[5] or "",
                serial_number=row[6] or "",
                color=row[7] or "",
                password_note=row[8] or "",
                notes=row[9] or "",
                client_device_number=row[10],
                is_active=bool(row[11]),
            )
            for row in rows
        ]

    finally:
        connection.close()


def get_device(device_id: int) -> Device | None:
    """
    Obtiene un equipo específico por su ID.

    Puede devolver también equipos archivados para conservar
    acceso al historial.
    """

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                id,
                client_id,
                brand,
                model,
                imei,
                imei2,
                serial_number,
                color,
                password_note,
                notes,
                client_device_number,
                is_active
            FROM devices
            WHERE id = ?
            """,
            (device_id,),
        ).fetchone()

        if row is None:
            return None

        return Device(
            id=row[0],
            client_id=row[1],
            brand=row[2],
            model=row[3],
            imei=row[4] or "",
            imei2=row[5] or "",
            serial_number=row[6] or "",
            color=row[7] or "",
            password_note=row[8] or "",
            notes=row[9] or "",
            client_device_number=row[10],
            is_active=bool(row[11]),
        )

    finally:
        connection.close()


def search_devices(search_text: str) -> list[Device]:
    """
    Busca equipos activos por marca, modelo, IMEI, IMEI2
    o número de serie.
    """

    search_text = search_text.strip()

    if not search_text:
        return get_devices()

    connection = get_connection()

    try:
        search_pattern = f"%{search_text}%"

        rows = connection.execute(
            """
            SELECT
                id,
                client_id,
                brand,
                model,
                imei,
                imei2,
                serial_number,
                color,
                password_note,
                notes,
                client_device_number,
                is_active
            FROM devices
            WHERE
                is_active = 1
                AND (
                    brand LIKE ?
                    OR model LIKE ?
                    OR imei LIKE ?
                    OR imei2 LIKE ?
                    OR serial_number LIKE ?
                )
            ORDER BY brand COLLATE NOCASE, model COLLATE NOCASE
            """,
            (
                search_pattern,
                search_pattern,
                search_pattern,
                search_pattern,
                search_pattern,
            ),
        ).fetchall()

        return [
            Device(
                id=row[0],
                client_id=row[1],
                brand=row[2],
                model=row[3],
                imei=row[4] or "",
                imei2=row[5] or "",
                serial_number=row[6] or "",
                color=row[7] or "",
                password_note=row[8] or "",
                notes=row[9] or "",
                client_device_number=row[10],
                is_active=bool(row[11]),
            )
            for row in rows
        ]

    finally:
        connection.close()


def update_device(device: Device) -> bool:
    """
    Actualiza los datos de un equipo.

    Devuelve True si el equipo existía y fue actualizado.
    Devuelve False si el equipo no existe.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            UPDATE devices
            SET
                client_id = ?,
                brand = ?,
                model = ?,
                imei = ?,
                imei2 = ?,
                serial_number = ?,
                color = ?,
                password_note = ?,
                notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                device.client_id,
                device.brand,
                device.model,
                device.imei,
                device.imei2,
                device.serial_number,
                device.color,
                device.password_note,
                device.notes,
                device.id,
            ),
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def delete_device(device_id: int) -> bool:
    """
    Archiva un equipo por su ID.

    No elimina físicamente el registro para conservar
    su historial, su número visible y sus relaciones
    con expedientes.

    Devuelve True si el equipo estaba activo y fue archivado.
    Devuelve False si no existe o ya estaba archivado.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            UPDATE devices
            SET
                is_active = 0,
                updated_at = CURRENT_TIMESTAMP
            WHERE
                id = ?
                AND is_active = 1
            """,
            (device_id,),
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def get_devices_by_client(client_id: int) -> list[Device]:
    """
    Devuelve todos los equipos activos pertenecientes a un cliente.
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                client_id,
                brand,
                model,
                imei,
                imei2,
                serial_number,
                color,
                password_note,
                notes,
                client_device_number,
                is_active
            FROM devices
            WHERE
                client_id = ?
                AND is_active = 1
            ORDER BY client_device_number
            """,
            (client_id,),
        ).fetchall()

        return [
            Device(
                id=row[0],
                client_id=row[1],
                brand=row[2],
                model=row[3],
                imei=row[4] or "",
                imei2=row[5] or "",
                serial_number=row[6] or "",
                color=row[7] or "",
                password_note=row[8] or "",
                notes=row[9] or "",
                client_device_number=row[10],
                is_active=bool(row[11]),
            )
            for row in rows
        ]

    finally:
        connection.close()