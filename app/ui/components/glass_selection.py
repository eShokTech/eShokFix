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
    QAbstractButton,
)


class _GlassSelectionBase(QAbstractButton):
    """
    Base visual compartida para controles de selección eShokFix.

    No contiene lógica de negocio.
    """

    def __init__(
        self,
        text="",
        parent=None,
    ):
        super().__init__(parent)

        self.setText(text)
        self.setCheckable(True)

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.setMouseTracking(True)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self._hover_progress = 0.0
        self._press_progress = 0.0
        self._check_progress = (
            1.0 if self.isChecked() else 0.0
        )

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

        self._press_animation = QPropertyAnimation(
            self,
            b"pressProgress",
            self,
        )

        self._press_animation.setDuration(
            110
        )

        self._press_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._check_animation = QPropertyAnimation(
            self,
            b"checkProgress",
            self,
        )

        self._check_animation.setDuration(
            180
        )

        self._check_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self.toggled.connect(
            self._animate_checked
        )

    # =========================================================
    # Properties
    # =========================================================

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

    def get_press_progress(self):
        return self._press_progress

    def set_press_progress(
        self,
        value,
    ):
        self._press_progress = float(value)
        self.update()

    pressProgress = Property(
        float,
        get_press_progress,
        set_press_progress,
    )

    def get_check_progress(self):
        return self._check_progress

    def set_check_progress(
        self,
        value,
    ):
        self._check_progress = float(value)
        self.update()

    checkProgress = Property(
        float,
        get_check_progress,
        set_check_progress,
    )

    # =========================================================
    # Animation
    # =========================================================

    def _animate_checked(
        self,
        checked,
    ):
        self._check_animation.stop()

        self._check_animation.setStartValue(
            self._check_progress
        )

        self._check_animation.setEndValue(
            1.0 if checked else 0.0
        )

        self._check_animation.start()

    # =========================================================
    # Interaction
    # =========================================================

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

    def mousePressEvent(
        self,
        event,
    ):
        if (
            event.button()
            == Qt.MouseButton.LeftButton
        ):
            self._press_animation.stop()

            self._press_animation.setStartValue(
                self._press_progress
            )

            self._press_animation.setEndValue(
                1.0
            )

            self._press_animation.start()

        super().mousePressEvent(event)

    def mouseReleaseEvent(
        self,
        event,
    ):
        self._press_animation.stop()

        self._press_animation.setStartValue(
            self._press_progress
        )

        self._press_animation.setEndValue(
            0.0
        )

        self._press_animation.start()

        super().mouseReleaseEvent(event)

    # =========================================================
    # Helpers
    # =========================================================

    def _text_color(self):
        if not self.isEnabled():
            return QColor(
                170,
                164,
                176,
                180,
            )

        if self.isChecked():
            return QColor(
                76,
                58,
                91,
                255,
            )

        return QColor(
            76,
            58,
            91,
            235,
        )

    def _control_center(self):
        return (
            self.width() * 0.5,
            self.height() * 0.5,
        )

    def _paint_text(
        self,
        painter,
        left,
    ):
        painter.setPen(
            self._text_color()
        )

        painter.setFont(
            self.font()
        )

        text_rect = self.rect()

        text_rect.setLeft(
            int(left)
        )

        text_rect.setTop(0)

        text_rect.setBottom(
            self.height()
        )

        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignVCenter
            | Qt.AlignmentFlag.AlignLeft,
            self.text(),
        )


