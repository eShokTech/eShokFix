from dataclasses import dataclass

@dataclass
class Notification:
    id: int | None = None
    notification_type: str = ""
    priority: str = "NORMAL"
    event_key: str = ""
    title: str = ""
    message: str = ""
    created_at: str = ""
    read: bool = False
    closed: bool = False
    popup_shown: bool = False
    destination: str = ""
    destination_id: int | None = None
    action: str = ""
