from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QToolButton, QVBoxLayout

from app.models.notification import Notification
from app.services.notification_service import get_notifications, mark_read


class NotificationDock(QFrame):
    notification_open_requested = Signal(str, object)
    closed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("notificationDock")
        self.setFixedWidth(430)
        self.setMinimumHeight(420)
        self.setMaximumHeight(620)
        self.setStyleSheet("""
            QFrame#notificationDock {
                background: rgba(255,255,255,232);
                border: 1px solid rgba(181,157,211,145);
                border-radius: 24px;
            }
            QLabel#dockTitle {
                color: #292532;
                font-size: 18px;
                font-weight: 700;
            }
            QLabel#dockSubtitle {
                color: #958E9F;
                font-size: 11px;
            }
            QToolButton#dockClose {
                background: transparent;
                border: none;
                color: #7B7185;
                font-size: 18px;
                border-radius: 14px;
            }
            QToolButton#dockClose:hover {
                background: rgba(147,103,207,28);
                color: #633FA0;
            }
            QListWidget#dockList {
                background: rgba(249,247,251,185);
                border: 1px solid rgba(205,190,221,100);
                border-radius: 16px;
                padding: 7px;
                color: #4F4858;
                font-size: 12px;
            }
            QListWidget#dockList::item {
                padding: 12px 10px;
                border-radius: 11px;
                margin: 2px;
            }
            QListWidget#dockList::item:hover {
                background: rgba(147,103,207,22);
            }
            QListWidget#dockList::item:selected {
                background: rgba(147,103,207,40);
                color: #4F3970;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 18)
        root.setSpacing(10)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title = QLabel("Notificaciones")
        title.setObjectName("dockTitle")
        subtitle = QLabel("Avisos recientes del taller")
        subtitle.setObjectName("dockSubtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        close = QToolButton()
        close.setObjectName("dockClose")
        close.setText("×")
        close.setFixedSize(32, 32)
        close.clicked.connect(self.close_dock)
        header.addWidget(close)
        root.addLayout(header)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("dockList")
        self.list_widget.itemDoubleClicked.connect(self._open_item)
        root.addWidget(self.list_widget, 1)

        hint = QLabel("Doble clic para abrir el destino")
        hint.setObjectName("dockSubtitle")
        root.addWidget(hint)

    def refresh(self):
        self.list_widget.clear()
        notifications = get_notifications(include_closed=True)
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
        if notification_id:
            mark_read(notification_id)
        self.notification_open_requested.emit(
            str(item.data(Qt.ItemDataRole.UserRole + 1) or ""),
            {
                "destination_id": item.data(Qt.ItemDataRole.UserRole + 2),
                "action": item.data(Qt.ItemDataRole.UserRole + 3),
            },
        )
        self.refresh()

    def close_dock(self):
        self.hide()
        self.closed.emit()

    @staticmethod
    def _format_item(notification: Notification) -> str:
        created = notification.created_at or "—"
        state = "• NUEVA  " if not notification.read else ""
        return f"{state}{notification.title}\n{notification.message}\n{created}"
