from datetime import datetime

from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QVBoxLayout

from app.models.notification import Notification
from app.services.notification_service import get_notifications, mark_read
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_dialog import GlassDialog


class NotificationCenterDialog(GlassDialog):
    notification_open_requested = Signal(str, object)

    def __init__(self, parent=None):
        super().__init__(parent, title="Notificaciones", window_controls=False)
        self.resize(760, 560)
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(36, 30, 36, 30)
        root.setSpacing(12)

        title_row = QHBoxLayout()
        title = QLabel("Notificaciones")
        title.setObjectName("notificationTitle")
        title_row.addWidget(title)
        title_row.addStretch()
        self.counter = QLabel()
        self.counter.setObjectName("notificationCounter")
        title_row.addWidget(self.counter)
        root.addLayout(title_row)

        subtitle = QLabel(
            "Los avisos permanecen aquí aunque cierres el popup. Doble clic para abrir su destino."
        )
        subtitle.setObjectName("notificationSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(subtitle)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("notificationList")
        self.list_widget.itemDoubleClicked.connect(self._open_item)
        root.addWidget(self.list_widget, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        close = GlassButton("Cerrar", variant=GlassButton.SECONDARY)
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        root.addLayout(actions)

        self.setStyleSheet("""
            QLabel#notificationTitle { color: #292631; font-size: 25px; font-weight: 700; }
            QLabel#notificationSubtitle { color: #898391; font-size: 12px; }
            QLabel#notificationCounter {
                color: #6C4AB6; font-size: 12px; font-weight: 700;
                padding: 7px 11px; background: rgba(147,103,207,30);
                border: 1px solid rgba(147,103,207,80); border-radius: 12px;
            }
            QListWidget#notificationList {
                background: rgba(255,255,255,92);
                border: 1px solid rgba(205,190,221,105);
                border-radius: 16px; padding: 8px; color: #4F4858; font-size: 13px;
            }
            QListWidget#notificationList::item { padding: 13px 12px; border-radius: 10px; margin: 2px; }
            QListWidget#notificationList::item:hover { background: rgba(147,103,207,24); }
            QListWidget#notificationList::item:selected { background: rgba(147,103,207,42); color: #4F3970; }
        """)

    def refresh(self):
        self.list_widget.clear()
        notifications = get_notifications(include_closed=True)
        unread = sum(1 for item in notifications if not item.read and not item.closed)
        self.counter.setText(f"{unread} sin leer")
        if not notifications:
            self.list_widget.addItem("No tienes notificaciones.")
            return
        for notification in notifications:
            item = QListWidgetItem(self._format_item(notification))
            item.setData(Qt.ItemDataRole.UserRole, notification.id)
            item.setData(Qt.ItemDataRole.UserRole + 1, notification.destination)
            item.setData(Qt.ItemDataRole.UserRole + 2, notification.destination_id)
            item.setData(Qt.ItemDataRole.UserRole + 3, notification.action)
            if not notification.read:
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            self.list_widget.addItem(item)

    def _open_item(self, item):
        notification_id = item.data(Qt.ItemDataRole.UserRole)
        destination = item.data(Qt.ItemDataRole.UserRole + 1)
        destination_id = item.data(Qt.ItemDataRole.UserRole + 2)
        action = item.data(Qt.ItemDataRole.UserRole + 3)
        if notification_id:
            mark_read(notification_id)
        self.notification_open_requested.emit(
            str(destination or ""),
            {"destination_id": destination_id, "action": action},
        )
        self.refresh()

    @staticmethod
    def _format_item(notification: Notification) -> str:
        try:
            created = datetime.fromisoformat(notification.created_at).strftime("%d/%m/%Y %H:%M")
        except (TypeError, ValueError):
            created = notification.created_at or "—"
        state = "• NUEVA" if not notification.read else ""
        return f"{state}  {notification.title}\n{notification.message}\n{created}"
