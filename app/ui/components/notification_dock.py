from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QSizePolicy,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtWidgets import QMessageBox

from app.models.notification import Notification
from app.services.notification_service import delete_notification, get_notifications, get_unread_count, mark_read
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_message_box import GlassMessageBox


class SwipeNotificationRow(QWidget):
    open_requested = Signal(object)
    read_requested = Signal(object)
    delete_requested = Signal(object)

    def __init__(self, notification, parent=None):
        super().__init__(parent)
        self.notification = notification
        # La altura debe crecer con el texto. Un alto fijo cortaba el mensaje
        # y hacía parecer que dos notificaciones se montaban una sobre otra.
        self.setMinimumHeight(92)
        row_policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        row_policy.setHeightForWidth(True)
        self.setSizePolicy(row_policy)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            "background: rgba(255,255,255,176); border: 1px solid rgba(205,190,221,125);"
            "border-radius: 14px;"
        )

        self._press_x = None
        self._dragging = False
        self._revealed = False
        self._max_reveal = 86
        self._hover_animation = None

        self.delete_button = QPushButton("Borrar")
        self.delete_button.setFixedWidth(self._max_reveal)
        self.delete_button.setStyleSheet(
            "QPushButton { background: rgba(198,75,112,225); color: white; border: none;"
            "border-radius: 12px; font-weight: 700; }"
            "QPushButton:hover { background: rgba(177,55,96,245); }"
        )
        self.delete_button.clicked.connect(self._confirm_delete)

        self.content = QWidget(self)
        self.content.setGeometry(0, 0, self.width(), self.height())
        # El contenido es visual. Los gestos de arrastre los recibe la fila.
        self.content.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._normal_content_style = (
            "background: rgba(255,255,255,205); border: 1px solid rgba(255,255,255,185);"
            "border-radius: 13px;"
        )
        self._hover_content_style = (
            "background: rgba(229,213,246,238); border: 1px solid rgba(190,158,224,220);"
            "border-radius: 13px;"
        )
        self.content.setStyleSheet(self._normal_content_style)
        layout = QVBoxLayout(self.content)
        layout.setContentsMargins(13, 9, 13, 9)
        layout.setSpacing(4)

        title = QLabel(self._title_text())
        self._title_label = title
        title.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        title.setWordWrap(True)
        title.setStyleSheet(
            "color: #40384A; font-size: 12px; font-weight: 750; background: transparent; border: none;"
        )
        layout.addWidget(title)

        message = QLabel(notification.message)
        self._message_label = message
        message.setFont(QFont("Segoe UI", 10))
        message.setWordWrap(True)
        message.setStyleSheet(
            "color: #6F6878; font-size: 10px; background: transparent; border: none;"
        )
        layout.addWidget(message)

        created = QLabel(notification.created_at or "—")
        self._created_label = created
        created.setFont(QFont("Segoe UI", 9))
        created.setStyleSheet(
            "color: #A198AA; font-size: 9px; background: transparent; border: none;"
        )
        layout.addWidget(created)

        self._unread_label = None
        if not notification.read:
            unread = QLabel("NUEVA")
            self._unread_label = unread
            unread.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            unread.setStyleSheet(
                "color: #7D4BB2; font-size: 8px; font-weight: 800; background: transparent; border: none;"
            )
            layout.addWidget(unread)

    def _title_text(self):
        return ("• " if not self.notification.read else "") + self.notification.title

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self.height_for_width(width)

    def height_for_width(self, width):
        """Calcula el alto real según las líneas envueltas, sin recortar texto."""
        text_width = max(180, width - 30)

        def text_height(label):
            metrics = QFontMetrics(label.font())
            rect = metrics.boundingRect(
                QRect(0, 0, text_width, 2000),
                Qt.TextFlag.TextWordWrap,
                label.text(),
            )
            return max(metrics.height(), rect.height())

        total = 18  # márgenes verticales del contenido
        total += text_height(self._title_label)
        total += text_height(self._message_label)
        total += text_height(self._created_label)
        if self._unread_label is not None:
            total += text_height(self._unread_label)
        total += 4 * max(0, self.content.layout().count() - 1)
        return total + 8

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not self._revealed:
            self.content.setGeometry(0, 0, self.width(), self.height())

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_x = event.position().x()
            self._dragging = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._press_x is None:
            return
        dx = event.position().x() - self._press_x
        if dx < -8:
            self._dragging = True
            offset = max(-self._max_reveal, min(0, dx))
            self.content.move(int(offset), 0)
            self.delete_button.setGeometry(
                self.width() - self._max_reveal,
                5,
                self._max_reveal - 10,
                self.height() - 10,
            )
            self.delete_button.show()
            self.update()

    def mouseReleaseEvent(self, event):
        if self._press_x is None:
            return
        dx = event.position().x() - self._press_x
        if self._dragging:
            if dx <= -42:
                self._reveal()
            else:
                self._hide_delete()
            self._press_x = None
            return
        self._press_x = None
        if event.button() == Qt.MouseButton.LeftButton and not self._dragging:
            if not self.notification.read:
                self._set_read_state()
                self.read_requested.emit(self.notification)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not self._dragging:
            self._set_read_state()
            self.open_requested.emit(self.notification)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def _set_read_state(self):
        if self.notification.read:
            return
        self.notification.read = True
        self._title_label.setText(self.notification.title)
        if self._unread_label is not None:
            self.content.layout().removeWidget(self._unread_label)
            self._unread_label.deleteLater()
            self._unread_label = None
        self.updateGeometry()

    def enterEvent(self, event):
        super().enterEvent(event)
        self.content.setStyleSheet(self._hover_content_style)

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.content.setStyleSheet(self._normal_content_style)

    def _reveal(self):
        self._revealed = True
        self._animate_content(self.width() - self._max_reveal)

    def _hide_delete(self):
        self._revealed = False
        self._animate_content(0)

    def _animate_content(self, x):
        animation = QPropertyAnimation(self.content, b"pos", self)
        animation.setDuration(180)
        animation.setStartValue(self.content.pos())
        animation.setEndValue(self.content.pos().__class__(x, 0))
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.finished.connect(
            lambda: self.delete_button.setGeometry(
                self.width() - self._max_reveal,
                5,
                self._max_reveal - 10,
                self.height() - 10,
            )
        )
        animation.start()
        self._animation = animation

    def _confirm_delete(self):
        result = GlassMessageBox.question(
            self,
            "Eliminar notificación",
            "¿Estás seguro de que quieres eliminar esta notificación?",
            QMessageBox.Yes | QMessageBox.No,
            defaultButton=QMessageBox.No,
        )
        if result == QMessageBox.Yes:
            self.delete_requested.emit(self.notification)


