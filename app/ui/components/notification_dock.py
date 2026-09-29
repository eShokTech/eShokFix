from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRect, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import QGraphicsOpacityEffect, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QToolButton, QVBoxLayout

from app.models.notification import Notification
from app.services.notification_service import get_notifications, mark_read
from app.ui.components.glass_card import GlassCard


class NotificationDock(GlassCard):
    notification_open_requested = Signal(str, object)
    closed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent, radius=24, shadow=True, tint="soft")
        self.setObjectName("notificationDock")
        self.setFixedSize(500, 400)
        self._pointer_x = 438
        self._anchor_rect = QRect()
        self._animation = None
        self._opacity_effect = QGraphicsOpacityEffect(self)
        self._opacity_effect.setOpacity(1.0)
        self.setGraphicsEffect(self._opacity_effect)
        self.setStyleSheet("""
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

    def set_pointer_x(self, x):
        self._pointer_x = max(24, min(self.width() - 24, int(x)))
        self.update()

    def set_anchor_rect(self, rect):
        self._anchor_rect = QRect(rect)

    def open_animated(self, target_rect, anchor_rect):
        self.set_anchor_rect(anchor_rect)
        self.raise_()
        self._opacity_effect.setOpacity(0.0)

        # El panel NO viaja horizontalmente. Nace justo debajo de la
        # campana con todo su ancho y se despliega verticalmente hacia abajo.
        anchor_x = anchor_rect.center().x()
        anchor_bottom = anchor_rect.bottom()
        start_width = target_rect.width()
        start_height = 4
        start_x = target_rect.x()
        start_y = anchor_bottom - 1
        start_rect = QRect(start_x, start_y, start_width, start_height)

        self.set_geometry_from_reveal(0.0, target_rect, anchor_x, anchor_bottom)
        self.show()
        self.raise_()

        animation = QVariantAnimation(self)
        animation.setDuration(300)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        def update_geometry(value):
            progress = float(value)
            self.set_geometry_from_reveal(
                progress,
                target_rect,
                anchor_x,
                anchor_bottom,
            )

        animation.valueChanged.connect(update_geometry)

        opacity = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        opacity.setDuration(180)
        opacity.setStartValue(0.0)
        opacity.setEndValue(1.0)
        opacity.setEasingCurve(QEasingCurve.Type.OutCubic)

        animation.start()
        opacity.start()
        self._animation = (animation, opacity)

    def set_geometry_from_reveal(self, progress, target_rect, anchor_x, anchor_bottom):
        width = target_rect.width()
        height = max(4, round(4 + (target_rect.height() - 4) * progress))
        x = target_rect.x()
        y = round(anchor_bottom - 1)
        self.setGeometry(QRect(x, y, width, height))
        self._pointer_x = max(24, min(width - 24, anchor_x - x))
        self.update()

    def close_dock(self):
        if self._animation:
            for animation in self._animation:
                animation.stop()

        if self._anchor_rect.isNull():
            self.hide()
            self.closed.emit()
            return

        current = self.geometry()
        target_rect = QRect(
            current.x(),
            self._anchor_rect.bottom() - 1,
            current.width(),
            4,
        )

        animation = QVariantAnimation(self)
        animation.setDuration(190)
        animation.setStartValue(1.0)
        animation.setEndValue(0.0)
        animation.setEasingCurve(QEasingCurve.Type.InCubic)

        def update_close(value):
            progress = float(value)
            height = max(4, round(4 + (current.height() - 4) * progress))
            self.setGeometry(
                QRect(
                    current.x(),
                    current.y(),
                    current.width(),
                    height,
                )
            )

        animation.valueChanged.connect(update_close)

        opacity = QPropertyAnimation(self._opacity_effect, b"opacity", self)
        opacity.setDuration(130)
        opacity.setStartValue(self._opacity_effect.opacity())
        opacity.setEndValue(0.0)
        opacity.setEasingCurve(QEasingCurve.Type.InCubic)

        def finish():
            self.hide()
            self._opacity_effect.setOpacity(1.0)
            self._animation = None
            self.closed.emit()

        animation.finished.connect(finish)
        animation.start()
        opacity.start()
        self._animation = (animation, opacity)

    def paintEvent(self, event):
        super().paintEvent(event)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        x = float(self._pointer_x)
        path = QPainterPath()
        path.moveTo(x - 15, 6)
        path.lineTo(x, -2)
        path.lineTo(x + 15, 6)
        path.closeSubpath()

        painter.fillPath(path, QColor(255, 255, 255, 224))
        painter.setPen(QColor(178, 145, 213, 105))
        painter.drawPath(path)
        painter.end()

    @staticmethod
    def _format_item(notification: Notification) -> str:
        created = notification.created_at or "—"
        state = "• NUEVA  " if not notification.read else ""
        return f"{state}{notification.title}\n{notification.message}\n{created}"
