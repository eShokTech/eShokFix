from PySide6.QtWidgets import QMessageBox

from app.services.ticket_service import print_ticket


def show_closed_ticket_message(parent, operation_id: int, title: str, message: str) -> None:
    """Muestra el cierre financiero y permite reimprimir con la configuración vigente."""
    while True:
        result = QMessageBox.Ok
        dialog = _ClosedTicketDialog(parent, title, message)
        dialog.exec()

        if dialog.action == "reprint":
            try:
                print_ticket(operation_id)
            except Exception as exc:
                _show_error(parent, "No se pudo imprimir", str(exc))
            continue

        return


class _ClosedTicketDialog(QMessageBox):
    def __init__(self, parent, title, message):
        super().__init__(parent)
        self.action = "continue"
        self.setWindowTitle(title)
        self.setText(message)
        self.setIcon(QMessageBox.Icon.Information)
        reprint = self.addButton("Reimprimir", QMessageBox.ButtonRole.ActionRole)
        continue_button = self.addButton("Continuar", QMessageBox.ButtonRole.AcceptRole)
        self._reprint = reprint
        self._continue = continue_button
        self.buttonClicked.connect(self._clicked)

    def _clicked(self, button):
        if button is self._reprint:
            self.action = "reprint"
        else:
            self.action = "continue"


def _show_error(parent, title, message):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setText(message)
    box.addButton("Aceptar", QMessageBox.ButtonRole.AcceptRole)
    box.exec()
