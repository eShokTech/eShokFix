from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRect, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget

from app.ui.components.glass_button import GlassButton


class AccountMenuPopup(QFrame):
    """Panel de cuenta con la misma tarjeta flotante y animación del dock."""

    manage_users_requested = Signal()
    switch_user_requested = Signal()
    closed = Signal()

    def __init__(self, can_manage_users=True, parent=None):
        super().__init__(parent)
        self._animation = None
        self._anchor_rect = QRect()
        self._closing = False
        self._can_manage_users = can_manage_users
        self.setObjectName("accountMenuPopup")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedWidth(365)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 24, 16, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(0)
        left_balance = QWidget()
        left_balance.setFixedWidth(32)
        header.addWidget(left_balance)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title = QLabel("Cuenta")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color:#292532; font-size:18px; font-weight:700; background:transparent;")
        subtitle = QLabel("Administra el acceso a eShokFix")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color:#958E9F; font-size:10px; background:transparent;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        close = QToolButton()
        close.setText("×")
        close.setFixedSize(32, 32)
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setToolTip("Cerrar")
        close.setStyleSheet(
            "QToolButton { background:transparent; border:none; color:#7B7185;"
            "font-size:18px; border-radius:14px; }"
            "QToolButton:hover { background:rgba(147,103,207,28); color:#633FA0; }"
        )
        close.clicked.connect(self.dismiss)
        header.addWidget(close)
        root.addLayout(header)

        if can_manage_users:
            manage = GlassButton("Administrar usuarios y permisos", variant=GlassButton.SECONDARY)
            manage.setMinimumHeight(42)
            manage.clicked.connect(lambda: self._choose("manage"))
            root.addWidget(manage)

        switch = GlassButton("Cambiar de usuario", variant=GlassButton.PRIMARY)
        switch.setMinimumHeight(42)
        switch.clicked.connect(lambda: self._choose("switch"))
        root.addWidget(switch)

        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())

    def paintEvent(self, event):
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        body = QRect(3, 10, self.width() - 6, self.height() - 14)
        anchor = int(getattr(self, "_pointer_x", self.x() + self.width() / 2) - self.x())
        anchor = max(30, min(self.width() - 30, anchor))

        shape = QPainterPath()
        shape.addRoundedRect(body, 24, 24)
        tip = QPainterPath()
        tip.moveTo(anchor - 15, 12)
        tip.lineTo(anchor, 0)
        tip.lineTo(anchor + 15, 12)
        tip.closeSubpath()
        shape = shape.united(tip)

        painter.fillPath(shape.translated(0, 5), QColor(69, 47, 92, 13))
        painter.fillPath(shape.translated(0, 2), QColor(69, 47, 92, 10))

        gradient = QLinearGradient(0, body.top(), 0, body.bottom())
        gradient.setColorAt(0.0, QColor(255, 255, 255, 224))
        gradient.setColorAt(0.5, QColor(252, 250, 254, 215))
        gradient.setColorAt(1.0, QColor(246, 242, 250, 202))
        painter.fillPath(shape, gradient)

        painter.setPen(QColor(178, 145, 213, 105))
        painter.drawPath(shape)
        painter.end()

    def show_animated(self, anchor):
        parent = self.parentWidget()
        if parent is None:
            return

        self._closing = False
        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())

        anchor_top_left = anchor.mapTo(parent, anchor.rect().topLeft())
        anchor_rect = QRect(anchor_top_left, anchor.size())
        self._anchor_rect = QRect(anchor_rect)
        self._pointer_x = anchor_rect.center().x()

        margin = 12
        available_width = max(1, parent.width() - margin * 2)
        width = min(self.width(), available_width)
        self.setFixedWidth(width)
        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())

        x = anchor_rect.right() - width + 8
        x = max(margin, min(x, parent.width() - width - margin))
        y = min(parent.height() - self.height() - margin, anchor_rect.bottom() + 2)
        y = max(margin, y)

        end_rect = QRect(x, y, width, self.height())
        start_rect = QRect(x, anchor_rect.bottom() - 2, width, 4)
        self.setGeometry(start_rect)
        self.show()
        self.raise_()

        animation = QPropertyAnimation(self, b"geometry", self)
        animation.setDuration(360)
        animation.setStartValue(start_rect)
        animation.setEndValue(end_rect)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.finished.connect(lambda: self.setGeometry(end_rect))
        animation.start()
        self._animation = animation

    def _choose(self, action):
        if self._closing:
            return
        self._closing = True
        self._close_animation(lambda: self._emit_action(action))

    def dismiss(self):
        if self._closing:
            return
        self._closing = True
        self._close_animation(self.closed.emit)

    def _close_animation(self, callback):
        parent = self.parentWidget()
        if parent is None or not self.isVisible() or self._anchor_rect.isNull():
            self.hide()
            callback()
            return

        if self._animation:
            self._animation.stop()

        current = self.geometry()
        end_rect = QRect(
            current.x(),
            self._anchor_rect.bottom() - 2,
            current.width(),
            4,
        )
        animation = QPropertyAnimation(self, b"geometry", self)
        animation.setDuration(220)
        animation.setStartValue(current)
        animation.setEndValue(end_rect)
        animation.setEasingCurve(QEasingCurve.Type.InCubic)

        def finish():
            self.hide()
            self._animation = None
            callback()

        animation.finished.connect(finish)
        animation.start()
        self._animation = animation

    def _emit_action(self, action):
        if action == "manage":
            self.manage_users_requested.emit()
        elif action == "switch":
            self.switch_user_requested.emit()
