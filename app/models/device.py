from dataclasses import dataclass


@dataclass
class Device:
    """
    Representa un equipo registrado en eShokFix.
    """

    id: int | None = None
    client_id: int | None = None
    brand: str = ""
    model: str = ""
    imei: str = ""
    imei2: str = ""
    serial_number: str = ""
    color: str = ""
    password_note: str = ""
    notes: str = ""

    client_device_number: int | None = None
    is_active: bool = True