class GlassCheckBox(
    _GlassSelectionBase
):
    """
    Checkbox Glass de eShokFix.
    """

    def __init__(
        self,
        text="",
        parent=None,
    ):
        super().__init__(
            text,
            parent,
        )

        self.setFixedHeight(42)

        self.setMinimumWidth(
            max(
                42,
                32
                + self.fontMetrics().horizontalAdvance(
                    text
                ),
            )
        )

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

        hover = self._hover_progress
        press = self._press_progress
        check = self._check_progress

        size = 20.0

        lift = hover * 0.4
        sink = press * 0.5

        control_rect = self.rect().adjusted(
            6,
            0,
            0,
            0,
        )

        control = control_rect.center()

        center_x = control.x()

        center_y = (
            control.y()
            - lift
            + sink
        )

        body = (
            center_x - size / 2,
            center_y - size / 2,
            size,
            size,
        )

        path = QPainterPath()

        path.addRoundedRect(
            body[0],
            body[1],
            body[2],
            body[3],
            5,
            5,
        )

        if not self.isEnabled():
            fill = QColor(
                245,
                242,
                247,
                150,
            )

            border = QColor(
                205,
                198,
                210,
                150,
            )

        elif check > 0:
            fill = QColor(
                139,
                88,
                199,
                int(
                    200
                    + 55 * check
                ),
            )

            border = QColor(
                164,
                116,
                219,
                235,
            )

        else:
            fill = QColor(
                255,
                255,
                255,
                int(
                    195
                    + 30 * hover
                ),
            )

            border = QColor(
                218,
                210,
                224,
                int(
                    210
                    + 35 * hover
                ),
            )

        painter.fillPath(
            path,
            fill,
        )

        painter.setPen(
            border
        )

        painter.drawPath(
            path
        )

        if (
            hover > 0
            and self.isEnabled()
        ):
            painter.setPen(
                QColor(
                    185,
                    157,
                    223,
                    int(
                        38 * hover
                    ),
                )
            )

            hover_rect = (
                center_x - 11,
                center_y - 11,
                22,
                22,
            )

            hover_path = QPainterPath()

            hover_path.addRoundedRect(
                hover_rect[0],
                hover_rect[1],
                hover_rect[2],
                hover_rect[3],
                6,
                6,
            )

            painter.drawPath(
                hover_path
            )

        if check > 0:
            pen = painter.pen()

            pen.setColor(
                QColor(
                    255,
                    255,
                    255,
                    int(
                        255 * check
                    ),
                )
            )

            pen.setWidthF(
                2.1
            )

            pen.setCapStyle(
                Qt.PenCapStyle.RoundCap
            )

            pen.setJoinStyle(
                Qt.PenJoinStyle.RoundJoin
            )

            painter.setPen(
                pen
            )

            check_path = QPainterPath()

            check_path.moveTo(
                center_x - 5.0,
                center_y,
            )

            check_path.lineTo(
                center_x - 1.2,
                center_y + 4.0,
            )

            check_path.lineTo(
                center_x + 6.0,
                center_y - 5.0,
            )

            painter.drawPath(
                check_path
            )

        self._paint_text(
            painter,
            34,
        )

        painter.end()


