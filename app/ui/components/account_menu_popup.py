from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QToolButton, QVBoxLayout

from app.ui.components.glass_button import GlassButton


class AccountMenuPopup(QFrame):
    """Panel de cuenta GlassUI con la misma entrada y salida que los avisos."""

    manage_users_requested = Signal()
    switch_user_requested = Signal()

    def __init__(self, can_manage_users=True, parent=None):
        super().__init__(parent)
        self._animation = None
        self._closing = False
        self._can_manage_users = can_manage_users
        self.setObjectName("accountMenuPopup")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedWidth(330)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 15, 16, 15)
        root.setSpacing(9)

        header = QHBoxLayout()
        header.setSpacing(8)

        marker = QFrame()
        marker.setFixedSize(7, 30)
        marker.setStyleSheet("background:#9368C8; border-radius:3px;")
        header.addWidget(marker)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title = QLabel("Cuenta")
        title.setStyleSheet(
            "color:#30263A; font-family:'Segoe UI'; font-size:14px;"
            "font-weight:800; background:transparent; border:none;"
        )
        subtitle = QLabel("Accesos y sesión")
        subtitle.setStyleSheet(
            "color:#8D8298; font-family:'Segoe UI'; font-size:10px;"
            "background:transparent; border:none;"
        )
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        close = QToolButton()
        close.setText("×")
        close.setFixedSize(28, 28)
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setToolTip("Cerrar")
        close.setStyleSheet(
            "QToolButton { border:none; border-radius:14px; color:#82758F;"
            "font-size:19px; background:transparent; }"
            "QToolButton:hover { background:rgba(147,104,200,28); color:#5D3B8B; }"
        )
        close.clicked.connect(self.dismiss)
        header.addWidget(close, 0, Qt.AlignmentFlag.AlignTop)
        root.addLayout(header)

        if can_manage_users:
            manage = GlassButton("Administrar usuarios y permisos", variant=GlassButton.SECONDARY)
            manage.setMinimumHeight(40)
            manage.clicked.connect(lambda: self._choose("manage"))
            root.addWidget(manage)

        switch = GlassButton("Cambiar de usuario", variant=GlassButton.PRIMARY)
        switch.setMinimumHeight(40)
        switch.clicked.connect(lambda: self._choose("switch"))
        root.addWidget(switch)

        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())

    def paintEvent(self, event):
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect().adjusted(1, 1, -2, -2)
        shape = QPainterPath()
        shape.addRoundedRect(rect, 18, 18)

        gradient = QLinearGradient(0, rect.top(), 0, rect.bottom())
        gradient.setColorAt(0.0, QColor(255, 255, 255, 226))
        gradient.setColorAt(0.42, QColor(250, 247, 255, 208))
        gradient.setColorAt(1.0, QColor(238, 230, 249, 194))
        painter.fillPath(shape, gradient)

        painter.setPen(QColor(255, 255, 255, 205))
        painter.drawPath(shape)

        inner = QPainterPath()
        inner.addRoundedRect(rect.adjusted(2, 2, -2, -2), 16, 16)
        painter.setPen(QColor(190, 164, 220, 115))
        painter.drawPath(inner)

        shine = QLinearGradient(0, rect.top(), 0, rect.top() + 34)
        shine.setColorAt(0.0, QColor(255, 255, 255, 90))
        shine.setColorAt(1.0, QColor(255, 255, 255, 0))
        painter.fillPath(shape, shine)
        painter.end()

    def show_animated(self, anchor):
        parent = self.parentWidget()
        if parent is None:
            return

        self._closing = False
        self.adjustSize()
        self.setFixedHeight(self.sizeHint().height())

        anchor_bottom = parent.mapFromGlobal(anchor.mapToGlobal(anchor.rect().bottomLeft()))
        x = min(parent.width() - self.width() - 18, max(12, anchor_bottom.x() - self.width() + anchor.width()))
        y = min(parent.height() - self.height() - 12, max(12, anchor_bottom.y() + 8))
        end_rect = QRect(x, y, self.width(), self.height())
        start_rect = QRect(parent.width() + 18, y, self.width(), self.height())

        self.setGeometry(start_rect)
        self.show()
        self.raise_()

        move = QPropertyAnimation(self, b"geometry", self)
        move.setDuration(340)
        move.setStartValue(start_rect)
        move.setEndValue(end_rect)
        move.setEasingCurve(QEasingCurve.Type.OutCubic)
        move.start()
        self._animation = move

    def _choose(self, action):
        if self._closing:
            return
        self._closing = True
        parent = self.parentWidget()
        if parent is None:
            self._emit_action(action)
            self.hide()
            return

        start = QRect(self.geometry())
        end = QRect(parent.width() + 18, start.y(), start.width(), start.height())
        move = QPropertyAnimation(self, b"geometry", self)
        move.setDuration(260)
        move.setStartValue(start)
        move.setEndValue(end)
        move.setEasingCurve(QEasingCurve.Type.InCubic)
        move.finished.connect(lambda: self._finish_action(action))
        move.start()
        self._animation = move

    def dismiss(self):
        if self._closing:
            return
        self._closing = True
        parent = self.parentWidget()
        if parent is None or not self.isVisible():
            self.hide()
            return
        start = QRect(self.geometry())
        end = QRect(parent.width() + 18, start.y(), start.width(), start.height())
        move = QPropertyAnimation(self, b"geometry", self)
        move.setDuration(260)
        move.setStartValue(start)
        move.setEndValue(end)
        move.setEasingCurve(QEasingCurve.Type.InCubic)
        move.finished.connect(self.hide)
        move.start()
        self._animation = move

    def _finish_action(self, action):
        self.hide()
        self._emit_action(action)

    def _emit_action(self, action):
        if action == "manage":
            self.manage_users_requested.emit()
        elif action == "switch":
            self.switch_user_requested.emit()
