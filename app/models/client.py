from dataclasses import dataclass


@dataclass
class Client:
    """
    Representa un cliente de eShokFix.
    """

    id: int | None = None
    name: str = ""
    phone: str = ""
    whatsapp: str = ""
    email: str = ""
    notes: str = ""