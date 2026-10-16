import math
import os
import struct
import tempfile
import wave

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QToolButton,
    QVBoxLayout,
)

from app.models.notification import Notification
from app.services.notification_service import mark_popup_shown, mark_read
from app.ui.components.glass_button import GlassButton




def _play_notification_sound():
    """Genera y reproduce un tono breve tipo cristal, sin depender de archivos externos."""
    try:
        import winsound

        sound_path = os.path.join(
            tempfile.gettempdir(),
            "eshokfix_notification_chime.wav",
        )
        if not os.path.exists(sound_path):
            sample_rate = 44100
            duration = 0.42
            frame_count = int(sample_rate * duration)
            frames = bytearray()
            for index in range(frame_count):
                t = index / sample_rate
                attack = min(1.0, t / 0.012)
                envelope = attack * math.exp(-6.2 * t)
                bell = (
                    0.48 * math.sin(2 * math.pi * 523.25 * t)
                    + 0.30 * math.sin(2 * math.pi * 783.99 * t)
                    + 0.16 * math.sin(2 * math.pi * 261.63 * t)
                )
                sample = int(max(-1.0, min(1.0, bell * envelope)) * 32767)
                frames.extend(struct.pack("<h", sample))

            with wave.open(sound_path, "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(bytes(frames))

        winsound.PlaySound(
            sound_path,
            winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
        )
    except Exception:
        # En plataformas sin winsound, usa el aviso estándar del sistema.
        try:
            from PySide6.QtWidgets import QApplication
            QApplication.beep()
        except Exception:
            pass


class NotificationPopup(QFrame):
    """Toast no modal: aparece con animación, se lee y se retira solo."""

    notification_open_requested = Signal(str, object)
    finished = Signal(int)

    def __init__(self, notification: Notification, parent=None):
        super().__init__(parent)
        self.notification = notification
        self._closing = False
        self._animation = None
        self.setObjectName("notificationToast")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedWidth(390)
        self.setMinimumHeight(148)
        self.setMaximumHeight(230)

        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 15, 16, 14)
        root.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(8)
        marker = QFrame()
        marker.setFixedSize(7, 30)
        marker_color = "#C6284B" if str(notification.priority).upper() in {"HIGH", "CRITICAL"} else "#9368C8"
        marker.setStyleSheet(f"background:{marker_color};border-radius:3px;")
        header.addWidget(marker)

        title = QLabel(notification.title or "Notificación")
        title.setObjectName("toastTitle")
        title.setWordWrap(True)
        header.addWidget(title, 1)

        close = QToolButton()
        close.setText("×")
        close.setFixedSize(28, 28)
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setToolTip("Cerrar aviso")
        close.setStyleSheet(
            "QToolButton { border:none; border-radius:14px; color:#82758F; font-size:19px; background:transparent; }"
            "QToolButton:hover { background:rgba(147,104,200,28); color:#5D3B8B; }"
        )
        close.clicked.connect(self.dismiss)
        header.addWidget(close, 0, Qt.AlignmentFlag.AlignTop)
        root.addLayout(header)

        message = QLabel(notification.message or "")
        message.setObjectName("toastMessage")
        message.setWordWrap(True)
        root.addWidget(message)

        footer = QHBoxLayout()
        hint = QLabel("Guardada en Notificaciones")
        hint.setObjectName("toastHint")
        footer.addWidget(hint, 1)
        open_button = GlassButton("Abrir", variant=GlassButton.PRIMARY)
        open_button.setMinimumHeight(36)
        open_button.setMinimumWidth(82)
        open_button.clicked.connect(self._open_destination)
        footer.addWidget(open_button)
        root.addLayout(footer)

        self.setStyleSheet("""
            QFrame#notificationToast { background:transparent; border:none; }
            QLabel#toastTitle { color:#30263A; font-size:14px; font-weight:800; background:transparent; }
            QLabel#toastMessage { color:#554B61; font-size:12px; background:transparent; }
            QLabel#toastHint { color:#8D8298; font-size:10px; background:transparent; }
        """)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)
        self._duration = 7200 if str(notification.priority).upper() in {"HIGH", "CRITICAL"} else 5600
        self.adjustSize()
        self.resize(self.width(), min(self.maximumHeight(), max(self.minimumHeight(), self.sizeHint().height())))

    def paintEvent(self, event):
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = self.rect().adjusted(1, 1, -2, -2)
        shape = QPainterPath()
        shape.addRoundedRect(rect, 18, 18)

        # GlassUI: cristal translúcido, tinte lila suave, brillo superior y doble borde.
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

    def showEvent(self, event):
        super().showEvent(event)
        if not getattr(self, "_sound_played", False):
            _play_notification_sound()
            self._sound_played = True
        mark_popup_shown(self.notification.id)
        parent = self.parentWidget()
        if parent is None:
            return
        end_x = max(12, parent.width() - self.width() - 20)
        y = 72
        end_rect = QRect(end_x, y, self.width(), self.height())
        start_rect = QRect(parent.width() + 18, y, self.width(), self.height())
        self.setGeometry(start_rect)
        self._opacity.setOpacity(0.0)

        move = QPropertyAnimation(self, b"geometry", self)
        move.setDuration(340)
        move.setStartValue(start_rect)
        move.setEndValue(end_rect)
        move.setEasingCurve(QEasingCurve.Type.OutCubic)
        fade = QPropertyAnimation(self._opacity, b"opacity", self)
        fade.setDuration(300)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        move.start()
        fade.start()
        self._animation = (move, fade)
        self._timer.start(self._duration)

    def _open_destination(self):
        mark_read(self.notification.id)
        self.notification_open_requested.emit(
            self.notification.destination,
            {
                "destination_id": self.notification.destination_id,
                "action": self.notification.action,
                "title": self.notification.title,
                "message": self.notification.message,
            },
        )
        self.dismiss()

    def dismiss(self):
        if self._closing:
            return
        self._closing = True
        self._timer.stop()
        parent = self.parentWidget()
        if parent is None or not self.isVisible():
            self._finish()
            return

        if self._animation:
            for animation in self._animation:
                animation.stop()

        start = QRect(self.geometry())
        end = QRect(parent.width() + 18, start.y(), start.width(), start.height())
        move = QPropertyAnimation(self, b"geometry", self)
        move.setDuration(260)
        move.setStartValue(start)
        move.setEndValue(end)
        move.setEasingCurve(QEasingCurve.Type.InCubic)
        fade = QPropertyAnimation(self._opacity, b"opacity", self)
        fade.setDuration(220)
        fade.setStartValue(self._opacity.opacity())
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.InCubic)
        move.finished.connect(self._finish)
        move.start()
        fade.start()
        self._animation = (move, fade)

    def _finish(self):
        self.hide()
        self.finished.emit(int(self.notification.id or 0))
        self.deleteLater()
