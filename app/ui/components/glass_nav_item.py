from PySide6.QtCore import (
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
from PySide6.QtWidgets import QPushButton


class GlassNavItem(QPushButton):
    """
    Refined Liquid Glass navigation control for eShokFix.

    The control uses a visible glass boundary, layered translucency,
    internal reflection, and restrained illumination.
    """

    def __init__(
        self,
        text="",
        parent=None,
        active=False,
    ):
        super().__init__(text, parent)

        self._active = bool(active)

        self._hover_progress = 0.0
        self._press_progress = 0.0
        self._glow_progress = 0.0

        self._mouse_position = QPointF(
            -1000,
            -1000,
        )

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self.setMouseTracking(True)

        self.setMinimumHeight(38)

        self.setFont(
            QFont(
                "Segoe UI",
                11,
                QFont.Weight.Medium,
            )
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
        )

        self._hover_animation.setDuration(180)

        self._hover_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._press_animation = QPropertyAnimation(
            self,
            b"pressProgress",
        )

        self._press_animation.setDuration(120)

        self._press_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._glow_animation = QPropertyAnimation(
            self,
            b"glowProgress",
        )

        self._glow_animation.setDuration(240)

        self._glow_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

    # -------------------------------------------------------------
    # Animated properties
    # -------------------------------------------------------------

    def get_hover_progress(self):
        return self._hover_progress

    def set_hover_progress(self, value):
        self._hover_progress = float(value)
        self.update()

    hoverProgress = Property(
        float,
        get_hover_progress,
        set_hover_progress,
    )

    def get_press_progress(self):
        return self._press_progress

    def set_press_progress(self, value):
        self._press_progress = float(value)
        self.update()

    pressProgress = Property(
        float,
        get_press_progress,
        set_press_progress,
    )

    def get_glow_progress(self):
        return self._glow_progress

    def set_glow_progress(self, value):
        self._glow_progress = float(value)
        self.update()

    glowProgress = Property(
        float,
        get_glow_progress,
        set_glow_progress,
    )

    # -------------------------------------------------------------
    # State
    # -------------------------------------------------------------

    def set_active(self, active):
        active = bool(active)

        if self._active == active:
            return

        self._active = active
        self.update()

    def is_active(self):
        return self._active

    # -------------------------------------------------------------
    # Mouse interaction
    # -------------------------------------------------------------

    def enterEvent(self, event):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(
            1.0
        )

        self._hover_animation.start()

        super().enterEvent(event)

    def leaveEvent(self, event):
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

        super().leaveEvent(event)

    def mouseMoveEvent(self, event):
        self._mouse_position = event.position()
        self.update()

        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_animation.stop()

            self._press_animation.setStartValue(
                self._press_progress
            )

            self._press_animation.setEndValue(
                1.0
            )

            self._press_animation.start()

            self._glow_animation.stop()

            self._glow_animation.setStartValue(
                0.0
            )

            self._glow_animation.setEndValue(
                1.0
            )

            self._glow_animation.start()

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._press_animation.stop()

        self._press_animation.setStartValue(
            self._press_progress
        )

        self._press_animation.setEndValue(
            0.0
        )

        self._press_animation.start()

        super().mouseReleaseEvent(event)

    # -------------------------------------------------------------
    # Painting
    # -------------------------------------------------------------

    def paintEvent(self, event):
        del event

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect().toRectF()

        hover = self._hover_progress
        press = self._press_progress
        glow = self._glow_progress

        # Very small physical movement.
        lift = hover * 0.5
        sink = press * 0.4

        body = rect.adjusted(
            2,
            3 - lift + sink,
            -2,
            -3 + lift - sink,
        )

        radius = body.height() / 2.0

        path = QPainterPath()

        path.addRoundedRect(
            body,
            radius,
            radius,
        )

        # ---------------------------------------------------------
        # Glass surface
        # ---------------------------------------------------------

        if self._active:
            top_color = QColor(
                255,
                255,
                255,
                112,
            )

            upper_mid_color = QColor(
                218,
                198,
                242,
                105,
            )

            bottom_color = QColor(
                148,
                108,
                199,
                76,
            )

            border_color = QColor(
                139,
                96,
                199,
                180,
            )

            text_color = QColor(
                76,
                48,
                116,
                255,
            )

        else:
            top_color = QColor(
                255,
                255,
                255,
                int(
                    72
                    + 30 * hover
                ),
            )

            upper_mid_color = QColor(
                255,
                255,
                255,
                int(
                    52
                    + 26 * hover
                ),
            )

            bottom_color = QColor(
                239,
                231,
                248,
                int(
                    62
                    + 24 * hover
                ),
            )

            border_color = QColor(
                181,
                165,
                199,
                int(
                    108
                    + 72 * hover
                ),
            )

            text_color = QColor(
                82,
                75,
                96,
                255,
            )

        glass_gradient = QLinearGradient(
            QPointF(
                0,
                body.top(),
            ),
            QPointF(
                0,
                body.bottom(),
            ),
        )

        glass_gradient.setColorAt(
            0.0,
            top_color,
        )

        glass_gradient.setColorAt(
            0.42,
            upper_mid_color,
        )

        glass_gradient.setColorAt(
            1.0,
            bottom_color,
        )

        painter.fillPath(
            path,
            glass_gradient,
        )

        # ---------------------------------------------------------
        # Soft purple refraction
        # ---------------------------------------------------------

        refraction = QRadialGradient(
            QPointF(
                body.width() * 0.82,
                body.height() * 0.10,
            ),
            body.width() * 0.90,
        )

        refraction.setColorAt(
            0.0,
            QColor(
                183,
                145,
                225,
                int(
                    34
                    + 22 * hover
                ),
            ),
        )

        refraction.setColorAt(
            0.45,
            QColor(
                168,
                126,
                215,
                int(
                    12
                    + 12 * hover
                ),
            ),
        )

        refraction.setColorAt(
            1.0,
            QColor(
                168,
                126,
                215,
                0,
            ),
        )

        painter.fillPath(
            path,
            refraction,
        )

        # ---------------------------------------------------------
        # Cursor illumination
        # ---------------------------------------------------------

        if hover > 0.0:
            mouse = self._mouse_position

            if mouse.x() < -500:
                mouse = body.center()

            hover_glow = QRadialGradient(
                mouse,
                max(
                    body.width(),
                    body.height(),
                ) * 0.75,
            )

            hover_glow.setColorAt(
                0.0,
                QColor(
                    205,
                    175,
                    237,
                    int(
                        44 * hover
                    ),
                ),
            )

            hover_glow.setColorAt(
                0.35,
                QColor(
                    177,
                    139,
                    224,
                    int(
                        24 * hover
                    ),
                ),
            )

            hover_glow.setColorAt(
                0.75,
                QColor(
                    255,
                    255,
                    255,
                    int(
                        12 * hover
                    ),
                ),
            )

            hover_glow.setColorAt(
                1.0,
                QColor(
                    255,
                    255,
                    255,
                    0,
                ),
            )

            painter.fillPath(
                path,
                hover_glow,
            )

        # ---------------------------------------------------------
        # Click illumination
        # ---------------------------------------------------------

        if glow > 0.0:
            mouse = self._mouse_position

            if mouse.x() < -500:
                mouse = body.center()

            click_glow = QRadialGradient(
                mouse,
                body.width() * 0.62,
            )

            click_glow.setColorAt(
                0.0,
                QColor(
                    255,
                    255,
                    255,
                    int(
                        105 * glow
                    ),
                ),
            )

            click_glow.setColorAt(
                0.35,
                QColor(
                    223,
                    204,
                    246,
                    int(
                        48 * glow
                    ),
                ),
            )

            click_glow.setColorAt(
                1.0,
                QColor(
                    255,
                    255,
                    255,
                    0,
                ),
            )

            painter.fillPath(
                path,
                click_glow,
            )

        # ---------------------------------------------------------
        # Upper glass reflection
        # ---------------------------------------------------------

        reflection = body.adjusted(
            1,
            1,
            -1,
            -body.height() * 0.46,
        )

        reflection_path = QPainterPath()

        reflection_path.addRoundedRect(
            reflection,
            max(
                1,
                radius - 1,
            ),
            max(
                1,
                radius - 1,
            ),
        )

        reflection_gradient = QLinearGradient(
            QPointF(
                0,
                reflection.top(),
            ),
            QPointF(
                0,
                reflection.bottom(),
            ),
        )

        reflection_gradient.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                62,
            ),
        )

        reflection_gradient.setColorAt(
            0.55,
            QColor(
                255,
                255,
                255,
                22,
            ),
        )

        reflection_gradient.setColorAt(
            1.0,
            QColor(
                255,
                255,
                255,
                0,
            ),
        )

        painter.fillPath(
            reflection_path,
            reflection_gradient,
        )

        # ---------------------------------------------------------
        # Outer glass edge
        # ---------------------------------------------------------

        painter.setPen(
            border_color
        )

        painter.drawPath(
            path
        )

        # ---------------------------------------------------------
        # Inner glass edge
        # ---------------------------------------------------------

        inner = body.adjusted(
            1.1,
            1.1,
            -1.1,
            -1.1,
        )

        inner_path = QPainterPath()

        inner_path.addRoundedRect(
            inner,
            max(
                1,
                radius - 1,
            ),
            max(
                1,
                radius - 1,
            ),
        )

        painter.setPen(
            QColor(
                255,
                255,
                255,
                int(
                    82
                    + 45 * hover
                ),
            )
        )

        painter.drawPath(
            inner_path
        )

        # ---------------------------------------------------------
        # Text
        # ---------------------------------------------------------

        painter.setPen(
            text_color
        )

        painter.setFont(
            self.font()
        )

        painter.drawText(
            body,
            Qt.AlignmentFlag.AlignCenter,
            self.text(),
        )

        painter.end()