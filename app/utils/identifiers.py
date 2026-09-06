def format_client_code(client_number: int | None) -> str:
    """
    Convierte el número visible de cliente en su formato de presentación.

    Ejemplo:
        1 -> CL1
        27 -> CL27
    """

    if client_number is None:
        return "-"

    return f"CL{client_number}"


def format_device_code(client_device_number: int | None) -> str:
    """
    Convierte el número visible de equipo en su formato de presentación.

    El número pertenece al cliente, por lo que:
        1 -> EQ1
        2 -> EQ2
    """

    if client_device_number is None:
        return "-"

    return f"EQ{client_device_number}"


def format_order_code(folio: str | None) -> str:
    """
    Devuelve el folio visible del expediente.

    Ejemplo:
        ORD-00001 -> ORD-00001

    Si por alguna razón el expediente no tiene folio,
    no expone el ID interno de SQLite.
    """

    if not folio:
        return "-"

    return folio.strip()