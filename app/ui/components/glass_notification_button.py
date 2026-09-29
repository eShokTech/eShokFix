from PySide6.QtCore import (
    Signal,
    QEasingCurve,
    QPointF,
    Property,
    QPropertyAnimation,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget


class GlassNotificationButton(QWidget):
    """
    Control Glass de notificaciones para eShokFix.

    Componente puramente visual.

    Estados:
        - Sin notificaciones pendientes.
        - Con notificaciones pendientes.

    El contador representa la cantidad de notificaciones
    sin leer y el estado activo produce una iluminación
    Glass pulsante entre lila y morado.
    """

    clicked = Signal()

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self.setFixedSize(
            40,
            40,
        )

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self.setMouseTracking(
            True
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        # ---------------------------------------------------------
        # Estado
        # ---------------------------------------------------------

        self._unread_count = 0

        self._hover_progress = 0.0
        self._press_progress = 0.0
        self._active_progress = 0.0

        self._mouse_position = QPointF(
            -1000,
            -1000,
        )

        # ---------------------------------------------------------
        # Hover
        # ---------------------------------------------------------

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
        )

        self._hover_animation.setDuration(
            180
        )

        self._hover_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        # ---------------------------------------------------------
        # Press
        # ---------------------------------------------------------

        self._press_animation = QPropertyAnimation(
            self,
            b"pressProgress",
        )

        self._press_animation.setDuration(
            120
        )

        self._press_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        # ---------------------------------------------------------
        # Estado activo
        #
        # Recorre continuamente:
        #
        # 0.0 -> 1.0 -> 0.0
        #
        # para producir la respiración Glass.
        # ---------------------------------------------------------

        self._active_animation = QPropertyAnimation(
            self,
            b"activeProgress",
        )

        self._active_animation.setDuration(
            1250
        )

        self._active_animation.setStartValue(
            0.0
        )

        self._active_animation.setEndValue(
            1.0
        )

        self._active_animation.setEasingCurve(
            QEasingCurve.Type.InOutSine
        )

        self._active_animation.setLoopCount(
            -1
        )

    # =============================================================
    # PROPERTIES
    # =============================================================

    def get_hover_progress(
        self,
    ):
        return self._hover_progress

    def set_hover_progress(
        self,
        value,
    ):
        self._hover_progress = float(
            value
        )

        self.update()

    hoverProgress = Property(
        float,
        get_hover_progress,
        set_hover_progress,
    )

    def get_press_progress(
        self,
    ):
        return self._press_progress

    def set_press_progress(
        self,
        value,
    ):
        self._press_progress = float(
            value
        )

        self.update()

    pressProgress = Property(
        float,
        get_press_progress,
        set_press_progress,
    )

    def get_active_progress(
        self,
    ):
        return self._active_progress

    def set_active_progress(
        self,
        value,
    ):
        self._active_progress = float(
            value
        )

        self.update()

    activeProgress = Property(
        float,
        get_active_progress,
        set_active_progress,
    )

    # =============================================================
    # PUBLIC API
    # =============================================================

    def set_unread_count(
        self,
        count,
    ):
        """
        Establece la cantidad de notificaciones sin leer.
        """

        try:
            count = max(
                0,
                int(count),
            )
        except (
            TypeError,
            ValueError,
        ):
            count = 0

        self._unread_count = count

        if self._unread_count > 0:
            if (
                self._active_animation.state()
                != QPropertyAnimation.State.Running
            ):
                self._active_animation.stop()

                self._active_animation.setStartValue(
                    0.0
                )

                self._active_animation.setEndValue(
                    1.0
                )

                self._active_animation.start()
        else:
            self._active_animation.stop()

            self._active_progress = 0.0

        self.update()

    def unread_count(
        self,
    ):
        return self._unread_count

    def has_unread(
        self,
    ):
        return self._unread_count > 0

    # =============================================================
    # MOUSE
    # =============================================================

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

        super().enterEvent(
            event
        )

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

        self._mouse_position = QPointF(
            -1000,
            -1000,
        )

        super().leaveEvent(
            event
        )

    def mouseMoveEvent(
        self,
        event,
    ):
        self._mouse_position = event.position()

        self.update()

        super().mouseMoveEvent(
            event
        )

    def mousePressEvent(
        self,
        event,
    ):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_animation.stop()

            self._press_animation.setStartValue(
                self._press_progress
            )

            self._press_animation.setEndValue(
                1.0
            )

            self._press_animation.start()

        super().mousePressEvent(
            event
        )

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

        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()

        super().mouseReleaseEvent(
            event
        )

    # =============================================================
    # COLORS
    # =============================================================

    def _lerp_color(
        self,
        first,
        second,
        progress,
    ):
        return QColor(
            int(
                first.red()
                + (
                    second.red()
                    - first.red()
                )
                * progress
            ),
            int(
                first.green()
                + (
                    second.green()
                    - first.green()
                )
                * progress
            ),
            int(
                first.blue()
                + (
                    second.blue()
                    - first.blue()
                )
                * progress
            ),
            int(
                first.alpha()
                + (
                    second.alpha()
                    - first.alpha()
                )
                * progress
            ),
        )

    # =============================================================
    # PAINT
    # =============================================================

    def paintEvent(
        self,
        event,
    ):
        del event

        painter = QPainter(
            self
        )

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect().toRectF()

        hover = self._hover_progress
        press = self._press_progress
        active = self._active_progress

        # ---------------------------------------------------------
        # Movimiento físico mínimo
        # ---------------------------------------------------------

        lift = hover * 0.5
        sink = press * 0.4

        body = rect.adjusted(
            2,
            2 - lift + sink,
            -2,
            -2 + lift - sink,
        )

        radius = 14.0

        path = QPainterPath()

        path.addRoundedRect(
            body,
            radius,
            radius,
        )

        # ---------------------------------------------------------
        # Glass surface
        # ---------------------------------------------------------

        top = QColor(
            255,
            255,
            255,
            178
            + int(
                22 * hover
            ),
        )

        middle = QColor(
            250,
            247,
            253,
            162
            + int(
                20 * hover
            ),
        )

        bottom = QColor(
            238,
            231,
            246,
            128
            + int(
                24 * hover
            ),
        )

        gradient = QLinearGradient(
            body.topLeft(),
            body.bottomLeft(),
        )

        gradient.setColorAt(
            0.0,
            top,
        )

        gradient.setColorAt(
            0.48,
            middle,
        )

        gradient.setColorAt(
            1.0,
            bottom,
        )

        painter.fillPath(
            path,
            gradient,
        )

        # ---------------------------------------------------------
        # Active notification illumination
        # ---------------------------------------------------------

        if self._unread_count > 0:
            center = QPointF(
                body.center().x(),
                body.center().y(),
            )

            active_glow = QRadialGradient(
                center,
                24.0,
            )

            glow_lilac = QColor(
                164,
                116,
                219,
                int(
                    18
                    + 24 * active
                ),
            )

            glow_purple = QColor(
                112,
                66,
                168,
                int(
                    10
                    + 26 * (
                        1.0 - active
                    )
                ),
            )

            active_glow.setColorAt(
                0.0,
                glow_lilac,
            )

            active_glow.setColorAt(
                0.48,
                glow_purple,
            )

            active_glow.setColorAt(
                1.0,
                QColor(
                    139,
                    88,
                    199,
                    0,
                ),
            )

            painter.save()

            painter.setClipPath(
                path
            )

            painter.fillPath(
                path,
                active_glow,
            )

            painter.restore()

        # ---------------------------------------------------------
        # Pointer-following Glass illumination
        # ---------------------------------------------------------

        if hover > 0.0:
            pointer = self._mouse_position

            if pointer.x() >= 0:
                pointer_glow = QRadialGradient(
                    pointer,
                    22.0,
                )

                pointer_glow.setColorAt(
                    0.0,
                    QColor(
                        255,
                        255,
                        255,
                        int(
                            38 * hover
                        ),
                    ),
                )

                pointer_glow.setColorAt(
                    0.55,
                    QColor(
                        225,
                        210,
                        242,
                        int(
                            18 * hover
                        ),
                    ),
                )

                pointer_glow.setColorAt(
                    1.0,
                    QColor(
                        255,
                        255,
                        255,
                        0,
                    ),
                )

                painter.save()

                painter.setClipPath(
                    path
                )

                painter.fillPath(
                    path,
                    pointer_glow,
                )

                painter.restore()

        # ---------------------------------------------------------
        # Upper glass reflection
        # ---------------------------------------------------------

        reflection_rect = body.adjusted(
            2,
            2,
            -2,
            -int(
                body.height() * 0.52
            ),
        )

        reflection_path = QPainterPath()

        reflection_path.addRoundedRect(
            reflection_rect,
            11,
            11,
        )

        painter.fillPath(
            reflection_path,
            QColor(
                255,
                255,
                255,
                42,
            ),
        )

        # ---------------------------------------------------------
        # Fine border
        # ---------------------------------------------------------

        border_alpha = (
            105
            + int(
                30 * hover
            )
            + int(
                22 * active
            )
        )

        painter.setPen(
            QColor(
                203,
                190,
                216,
                border_alpha,
            )
        )

        painter.drawPath(
            path
        )

        # ---------------------------------------------------------
        # Bell color
        # ---------------------------------------------------------

        idle_bell = QColor(
            99,
            63,
            160,
            205,
        )

        active_lilac = QColor(
            164,
            116,
            219,
            245,
        )

        active_purple = QColor(
            112,
            66,
            168,
            250,
        )

        if self._unread_count > 0:
            pulse_color = self._lerp_color(
                active_lilac,
                active_purple,
                active,
            )
        else:
            pulse_color = idle_bell

        bell_alpha = int(
            pulse_color.alpha()
            + 15 * hover
        )

        bell_color = QColor(
            pulse_color.red(),
            pulse_color.green(),
            pulse_color.blue(),
            min(
                255,
                bell_alpha,
            ),
        )

        # ---------------------------------------------------------
        # Bell glow
        # ---------------------------------------------------------

        if self._unread_count > 0:
            bell_glow = QRadialGradient(
                QPointF(
                    body.center().x(),
                    body.center().y() - 1,
                ),
                15.0,
            )

            bell_glow.setColorAt(
                0.0,
                QColor(
                    bell_color.red(),
                    bell_color.green(),
                    bell_color.blue(),
                    int(
                        30
                        + 32 * active
                    ),
                ),
            )

            bell_glow.setColorAt(
                1.0,
                QColor(
                    bell_color.red(),
                    bell_color.green(),
                    bell_color.blue(),
                    0,
                ),
            )

            painter.save()

            painter.setClipPath(
                path
            )

            painter.fillPath(
                path,
                bell_glow,
            )

            painter.restore()

        # ---------------------------------------------------------
        # Bell vector
        # ---------------------------------------------------------

        painter.save()

        painter.translate(
            body.center()
        )

        painter.translate(
            0,
            press * 0.7,
        )

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            bell_color
        )

        bell = QPainterPath()

        bell.moveTo(
            -6.2,
            5.5,
        )

        bell.lineTo(
            -6.2,
            -1.8,
        )

        bell.cubicTo(
            -6.2,
            -6.0,
            -3.7,
            -8.2,
            0,
            -8.2,
        )

        bell.cubicTo(
            3.7,
            -8.2,
            6.2,
            -6.0,
            6.2,
            -1.8,
        )

        bell.lineTo(
            6.2,
            5.5,
        )

        bell.closeSubpath()

        painter.drawPath(
            bell
        )

        painter.drawRoundedRect(
            -8.0,
            5.0,
            16.0,
            1.8,
            0.9,
            0.9,
        )

        painter.drawEllipse(
            -2.0,
            6.2,
            4.0,
            4.0,
        )

        painter.restore()

        # ---------------------------------------------------------
        # Notification counter
        # ---------------------------------------------------------

        if self._unread_count > 0:
            if self._unread_count > 99:
                counter_text = "99+"
            else:
                counter_text = str(
                    self._unread_count
                )

            counter_font = QFont(
                "Segoe UI",
                7,
                QFont.Weight.Bold,
            )

            painter.setFont(
                counter_font
            )

            counter_width = max(
                13,
                8
                + painter.fontMetrics().horizontalAdvance(
                    counter_text
                ),
            )

            counter_height = 15

            counter_rect = body.adjusted(
                0,
                0,
                0,
                0,
            )

            counter_rect = counter_rect.__class__(
                body.right()
                - counter_width
                - 1,
                body.top()
                + 1,
                counter_width,
                counter_height,
            )

            counter_path = QPainterPath()

            counter_path.addRoundedRect(
                counter_rect,
                7.5,
                7.5,
            )

            counter_gradient = QLinearGradient(
                counter_rect.topLeft(),
                counter_rect.bottomLeft(),
            )

            counter_gradient.setColorAt(
                0.0,
                QColor(
                    178,
                    137,
                    226,
                    245,
                ),
            )

            counter_gradient.setColorAt(
                1.0,
                QColor(
                    112,
                    66,
                    168,
                    235,
                ),
            )

            painter.fillPath(
                counter_path,
                counter_gradient,
            )

            painter.setPen(
                QColor(
                    255,
                    255,
                    255,
                    175,
                )
            )

            painter.drawPath(
                counter_path
            )

            painter.setPen(
                QColor(
                    255,
                    255,
                    255,
                    255,
                )
            )

            painter.drawText(
                counter_rect,
                Qt.AlignmentFlag.AlignCenter,
                counter_text,
            )

        painter.end()