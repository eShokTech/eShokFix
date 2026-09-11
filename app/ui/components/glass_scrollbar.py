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
)
from PySide6.QtWidgets import (
    QAbstractSlider,
    QStyle,
    QStyleOptionSlider,
    QScrollBar,
)


class GlassScrollBar(QScrollBar):
    """
    ScrollBar Glass de eShokFix.

    Base visual:
    - Track prácticamente invisible.
    - Thumb redondeado.
    - Iluminación sutil al hover.
    - Animaciones suaves.
    - Sin alterar el comportamiento nativo de QScrollBar.
    """

    def __init__(
        self,
        orientation=Qt.Orientation.Vertical,
        parent=None,
    ):
        super().__init__(
            orientation,
            parent,
        )

        self._hover_progress = 0.0
        self._press_progress = 0.0

        self.setMouseTracking(True)

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
            self,
        )

        self._hover_animation.setDuration(150)

        self._hover_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._press_animation = QPropertyAnimation(
            self,
            b"pressProgress",
            self,
        )

        self._press_animation.setDuration(110)

        self._press_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self.setStyleSheet(
            """
            QScrollBar {
                background: transparent;
                border: none;
                margin: 3px;
            }

            QScrollBar::handle {
                background: transparent;
                border: none;
            }

            QScrollBar::add-line,
            QScrollBar::sub-line,
            QScrollBar::add-page,
            QScrollBar::sub-page {
                background: transparent;
                border: none;
            }
            """
        )

        self._apply_orientation_metrics()

    def _apply_orientation_metrics(self):

        if self.orientation() == Qt.Orientation.Vertical:

            self.setFixedWidth(12)

        else:

            self.setFixedHeight(12)

    def getHoverProgress(self):
        return self._hover_progress

    def setHoverProgress(self, value):

        self._hover_progress = float(value)

        self.update()

    hoverProgress = Property(
        float,
        getHoverProgress,
        setHoverProgress,
    )

    def getPressProgress(self):
        return self._press_progress

    def setPressProgress(self, value):

        self._press_progress = float(value)

        self.update()

    pressProgress = Property(
        float,
        getPressProgress,
        setPressProgress,
    )

    def enterEvent(self, event):

        self._animate_hover(1.0)

        super().enterEvent(event)

    def leaveEvent(self, event):

        self._animate_hover(0.0)

        self._animate_press(0.0)

        super().leaveEvent(event)

    def mousePressEvent(self, event):

        if event.button() == Qt.MouseButton.LeftButton:

            self._animate_press(1.0)

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):

        self._animate_press(0.0)

        super().mouseReleaseEvent(event)

    def _animate_hover(self, value):

        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(
            value
        )

        self._hover_animation.start()

    def _animate_press(self, value):

        self._press_animation.stop()

        self._press_animation.setStartValue(
            self._press_progress
        )

        self._press_animation.setEndValue(
            value
        )

        self._press_animation.start()

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        option = QStyleOptionSlider()

        self.initStyleOption(option)

        groove_rect = self.style().subControlRect(
            QStyle.ComplexControl.CC_ScrollBar,
            option,
            QStyle.SubControl.SC_ScrollBarGroove,
            self,
        )

        handle_rect = self.style().subControlRect(
            QStyle.ComplexControl.CC_ScrollBar,
            option,
            QStyle.SubControl.SC_ScrollBarSlider,
            self,
        )

        if not handle_rect.isValid():

            painter.end()

            return

        self._paint_thumb(
            painter,
            handle_rect,
        )

        painter.end()

    def _paint_thumb(
        self,
        painter,
        rect,
    ):

        hover = self._hover_progress
        press = self._press_progress

        if self.orientation() == Qt.Orientation.Vertical:

            rect = rect.adjusted(
                2,
                0,
                -2,
                0,
            )

        else:

            rect = rect.adjusted(
                0,
                2,
                0,
                -2,
            )

        radius = min(
            rect.width(),
            rect.height(),
        ) / 2.0

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        base_alpha = (
            105
            + int(35 * hover)
            + int(25 * press)
        )

        painter.fillPath(
            path,
            QColor(
                139,
                88,
                199,
                base_alpha,
            ),
        )

        if hover > 0.001:

            glow_rect = rect.adjusted(
                -1,
                -1,
                1,
                1,
            )

            glow_path = QPainterPath()

            glow_path.addRoundedRect(
                glow_rect,
                radius + 1,
                radius + 1,
            )

            painter.fillPath(
                glow_path,
                QColor(
                    184,
                    145,
                    220,
                    int(22 * hover),
                ),
            )

        painter.setPen(
            QColor(
                255,
                255,
                255,
                int(
                    55
                    + 20 * hover
                    + 15 * press
                ),
            )
        )

        painter.drawPath(path)