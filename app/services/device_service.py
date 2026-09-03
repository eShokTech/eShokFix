from app.database.database import get_connection
from app.models.device import Device


def create_device(device: Device) -> int:
    """
    Crea un nuevo equipo y devuelve su ID.
    """

    connection = get_connection()

    try:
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
                notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()

def get_devices() -> list[Device]:
    """
    Devuelve todos los equipos registrados.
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
                notes
            FROM devices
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
            )
            for row in rows
        ]

    finally:
        connection.close()

def get_device(device_id: int) -> Device | None:
    """
    Obtiene un equipo específico por su ID.

    Devuelve None si el equipo no existe.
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
                notes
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
        )

    finally:
        connection.close()

def search_devices(search_text: str) -> list[Device]:
    """
    Busca equipos por marca, modelo, IMEI, IMEI2 o número de serie.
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
                notes
            FROM devices
            WHERE
                brand LIKE ?
                OR model LIKE ?
                OR imei LIKE ?
                OR imei2 LIKE ?
                OR serial_number LIKE ?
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
    Elimina un equipo por su ID.

    Devuelve True si el equipo existía y fue eliminado.
    Devuelve False si el equipo no existe.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            DELETE FROM devices
            WHERE id = ?
            """,
            (device_id,),
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def get_devices_by_client(client_id: int) -> list[Device]:
    """
    Devuelve todos los equipos pertenecientes a un cliente.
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
                notes
            FROM devices
            WHERE client_id = ?
            ORDER BY brand COLLATE NOCASE, model COLLATE NOCASE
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
            )
            for row in rows
        ]

    finally:
        connection.close()