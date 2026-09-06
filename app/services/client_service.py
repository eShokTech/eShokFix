from app.database.database import get_connection
from app.models.client import Client


def create_client(client: Client) -> int:
    """
    Crea un nuevo cliente y devuelve su ID interno.
    El número visible del cliente se asigna de forma permanente.
    """

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT COALESCE(MAX(client_number), 0) + 1
            FROM clients
            """
        ).fetchone()

        client_number = row[0]

        cursor = connection.execute(
            """
            INSERT INTO clients (
                name,
                phone,
                whatsapp,
                email,
                notes,
                client_number,
                is_active
            )
            VALUES (?, ?, ?, ?, ?, ?, 1)
            """,
            (
                client.name,
                client.phone,
                client.whatsapp,
                client.email,
                client.notes,
                client_number,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_clients() -> list[Client]:
    """
    Devuelve todos los clientes activos.
    """

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                id,
                name,
                phone,
                whatsapp,
                email,
                notes,
                client_number,
                is_active
            FROM clients
            WHERE is_active = 1
            ORDER BY name COLLATE NOCASE
            """
        ).fetchall()

        return [
            Client(
                id=row[0],
                name=row[1],
                phone=row[2] or "",
                whatsapp=row[3] or "",
                email=row[4] or "",
                notes=row[5] or "",
                client_number=row[6],
                is_active=bool(row[7]),
            )
            for row in rows
        ]

    finally:
        connection.close()


def search_clients(search_text: str) -> list[Client]:
    """
    Busca clientes activos por nombre, teléfono, WhatsApp o email.
    """

    search_text = search_text.strip()

    if not search_text:
        return get_clients()

    connection = get_connection()

    try:
        search_pattern = f"%{search_text}%"

        rows = connection.execute(
            """
            SELECT
                id,
                name,
                phone,
                whatsapp,
                email,
                notes,
                client_number,
                is_active
            FROM clients
            WHERE
                is_active = 1
                AND (
                    name LIKE ?
                    OR phone LIKE ?
                    OR whatsapp LIKE ?
                    OR email LIKE ?
                )
            ORDER BY name COLLATE NOCASE
            """,
            (
                search_pattern,
                search_pattern,
                search_pattern,
                search_pattern,
            ),
        ).fetchall()

        return [
            Client(
                id=row[0],
                name=row[1],
                phone=row[2] or "",
                whatsapp=row[3] or "",
                email=row[4] or "",
                notes=row[5] or "",
                client_number=row[6],
                is_active=bool(row[7]),
            )
            for row in rows
        ]

    finally:
        connection.close()


def get_client(client_id: int) -> Client | None:
    """
    Obtiene un cliente específico por su ID.

    Puede devolver también clientes archivados para conservar
    acceso al historial.
    """

    connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT
                id,
                name,
                phone,
                whatsapp,
                email,
                notes,
                client_number,
                is_active
            FROM clients
            WHERE id = ?
            """,
            (client_id,),
        ).fetchone()

        if row is None:
            return None

        return Client(
            id=row[0],
            name=row[1],
            phone=row[2] or "",
            whatsapp=row[3] or "",
            email=row[4] or "",
            notes=row[5] or "",
            client_number=row[6],
            is_active=bool(row[7]),
        )

    finally:
        connection.close()


def update_client(client: Client) -> bool:
    """
    Actualiza los datos de un cliente.

    Devuelve True si el cliente existía y fue actualizado.
    Devuelve False si el cliente no existe.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            UPDATE clients
            SET
                name = ?,
                phone = ?,
                whatsapp = ?,
                email = ?,
                notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                client.name,
                client.phone,
                client.whatsapp,
                client.email,
                client.notes,
                client.id,
            ),
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def delete_client(client_id: int) -> bool:
    """
    Archiva un cliente por su ID.

    No elimina físicamente el registro para conservar su historial,
    su número visible y sus relaciones con expedientes y equipos.

    Devuelve True si el cliente estaba activo y fue archivado.
    Devuelve False si no existe o ya estaba archivado.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            UPDATE clients
            SET
                is_active = 0,
                updated_at = CURRENT_TIMESTAMP
            WHERE
                id = ?
                AND is_active = 1
            """,
            (client_id,),
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()