class NotificationDock(GlassCard):
    notification_open_requested = Signal(str, object)
    unread_count_changed = Signal(int)
    closed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent, radius=24, shadow=True, tint="soft")
        self.setObjectName("notificationDock")
        # El tamaño definitivo se adapta al espacio real disponible en la ventana.
        self.setFixedSize(365, 520)
        self._anchor_rect = QRect()
        self._animation = None
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 24, 16, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(0)

        # Reserva a la izquierda el mismo ancho que ocupa el botón de cierre
        # a la derecha, para centrar el título respecto al panel completo.
        left_balance = QWidget()
        left_balance.setFixedWidth(32)
        header.addWidget(left_balance)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        title = QLabel("Notificaciones")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color:#292532; font-size:18px; font-weight:700;")
        subtitle = QLabel("Tus últimos avisos del taller")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color:#958E9F; font-size:10px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        close = QToolButton()
        close.setText("×")
        close.setFixedSize(32, 32)
        close.setStyleSheet(
            "QToolButton { background: transparent; border:none; color:#7B7185;"
            "font-size:18px; border-radius:14px; }"
            "QToolButton:hover { background:rgba(147,103,207,28); color:#633FA0; }"
        )
        close.clicked.connect(self.close_dock)
        header.addWidget(close)
        root.addLayout(header)

        self.list_scroll = QScrollArea()
        self.list_scroll.setObjectName("dockScroll")
        self.list_scroll.setWidgetResizable(True)
        self.list_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.list_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.list_scroll.setStyleSheet(
            "QScrollArea#dockScroll { background:transparent; border:none; }"
            "QScrollArea#dockScroll QWidget#dockRows { background:transparent; }"
            "QScrollBar:vertical { background:transparent; width:7px; margin:4px 0; }"
            "QScrollBar::handle:vertical { background:rgba(143,105,184,105); border-radius:3px; min-height:35px; }"
            "QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0px; }"
            "QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background:transparent; }"
        )
        self.rows_widget = QWidget()
        self.rows_widget.setObjectName("dockRows")
        self.rows_layout = QVBoxLayout(self.rows_widget)
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(7)
        self.rows_layout.addStretch(1)
        self.list_scroll.setWidget(self.rows_widget)
        root.addWidget(self.list_scroll, 1)

        hint = QLabel("Desliza una notificación a la izquierda para eliminarla")
        hint.setStyleSheet("color:#9A92A2; font-size:9px;")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(hint)

    def refresh(self):
        while self.rows_layout.count():
            item = self.rows_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        notifications = get_notifications(include_closed=False)
        if not notifications:
            empty = QLabel("No tienes notificaciones.")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setFont(QFont("Segoe UI", 10))
            empty.setStyleSheet("color:#81778D; background:transparent;")
            self.rows_layout.addStretch(1)
            self.rows_layout.addWidget(empty, 0, Qt.AlignmentFlag.AlignHCenter)
            self.rows_layout.addStretch(1)
            return

        # El scroll area calcula su ancho después de colocar el panel en pantalla.
        # Cada fila usa un layout con márgenes simétricos, no el ancho de QListWidget.
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        for notification in notifications:
            row = SwipeNotificationRow(notification)
            row.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Minimum,
            )
            row_container = QWidget()
            row_container.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Minimum,
            )
            row_layout = QHBoxLayout(row_container)
            row_layout.setContentsMargins(12, 0, 12, 0)
            row_layout.setSpacing(0)
            row_layout.addWidget(row, 1)
            row_container.setMinimumHeight(92)
            self.rows_layout.addWidget(row_container, 0)
            row.open_requested.connect(self._open_row)
            row.read_requested.connect(self._mark_row_read)
            row.delete_requested.connect(self._delete_row)
        self.rows_layout.addStretch(1)

    def _mark_row_read(self, notification):
        mark_read(notification.id)
        self.unread_count_changed.emit(get_unread_count())

    def _open_row(self, notification):
        mark_read(notification.id)
        notification.read = True
        self.unread_count_changed.emit(get_unread_count())
        self.notification_open_requested.emit(
            str(notification.destination or ""),
            {
                "destination_id": notification.destination_id,
                "action": notification.action,
                "title": notification.title,
                "message": notification.message,
            },
        )

    def _delete_row(self, notification):
        delete_notification(notification.id)
        self.refresh()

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

        if self._shadow:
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

    def set_anchor_rect(self, rect):
        self._anchor_rect = QRect(rect)

    def set_pointer_x(self, x):
        # Compatibilidad con main.py: el dock actual centra su despliegue
        # respecto a la campana, por lo que solo conservamos la referencia.
        self._pointer_x = int(x)
        self.update()

    def open_animated(self, target_rect, anchor_rect):
        self.set_anchor_rect(anchor_rect)
        self.raise_()

        anchor_bottom = anchor_rect.bottom()

        # Respetamos la posición ya calculada según los límites de la ventana.
        # La animación conserva esa X, en lugar de recentrar el panel sobre la
        # campana y desplazarlo fuera del espacio que se acaba de medir.
        target_x = target_rect.x()
        start_rect = QRect(
            target_x,
            anchor_bottom - 2,
            target_rect.width(),
            4,
        )
        end_rect = QRect(
            target_x,
            target_rect.y(),
            target_rect.width(),
            target_rect.height(),
        )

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

    def close_dock(self):
        if self._animation:
            self._animation.stop()

        if self._anchor_rect.isNull():
            self.hide()
            self.closed.emit()
            return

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
            self.closed.emit()

        animation.finished.connect(finish)
        animation.start()
        self._animation = animation
