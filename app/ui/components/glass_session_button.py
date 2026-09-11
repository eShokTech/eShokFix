from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    Property,
    QPropertyAnimation,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QLinearGradient,
    QRadialGradient,
)
from PySide6.QtWidgets import QPushButton


class GlassSessionButton(QPushButton):
    """
    Glass Session control for eShokFix.

    Visual only.
    No session logic is implemented here.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFixedSize(40, 40)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WA_TranslucentBackground)

        self._hover = 0.0
        self._press = 0.0
        self._glow = 0.0
        self._mouse_pos = QPointF(20, 20)

        self._hover_anim = QPropertyAnimation(self, b"hover")
        self._hover_anim.setDuration(180)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)

        self._press_anim = QPropertyAnimation(self, b"press")
        self._press_anim.setDuration(120)
        self._press_anim.setEasingCurve(QEasingCurve.OutCubic)

        self._glow_anim = QPropertyAnimation(self, b"glow")
        self._glow_anim.setDuration(240)
        self._glow_anim.setEasingCurve(QEasingCurve.OutCubic)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    def _get_hover(self):
        return self._hover

    def _set_hover(self, value):
        self._hover = value
        self.update()

    hover = Property(float, _get_hover, _set_hover)

    def _get_press(self):
        return self._press

    def _set_press(self, value):
        self._press = value
        self.update()

    press = Property(float, _get_press, _set_press)

    def _get_glow(self):
        return self._glow

    def _set_glow(self, value):
        self._glow = value
        self.update()

    glow = Property(float, _get_glow, _set_glow)

    # ------------------------------------------------------------------
    # Interaction
    # ------------------------------------------------------------------

    def enterEvent(self, event):
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()

        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()

        self._mouse_pos = QPointF(20, 20)

        super().leaveEvent(event)

    def mouseMoveEvent(self, event):
        self._mouse_pos = QPointF(event.position())
        self.update()

        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._press_anim.stop()
            self._press_anim.setStartValue(self._press)
            self._press_anim.setEndValue(1.0)
            self._press_anim.start()

            self._glow_anim.stop()
            self._glow_anim.setStartValue(0.0)
            self._glow_anim.setEndValue(1.0)
            self._glow_anim.start()

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._press_anim.stop()
            self._press_anim.setStartValue(self._press)
            self._press_anim.setEndValue(0.0)
            self._press_anim.start()

        super().mouseReleaseEvent(event)

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect().adjusted(3, 3, -3, -3)

        # Subtle physical compression on click.
        press_offset = self._press * 1.1

        painter.translate(0, press_offset)

        path = QPainterPath()
        path.addRoundedRect(rect, 12, 12)

        # --------------------------------------------------------------
        # Ambient shadow / depth
        # --------------------------------------------------------------

        shadow_color = QColor(82, 56, 105, int(22 + 22 * self._hover))

        shadow_path = QPainterPath()
        shadow_path.addRoundedRect(
            rect.adjusted(0, 2, 0, 3),
            12,
            12,
        )

        painter.fillPath(shadow_path, shadow_color)

        # --------------------------------------------------------------
        # Glass surface
        # --------------------------------------------------------------

        gradient = QLinearGradient(
            rect.topLeft(),
            rect.bottomLeft(),
        )

        gradient.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                int(205 + 25 * self._hover),
            ),
        )

        gradient.setColorAt(
            0.45,
            QColor(
                248,
                244,
                252,
                int(198 + 28 * self._hover),
            ),
        )

        gradient.setColorAt(
            1.0,
            QColor(
                231,
                222,
                241,
                int(185 + 35 * self._hover),
            ),
        )

        painter.fillPath(path, gradient)

        # --------------------------------------------------------------
        # Purple refraction
        # --------------------------------------------------------------

        center = QPointF(
            rect.center().x(),
            rect.center().y(),
        )

        refraction = QRadialGradient(
            center,
            rect.width() * 0.75,
        )

        refraction.setColorAt(
            0.0,
            QColor(
                164,
                116,
                219,
                int(18 + 22 * self._hover),
            ),
        )

        refraction.setColorAt(
            0.65,
            QColor(
                139,
                88,
                199,
                int(8 + 10 * self._hover),
            ),
        )

        refraction.setColorAt(
            1.0,
            QColor(112, 66, 168, 0),
        )

        painter.fillPath(path, refraction)

        # --------------------------------------------------------------
        # Pointer-following illumination
        # --------------------------------------------------------------

        if self._hover > 0:
            pointer = QRadialGradient(
                self._mouse_pos,
                18 + 8 * self._hover,
            )

            pointer.setColorAt(
                0.0,
                QColor(
                    255,
                    255,
                    255,
                    int(42 * self._hover),
                ),
            )

            pointer.setColorAt(
                0.45,
                QColor(
                    255,
                    255,
                    255,
                    int(18 * self._hover),
                ),
            )

            pointer.setColorAt(
                1.0,
                QColor(255, 255, 255, 0),
            )

            painter.fillPath(path, pointer)

        # --------------------------------------------------------------
        # CLICK illumination
        # --------------------------------------------------------------

        if self._glow > 0:
            click_center = QPointF(
                rect.center().x(),
                rect.center().y(),
            )

            click_glow = QRadialGradient(
                click_center,
                rect.width() * 0.72,
            )

            click_glow.setColorAt(
                0.0,
                QColor(
                    255,
                    255,
                    255,
                    int(115 * self._glow),
                ),
            )

            click_glow.setColorAt(
                0.42,
                QColor(
                    214,
                    190,
                    235,
                    int(58 * self._glow),
                ),
            )

            click_glow.setColorAt(
                1.0,
                QColor(164, 116, 219, 0),
            )

            painter.fillPath(path, click_glow)

        # --------------------------------------------------------------
        # Upper glass reflection
        # --------------------------------------------------------------

        reflection = QLinearGradient(
            rect.topLeft(),
            rect.bottomLeft(),
        )

        reflection.setColorAt(
            0.0,
            QColor(255, 255, 255, 52),
        )

        reflection.setColorAt(
            0.30,
            QColor(255, 255, 255, 18),
        )

        reflection.setColorAt(
            0.60,
            QColor(255, 255, 255, 0),
        )

        painter.fillPath(path, reflection)

        # --------------------------------------------------------------
        # Outer border
        # --------------------------------------------------------------

        border_alpha = int(150 + 55 * self._hover + 35 * self._glow)

        painter.setPen(
            QColor(
                255,
                255,
                255,
                min(border_alpha, 255),
            )
        )
        painter.drawPath(path)

        # --------------------------------------------------------------
        # Inner edge
        # --------------------------------------------------------------

        inner_rect = rect.adjusted(1, 1, -1, -1)

        inner_path = QPainterPath()
        inner_path.addRoundedRect(
            inner_rect,
            11,
            11,
        )

        painter.setPen(
            QColor(
                210,
                197,
                222,
                int(42 + 30 * self._hover),
            )
        )

        painter.drawPath(inner_path)

        # --------------------------------------------------------------
        # User icon
        # --------------------------------------------------------------

        icon_color = QColor(
            99,
            63,
            160,
            int(220 + 25 * self._hover),
        )

        painter.setPen(Qt.NoPen)
        painter.setBrush(icon_color)

        icon_center_x = rect.center().x()

        # Head
        head_center = QPointF(
            icon_center_x,
            rect.center().y() - 5.0,
        )

        painter.drawEllipse(
            head_center,
            4.2,
            4.2,
        )

        # Shoulders
        shoulders = QPainterPath()

        shoulders.moveTo(
            icon_center_x - 9.5,
            rect.bottom() - 8.0,
        )

        shoulders.cubicTo(
            icon_center_x - 9.0,
            rect.bottom() - 14.5,
            icon_center_x - 5.0,
            rect.bottom() - 18.0,
            icon_center_x,
            rect.bottom() - 18.0,
        )

        shoulders.cubicTo(
            icon_center_x + 5.0,
            rect.bottom() - 18.0,
            icon_center_x + 9.0,
            rect.bottom() - 14.5,
            icon_center_x + 9.5,
            rect.bottom() - 8.0,
        )

        shoulders.closeSubpath()

        painter.drawPath(shoulders)

        painter.end()