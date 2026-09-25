from PySide6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    Qt,
    Property,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import QLineEdit


class GlassInput(QLineEdit):
    """
    BurbujasGlass de entrada para eShokFix.

    Componente puramente visual.
    No contiene lógica de negocio.
    """

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self.setFixedHeight(44)

        self.setTextMargins(
            14,
            0,
            14,
            0,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self._hover_progress = 0.0
        self._focus_progress = 0.0

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
            self,
        )

        self._hover_animation.setDuration(
            160
        )

        self._hover_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._focus_animation = QPropertyAnimation(
            self,
            b"focusProgress",
            self,
        )

        self._focus_animation.setDuration(
            180
        )

        self._focus_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self.setStyleSheet(
            """
            QLineEdit {
                background: transparent;
                border: none;
                color: #292532;
                font-family: "Segoe UI";
                font-size: 12px;
                padding: 0px;
                selection-background-color: #EDE5FA;
                selection-color: #292532;
            }

            QLineEdit::placeholder {
                color: #958E9F;
            }
            """
        )

    def get_hover_progress(self):
        return self._hover_progress

    def set_hover_progress(
        self,
        value,
    ):
        self._hover_progress = float(value)
        self.update()

    hoverProgress = Property(
        float,
        get_hover_progress,
        set_hover_progress,
    )

    def get_focus_progress(self):
        return self._focus_progress

    def set_focus_progress(
        self,
        value,
    ):
        self._focus_progress = float(value)
        self.update()

    focusProgress = Property(
        float,
        get_focus_progress,
        set_focus_progress,
    )

    def enterEvent(
        self,
        event,
    ):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(
            1.0
        )

        self._hover_animation.start()

        super().enterEvent(event)

    def leaveEvent(
        self,
        event,
    ):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(
            0.0
        )

        self._hover_animation.start()

        super().leaveEvent(event)

    def focusInEvent(
        self,
        event,
    ):
        self._focus_animation.stop()

        self._focus_animation.setStartValue(
            self._focus_progress
        )

        self._focus_animation.setEndValue(
            1.0
        )

        self._focus_animation.start()

        super().focusInEvent(event)

    def focusOutEvent(
        self,
        event,
    ):
        self._focus_animation.stop()

        self._focus_animation.setStartValue(
            self._focus_progress
        )

        self._focus_animation.setEndValue(
            0.0
        )

        self._focus_animation.start()

        super().focusOutEvent(event)

    def paintEvent(
        self,
        event,
    ):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect().adjusted(
            1,
            1,
            -1,
            -1,
        )

        radius = 13

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        hover = self._hover_progress
        focus = self._focus_progress

        background_alpha = int(
            195
            + (
                35
                * hover
            )
            + (
                10
                * focus
            )
        )

        border_alpha = int(
            205
            + (
                30
                * hover
            )
        )

        painter.fillPath(
            path,
            QColor(
                255,
                255,
                255,
                background_alpha,
            ),
        )

        normal_border = QColor(
            232,
            226,
            238,
            border_alpha,
        )

        focus_border = QColor(
            185,
            157,
            223,
            190,
        )

        if focus > 0:
            blend = focus

            border = QColor(
                int(
                    normal_border.red()
                    * (1 - blend)
                    + focus_border.red()
                    * blend
                ),
                int(
                    normal_border.green()
                    * (1 - blend)
                    + focus_border.green()
                    * blend
                ),
                int(
                    normal_border.blue()
                    * (1 - blend)
                    + focus_border.blue()
                    * blend
                ),
                int(
                    normal_border.alpha()
                    * (1 - blend)
                    + focus_border.alpha()
                    * blend
                ),
            )

        else:
            border = normal_border

        painter.setPen(
            border
        )

        painter.drawPath(
            path
        )

        reflection_alpha = int(
            24
            + (
                20
                * hover
            )
            + (
                10
                * focus
            )
        )

        reflection_rect = rect.adjusted(
            1,
            1,
            -1,
            -int(
                rect.height()
                * 0.48
            ),
        )

        reflection_path = QPainterPath()

        reflection_path.addRoundedRect(
            reflection_rect,
            radius,
            radius,
        )

        painter.fillPath(
            reflection_path,
            QColor(
                255,
                255,
                255,
                reflection_alpha,
            ),
        )

        if hover > 0:
            glow_rect = rect.adjusted(
                2,
                2,
                -2,
                -2,
            )

            glow_path = QPainterPath()

            glow_path.addRoundedRect(
                glow_rect,
                radius - 1,
                radius - 1,
            )

            painter.setPen(
                QColor(
                    185,
                    157,
                    223,
                    int(
                        28
                        * hover
                    ),
                )
            )

            painter.drawPath(
                glow_path
            )

        painter.end()

        super().paintEvent(event)