from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPropertyAnimation,
    QTimer,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget


class GlassToast(QWidget):
    """
    Toast UIGlass reutilizable de eShokFix.

    Mensajes breves de:
    éxito, información, advertencia y error.

    El indicador del icono pulsa suavemente mientras
    el Toast permanece visible.
    """

    SUCCESS = "success"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"

    def __init__(
        self,
        message="",
        parent=None,
        variant=SUCCESS,
        duration=2800,
    ):
        super().__init__(parent)

        self._message = str(message)
        self._variant = variant
        self._duration = int(duration)

        self._opacity_progress = 0.0
        self._icon_pulse_progress = 0.0

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )

        self.setMouseTracking(True)

        self.setFixedHeight(62)
        self.setMinimumWidth(280)
        self.setMaximumWidth(420)

        # Entrada / salida
        self._animation = QPropertyAnimation(
            self,
            b"opacityProgress",
            self,
        )
        self._animation.setDuration(220)
        self._animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )
        self._animation.finished.connect(
            self._finish_hide
        )

        # Pulso del indicador
        self._icon_pulse_animation = QPropertyAnimation(
            self,
            b"iconPulseProgress",
            self,
        )
        self._icon_pulse_animation.setDuration(520)
        self._icon_pulse_animation.setStartValue(0.0)
        self._icon_pulse_animation.setEndValue(1.0)
        self._icon_pulse_animation.setLoopCount(-1)
        self._icon_pulse_animation.setEasingCurve(
            QEasingCurve.Type.InOutSine
        )

        # Duración total
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(
            self.hideToast
        )

    # ---------------------------------------------------------
    # Opacity
    # ---------------------------------------------------------

    def getOpacityProgress(self):
        return self._opacity_progress

    def setOpacityProgress(self, value):
        self._opacity_progress = float(value)
        self.update()

    opacityProgress = Property(
        float,
        getOpacityProgress,
        setOpacityProgress,
    )

    # ---------------------------------------------------------
    # Icon pulse
    # ---------------------------------------------------------

    def getIconPulseProgress(self):
        return self._icon_pulse_progress

    def setIconPulseProgress(self, value):
        self._icon_pulse_progress = float(value)
        self.update()

    iconPulseProgress = Property(
        float,
        getIconPulseProgress,
        setIconPulseProgress,
    )

    # ---------------------------------------------------------
    # Public API
    # ---------------------------------------------------------

    def showToast(self):
        self._animation.stop()
        self._icon_pulse_animation.stop()
        self._timer.stop()

        self._opacity_progress = 0.0
        self._icon_pulse_progress = 0.0

        self.show()
        self.raise_()

        # Entrada
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.start()

        # Pulso continuo
        self._icon_pulse_animation.setCurrentTime(0)
        self._icon_pulse_animation.start()

        # Duración total
        if self._duration > 0:
            self._timer.start(
                self._duration
            )

    def hideToast(self):
        self._timer.stop()
        self._icon_pulse_animation.stop()
        self._animation.stop()

        self._animation.setStartValue(
            self._opacity_progress
        )
        self._animation.setEndValue(0.0)
        self._animation.start()

    def _finish_hide(self):
        if self._opacity_progress <= 0.001:
            self.hide()

    # ---------------------------------------------------------
    # Semantic colors
    # ---------------------------------------------------------

    def _accent_color(self):
        if self._variant == self.SUCCESS:
            return QColor(74, 170, 112)

        if self._variant == self.WARNING:
            return QColor(214, 156, 64)

        if self._variant == self.ERROR:
            return QColor(205, 92, 108)

        return QColor(139, 88, 199)

    def _icon_character(self):
        if self._variant == self.SUCCESS:
            return "✓"

        if self._variant == self.WARNING:
            return "!"

        if self._variant == self.ERROR:
            return "×"

        return "i"

    # ---------------------------------------------------------
    # Paint
    # ---------------------------------------------------------

    def paintEvent(self, event):
        del event

        if self._opacity_progress <= 0.001:
            return

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        progress = self._opacity_progress
        pulse = self._icon_pulse_progress

        rect = self.rect().adjusted(
            4,
            4,
            -4,
            -4,
        )

        radius = 18.0

        path = QPainterPath()
        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        # -----------------------------------------------------
        # Ambient UIGlass halo
        # -----------------------------------------------------

        ambient = QRadialGradient(
            rect.center(),
            rect.width() * 0.72,
        )

        ambient.setColorAt(
            0.0,
            QColor(
                190,
                153,
                224,
                int(18 * progress),
            ),
        )

        ambient.setColorAt(
            0.65,
            QColor(
                190,
                153,
                224,
                int(6 * progress),
            ),
        )

        ambient.setColorAt(
            1.0,
            QColor(
                190,
                153,
                224,
                0,
            ),
        )

        painter.fillPath(
            path,
            ambient,
        )

        # -----------------------------------------------------
        # Main Glass surface
        # -----------------------------------------------------

        surface = QRadialGradient(
            rect.center(),
            rect.width() * 0.9,
        )

        surface.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                int(244 * progress),
            ),
        )

        surface.setColorAt(
            0.72,
            QColor(
                250,
                248,
                252,
                int(238 * progress),
            ),
        )

        surface.setColorAt(
            1.0,
            QColor(
                244,
                240,
                248,
                int(232 * progress),
            ),
        )

        painter.fillPath(
            path,
            surface,
        )

        # -----------------------------------------------------
        # Upper Glass reflection
        # -----------------------------------------------------

        reflection_rect = rect.adjusted(
            1,
            1,
            -1,
            -int(rect.height() * 0.48),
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
                int(38 * progress),
            ),
        )

        # -----------------------------------------------------
        # Icon indicator
        # -----------------------------------------------------

        accent = self._accent_color()

        indicator_rect = rect.adjusted(
            12,
            14,
            -(rect.width() - 34),
            -14,
        )

        # Pulso suave:
        #
        # 0.0 -> color normal
        # 0.5 -> iluminación máxima
        # 1.0 -> color normal
        #
        # La curva hace que el cambio sea suave.
        pulse_strength = (
            0.5
            - 0.5
            * __import__("math").cos(
                pulse * 3.141592653589793 * 2.0
            )
        )

        # Mezcla hacia blanco durante el pulso.
        #
        # 0%   = color original
        # 40%  = tono claramente más luminoso
        #
        # Esto hace visible el pulso sin perder
        # la identidad del color semántico.
        highlight_strength = (
            0.40 * pulse_strength
        )

        indicator_color = QColor(
            int(
                accent.red()
                + (
                    255 - accent.red()
                )
                * highlight_strength
            ),
            int(
                accent.green()
                + (
                    255 - accent.green()
                )
                * highlight_strength
            ),
            int(
                accent.blue()
                + (
                    255 - accent.blue()
                )
                * highlight_strength
            ),
            int(220 * progress),
        )

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            indicator_color
        )

        painter.drawRoundedRect(
            indicator_rect,
            8,
            8,
        )

        # -----------------------------------------------------
        # Soft colored glow
        # -----------------------------------------------------

        if pulse_strength > 0.01:
            glow_rect = indicator_rect.adjusted(
                -3,
                -3,
                3,
                3,
            )

            glow_path = QPainterPath()
            glow_path.addRoundedRect(
                glow_rect,
                10,
                10,
            )

            painter.setPen(
                QColor(
                    accent.red(),
                    accent.green(),
                    accent.blue(),
                    int(
                        42
                        * pulse_strength
                        * progress
                    ),
                )
            )

            painter.setBrush(
                Qt.BrushStyle.NoBrush
            )

            painter.drawPath(
                glow_path
            )

        # -----------------------------------------------------
        # Icon
        # -----------------------------------------------------

        icon_rect = rect.adjusted(
            12,
            0,
            -(rect.width() - 34),
            0,
        )

        painter.setPen(
            QColor(
                255,
                255,
                255,
                int(245 * progress),
            )
        )

        font = painter.font()
        font.setPixelSize(13)
        font.setBold(True)
        painter.setFont(font)

        painter.drawText(
            icon_rect,
            Qt.AlignmentFlag.AlignCenter,
            self._icon_character(),
        )

        # -----------------------------------------------------
        # Message
        # -----------------------------------------------------

        text_rect = rect.adjusted(
            48,
            0,
            -16,
            0,
        )

        painter.setPen(
            QColor(
                55,
                47,
                61,
                int(225 * progress),
            )
        )

        font = painter.font()
        font.setPixelSize(12)
        font.setBold(False)
        painter.setFont(font)

        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignVCenter
            | Qt.AlignmentFlag.AlignLeft,
            self._message,
        )

        # -----------------------------------------------------
        # Fine border
        # -----------------------------------------------------

        painter.setBrush(
            Qt.BrushStyle.NoBrush
        )

        painter.setPen(
            QColor(
                210,
                198,
                220,
                int(165 * progress),
            )
        )

        painter.drawPath(
            path
        )

        # -----------------------------------------------------
        # Inner Glass edge
        # -----------------------------------------------------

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
                int(80 * progress),
            )
        )

        painter.drawPath(
            inner_path
        )

        painter.end()