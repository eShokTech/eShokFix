from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPropertyAnimation,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QDialog,
    QToolButton,
)


class GlassDialog(QDialog):
    """
    Diálogo Glass base de eShokFix.

    Define únicamente la superficie visual
    y el comportamiento general de una ventana
    flotante.

    La lógica, botones y contenido se agregan
    posteriormente por cada diálogo real.
    """

    def __init__(
        self,
        parent=None,
        title="",
        window_controls=False,
    ):
        super().__init__(parent)

        self._hover_progress = 0.0
        self._title = str(title)
        self._window_controls_enabled = bool(window_controls)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.FramelessWindowHint
        )

        self.setMinimumSize(
            420,
            240,
        )

        self.resize(
            520,
            320,
        )

        self.setMouseTracking(True)

        self.minimize_button = QToolButton(self)
        self.minimize_button.setText("−")
        self.minimize_button.setToolTip("Minimizar")
        self.minimize_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.minimize_button.setFixedSize(30, 26)
        self.minimize_button.clicked.connect(self._minimize_window)

        self.close_button = QToolButton(self)
        self.close_button.setText("×")
        self.close_button.setToolTip("Cerrar")
        self.close_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_button.setFixedSize(30, 26)
        self.close_button.clicked.connect(self.reject)

        title_button_style = """
            QToolButton {
                background: rgba(255,255,255,90);
                color: #6F5B7C;
                border: 1px solid rgba(181,151,211,95);
                border-radius: 10px;
                font-size: 16px;
                font-weight: 700;
            }
            QToolButton:hover {
                background: rgba(218,199,235,150);
                border: 1px solid rgba(174,136,211,150);
            }
            QToolButton:pressed {
                background: rgba(202,178,225,180);
            }
        """
        self.minimize_button.setStyleSheet(title_button_style)
        self.close_button.setStyleSheet(title_button_style)
        if self._window_controls_enabled:
            self._position_window_controls()
        else:
            self.minimize_button.hide()
            self.close_button.hide()

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
            self,
        )

        self._hover_animation.setDuration(
            220
        )

        self._hover_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

    def resizeEvent(self, event):
        if self._window_controls_enabled:
            self._position_window_controls()
            self._raise_window_controls()
        super().resizeEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if self._window_controls_enabled:
            self._position_window_controls()
            self._raise_window_controls()

    def _raise_window_controls(self):
        self.minimize_button.raise_()
        self.close_button.raise_()

    def _position_window_controls(self):
        top = 20
        right = 22
        gap = 6
        self.close_button.move(self.width() - right - self.close_button.width(), top)
        self.minimize_button.move(
            self.width() - right - self.close_button.width() - gap - self.minimize_button.width(),
            top,
        )

    def _minimize_window(self):
        self.showMinimized()

    def getHoverProgress(self):
        return self._hover_progress

    def setHoverProgress(
        self,
        value,
    ):
        self._hover_progress = float(value)

        self.update()

    hoverProgress = Property(
        float,
        getHoverProgress,
        setHoverProgress,
    )

    def enterEvent(
        self,
        event,
    ):
        self._animate_hover(1.0)

        super().enterEvent(event)

    def leaveEvent(
        self,
        event,
    ):
        self._animate_hover(0.0)

        super().leaveEvent(event)

    def _animate_hover(
        self,
        value,
    ):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(
            value
        )

        self._hover_animation.start()

    def paintEvent(
        self,
        event,
    ):
        del event

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect().adjusted(
            10,
            10,
            -10,
            -10,
        )

        radius = 26.0

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        # 3D shadow layers. Avoids QGraphicsDropShadowEffect because
        # GlassUI custom paint surfaces must remain painter-safe.
        for offset, alpha in ((10, 10), (7, 14), (4, 18), (2, 22)):
            shadow_rect = rect.adjusted(0, offset, 0, offset)
            shadow_path = QPainterPath()
            shadow_path.addRoundedRect(shadow_rect, radius, radius)
            painter.fillPath(shadow_path, QColor(55, 38, 72, alpha))

        # Ambient lilac glow
        glow_gradient = QRadialGradient(
            rect.center().x(),
            rect.top() + 24,
            rect.width() * 0.72,
        )

        glow_gradient.setColorAt(
            0.0,
            QColor(
                177,
                137,
                218,
                24,
            ),
        )

        glow_gradient.setColorAt(
            0.55,
            QColor(
                177,
                137,
                218,
                8,
            ),
        )

        glow_gradient.setColorAt(
            1.0,
            QColor(
                177,
                137,
                218,
                0,
            ),
        )

        painter.fillPath(
            path,
            glow_gradient,
        )

        # Main Glass surface
        surface_gradient = QRadialGradient(
            rect.center(),
            rect.width() * 0.9,
        )

        surface_gradient.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                242,
            ),
        )

        surface_gradient.setColorAt(
            0.72,
            QColor(
                250,
                248,
                252,
                236,
            ),
        )

        surface_gradient.setColorAt(
            1.0,
            QColor(
                244,
                240,
                248,
                230,
            ),
        )

        painter.fillPath(
            path,
            surface_gradient,
        )

        # Upper glass reflection
        reflection_rect = rect.adjusted(
            1,
            1,
            -1,
            -int(rect.height() * 0.52),
        )

        reflection_path = QPainterPath()

        reflection_path.addRoundedRect(
            reflection_rect,
            radius - 1,
            radius - 1,
        )

        painter.fillPath(
            reflection_path,
            QColor(
                255,
                255,
                255,
                34,
            ),
        )

        # Hover illumination
        if self._hover_progress > 0.001:

            hover_gradient = QRadialGradient(
                rect.center().x(),
                rect.top() + 20,
                rect.width() * 0.62,
            )

            hover_gradient.setColorAt(
                0.0,
                QColor(
                    196,
                    158,
                    228,
                    int(
                        18
                        * self._hover_progress
                    ),
                ),
            )

            hover_gradient.setColorAt(
                0.65,
                QColor(
                    196,
                    158,
                    228,
                    int(
                        6
                        * self._hover_progress
                    ),
                ),
            )

            hover_gradient.setColorAt(
                1.0,
                QColor(
                    196,
                    158,
                    228,
                    0,
                ),
            )

            painter.fillPath(
                path,
                hover_gradient,
            )

        # Fine border
        painter.setPen(
            QColor(
                181,
                151,
                211,
                145,
            )
        )

        painter.drawPath(
            path
        )

        # Inner edge
        inner_rect = rect.adjusted(
            1,
            1,
            -1,
            -1,
        )

        inner_path = QPainterPath()

        inner_path.addRoundedRect(
            inner_rect,
            radius - 1,
            radius - 1,
        )

        painter.setPen(
            QColor(
                255,
                255,
                255,
                92,
            )
        )

        painter.drawPath(
            inner_path
        )

        painter.end()