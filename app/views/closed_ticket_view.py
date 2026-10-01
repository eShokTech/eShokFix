from app.services.ticket_service import print_ticket
from app.ui.components.glass_message_box import GlassMessageBox


def show_closed_ticket_message(parent, operation_id: int, title: str, message: str) -> None:
    """Muestra el cierre y permite reimprimir con la configuración vigente."""
    while True:
        result = GlassMessageBox._show(
            parent,
            title,
            message,
            ["Reimprimir", "Continuar"],
        )

        if result == "Reimprimir":
            try:
                print_ticket(operation_id)
            except Exception as exc:
                GlassMessageBox.warning(
                    parent,
                    "No se pudo imprimir",
                    str(exc),
                )
            continue

        return
