from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLabel, QVBoxLayout

from app.models.notification import Notification
from app.services.notification_service import mark_popup_shown
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_dialog import GlassDialog


class NotificationPopup(GlassDialog):
    notification_open_requested = Signal(str, object)

    def __init__(self, notification: Notification, parent=None):
        super().__init__(parent, title="Notificación", window_controls=False)
        self.notification = notification
        self.resize(500, 300)
        self.close_button.show()
        self.close_button.move(self.width() - 52, 20)

        root = QVBoxLayout(self)
        root.setContentsMargins(36, 38, 36, 30)
        root.setSpacing(10)

        title = QLabel(notification.title)
        title.setObjectName("popupTitle")
        root.addWidget(title)

        message = QLabel(notification.message)
        message.setObjectName("popupMessage")
        message.setWordWrap(True)
        root.addWidget(message)

        hint = QLabel("El aviso permanecerá disponible en Notificaciones.")
        hint.setObjectName("popupHint")
        hint.setWordWrap(True)
        root.addWidget(hint)
        root.addStretch()

        open_button = GlassButton("Abrir", variant=GlassButton.PRIMARY)
        open_button.clicked.connect(self._open_destination)
        root.addWidget(open_button)

        self.setStyleSheet("""
            QLabel#popupTitle { color: #292631; font-size: 21px; font-weight: 700; }
            QLabel#popupMessage { color: #4F4858; font-size: 13px; }
            QLabel#popupHint { color: #898391; font-size: 11px; }
        """)

    def resizeEvent(self, event):
        self.close_button.move(self.width() - 52, 20)
        super().resizeEvent(event)

    def showEvent(self, event):
        mark_popup_shown(self.notification.id)
        super().showEvent(event)


    def _open_destination(self):
        mark_popup_shown(self.notification.id)
        self.notification_open_requested.emit(
            self.notification.destination,
            {
                "destination_id": self.notification.destination_id,
                "action": self.notification.action,
            },
        )
        self.accept()
