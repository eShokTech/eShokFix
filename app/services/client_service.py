from app.database.database import get_connection
from app.models.client import Client


def create_client(client: Client) -> int:
    """
    Crea un nuevo cliente y devuelve su ID.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO clients (
                name,
                phone,
                whatsapp,
                email,
                notes
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                client.name,
                client.phone,
                client.whatsapp,
                client.email,
                client.notes,
            ),
        )

        connection.commit()

        return cursor.lastrowid

    finally:
        connection.close()


def get_clients() -> list[Client]:
    """
    Devuelve todos los clientes registrados.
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
                notes
            FROM clients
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
            )
            for row in rows
        ]

    finally:
        connection.close()


def search_clients(search_text: str) -> list[Client]:
    """
    Busca clientes por nombre, teléfono, WhatsApp o email.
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
                notes
            FROM clients
            WHERE
                name LIKE ?
                OR phone LIKE ?
                OR whatsapp LIKE ?
                OR email LIKE ?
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
            )
            for row in rows
        ]

    finally:
        connection.close()


def get_client(client_id: int) -> Client | None:
    """
    Obtiene un cliente específico por su ID.

    Devuelve None si el cliente no existe.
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
                notes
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
    Elimina un cliente por su ID.

    Devuelve True si el cliente existía y fue eliminado.
    Devuelve False si el cliente no existe.
    """

    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            DELETE FROM clients
            WHERE id = ?
            """,
            (client_id,),
        )

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()