class GlassRadioButton(
    _GlassSelectionBase
):
    """
    Radio Glass de eShokFix.

    El punto central forma parte permanente
    del diseño. Al seleccionar, crece suavemente
    desde un punto fino hasta ocupar el interior
    del círculo.
    """

    def __init__(
        self,
        text="",
        parent=None,
    ):
        super().__init__(
            text,
            parent,
        )

        self.setFixedHeight(42)

        self.setAutoExclusive(
            True
        )

        self.setMinimumWidth(
            max(
                42,
                32
                + self.fontMetrics().horizontalAdvance(
                    text
                ),
            )
        )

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

        hover = self._hover_progress
        press = self._press_progress
        check = self._check_progress

        # -----------------------------------------------------
        # UN ÚNICO CENTRO GEOMÉTRICO
        # -----------------------------------------------------

        center_x = 16.0

        center_y = (
            self.height() / 2.0
            - hover * 0.4
            + press * 0.5
        )

        outer_radius = 10.0

        # -----------------------------------------------------
        # CÍRCULO EXTERIOR
        # -----------------------------------------------------

        if not self.isEnabled():
            outer_fill = QColor(
                245,
                242,
                247,
                150,
            )

            outer_border = QColor(
                205,
                198,
                210,
                150,
            )

        else:
            outer_fill = QColor(
                255,
                255,
                255,
                int(
                    195
                    + 30 * hover
                ),
            )

            outer_border = QColor(
                218,
                210,
                224,
                int(
                    210
                    + 35 * hover
                ),
            )

        painter.setBrush(
            outer_fill
        )

        painter.setPen(
            outer_border
        )

        painter.drawEllipse(
            center_x - outer_radius,
            center_y - outer_radius,
            outer_radius * 2,
            outer_radius * 2,
        )

        # -----------------------------------------------------
        # PUNTO CENTRAL PERMANENTE
        #
        # OFF = punto fino
        # ON  = crece desde ese mismo punto
        # -----------------------------------------------------

        minimum_radius = 2.0
        maximum_radius = 7.0

        inner_radius = (
            minimum_radius
            + (
                maximum_radius
                - minimum_radius
            )
            * check
        )

        if self.isEnabled():
            point_color = QColor(
                139,
                88,
                199,
                225,
            )

        else:
            point_color = QColor(
                170,
                164,
                176,
                150,
            )

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            point_color
        )

        painter.drawEllipse(
            center_x - inner_radius,
            center_y - inner_radius,
            inner_radius * 2,
            inner_radius * 2,
        )

        # -----------------------------------------------------
        # HOVER
        # -----------------------------------------------------

        if (
            hover > 0
            and self.isEnabled()
        ):
            painter.setBrush(
                Qt.BrushStyle.NoBrush
            )

            painter.setPen(
                QColor(
                    185,
                    157,
                    223,
                    int(
                        30 * hover
                    ),
                )
            )

            painter.drawEllipse(
                center_x - 11,
                center_y - 11,
                22,
                22,
            )

        self._paint_text(
            painter,
            34,
        )

        painter.end()


class GlassToggle(
    _GlassSelectionBase
):
    """
    Toggle Glass de eShokFix.
    """

    def __init__(
        self,
        text="",
        parent=None,
    ):
        super().__init__(
            text,
            parent,
        )

        self.setFixedHeight(42)

        self.setMinimumWidth(
            max(
                74,
                68
                + self.fontMetrics().horizontalAdvance(
                    text
                ),
            )
        )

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

        hover = self._hover_progress
        press = self._press_progress
        check = self._check_progress

        center_y = (
            self.height() / 2.0
            - hover * 0.4
            + press * 0.5
        )

        track_width = 42.0
        track_height = 22.0

        track_x = 5.0

        track_rect = (
            track_x,
            center_y
            - track_height / 2,
            track_width,
            track_height,
        )

        track_path = QPainterPath()

        track_path.addRoundedRect(
            track_rect[0],
            track_rect[1],
            track_rect[2],
            track_rect[3],
            track_height / 2,
            track_height / 2,
        )

        if not self.isEnabled():
            track = QColor(
                225,
                220,
                229,
                150,
            )

        elif check > 0:
            track = QColor(
                139,
                88,
                199,
                int(
                    175
                    + 55 * check
                ),
            )

        else:
            track = QColor(
                230,
                224,
                234,
                int(
                    180
                    + 30 * hover
                ),
            )

        painter.fillPath(
            track_path,
            track,
        )

        painter.setPen(
            QColor(
                218,
                210,
                224,
                210,
            )
        )

        painter.drawPath(
            track_path
        )

        knob_radius = 8.0

        closed_x = (
            track_x
            + track_height / 2
        )

        open_x = (
            track_x
            + track_width
            - track_height / 2
        )

        knob_x = (
            closed_x
            + (
                open_x
                - closed_x
            )
            * check
        )

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            QColor(
                255,
                255,
                255,
                245,
            )
        )

        painter.drawEllipse(
            knob_x - knob_radius,
            center_y - knob_radius,
            knob_radius * 2,
            knob_radius * 2,
        )

        self._paint_text(
            painter,
            58,
        )

        painter.end()