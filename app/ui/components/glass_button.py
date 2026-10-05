import math

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    Property,
    QPropertyAnimation,
    QTimer,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QFontMetrics,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QRadialGradient,
)
from PySide6.QtWidgets import QPushButton


class GlassButton(QPushButton):
    PRIMARY = "primary"
    SECONDARY = "secondary"
    GHOST = "ghost"
    SUCCESS = "success"
    DANGER = "danger"
    OUTLINE = "outline"

    def __init__(
        self,
        text="",
        parent=None,
        variant=SECONDARY,
    ):
        super().__init__(text, parent)

        self._variant = variant
        self._icon_symbol = ""
        self._icon_color = QColor(139, 88, 199, 255)

        self._hover_progress = 0.0
        self._press_progress = 0.0
        self._glow_progress = 0.0

        self._mouse_position = QPointF(-1000, -1000)

        # Tiny animation clock used by special glass buttons.
        self._sparkle_phase = 0.0
        self._sparkle_timer = QTimer(self)
        self._sparkle_timer.setInterval(70)
        self._sparkle_timer.timeout.connect(
            self._advance_sparkles
        )

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.setMouseTracking(True)

        self.setMinimumHeight(42)

        self.setFont(
            QFont(
                "Segoe UI",
                11,
                QFont.Weight.DemiBold,
            )
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        # ---------------------------------------------------------
        # Hover
        # ---------------------------------------------------------

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
        )

        self._hover_animation.setDuration(170)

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

        self._press_animation.setDuration(110)

        self._press_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        # ---------------------------------------------------------
        # Internal illumination
        # ---------------------------------------------------------

        self._glow_animation = QPropertyAnimation(
            self,
            b"glowProgress",
        )

        self._glow_animation.setDuration(230)

        self._glow_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

    # =============================================================
    # Properties
    # =============================================================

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

    # =============================================================
    # Variant
    # =============================================================

    def set_icon_symbol(self, symbol, color=None):
        """Set a graphic icon using the eShokFix vector icon family."""
        aliases = {
            "●": "client", "▣": "products", "▤": "inventory", "▥": "reports",
            "↵": "enter", "＋": "add", "⌕": "search", "◇": "wholesale",
            "↑": "cash_in", "↓": "cash_out", "×": "delete", "⇄": "switch",
            "◷": "pending", "⎙": "print",
        }
        self._icon_symbol = aliases.get(symbol, symbol or "")
        if color is not None:
            self._icon_color = color if isinstance(color, QColor) else QColor(color)
        self.update()

    def _paint_icon(self, painter, center, name):
        """Paint compact vector icons in the same clean language as SettingsButton."""
        if not name:
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = painter.pen()
        pen.setColor(self._icon_color)
        pen.setWidthF(1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        x, y = center.x(), center.y()

        if name == "client":
            painter.drawEllipse(QPointF(x, y - 4), 3, 3)
            painter.drawArc(int(x - 6), int(y), 12, 8, 20 * 16, 140 * 16)
        elif name == "products":
            painter.drawRoundedRect(x - 7, y - 7, 14, 14, 2.5, 2.5)
            painter.drawLine(QPointF(x - 4, y - 2.5), QPointF(x + 4, y - 2.5))
            painter.drawLine(QPointF(x - 4, y + 1), QPointF(x + 4, y + 1))
            painter.drawLine(QPointF(x - 4, y + 4.5), QPointF(x + 1, y + 4.5))
        elif name == "inventory":
            painter.drawRoundedRect(x - 7, y - 5.5, 14, 11, 2, 2)
            painter.drawLine(QPointF(x - 4, y - 5.5), QPointF(x - 4, y - 8))
            painter.drawLine(QPointF(x - 4, y - 8), QPointF(x + 4, y - 8))
            painter.drawLine(QPointF(x + 4, y - 8), QPointF(x + 4, y - 5.5))
            painter.drawLine(QPointF(x - 2.5, y), QPointF(x + 2.5, y))
        elif name == "reports":
            painter.drawRoundedRect(x - 7, y - 7, 14, 14, 2, 2)
            painter.drawLine(QPointF(x - 4, y + 4), QPointF(x - 4, y))
            painter.drawLine(QPointF(x, y + 4), QPointF(x, y - 3))
            painter.drawLine(QPointF(x + 4, y + 4), QPointF(x + 2.5, y + 1))
        elif name == "enter":
            painter.drawLine(QPointF(x - 7, y), QPointF(x + 3, y))
            painter.drawLine(QPointF(x + 3, y), QPointF(x - 0.5, y - 3.5))
            painter.drawLine(QPointF(x + 3, y), QPointF(x - 0.5, y + 3.5))
            painter.drawLine(QPointF(x + 3, y), QPointF(x + 7, y))
        elif name == "add":
            painter.drawLine(QPointF(x - 5.5, y), QPointF(x + 5.5, y))
            painter.drawLine(QPointF(x, y - 5.5), QPointF(x, y + 5.5))
        elif name == "search":
            painter.drawEllipse(QPointF(x - 2, y - 2), 5, 5)
            painter.drawLine(QPointF(x + 2, y + 2), QPointF(x + 6.5, y + 6.5))
        elif name == "wholesale":
            path = QPainterPath()
            path.moveTo(x, y - 7); path.lineTo(x + 6.5, y); path.lineTo(x, y + 7)
            path.lineTo(x - 6.5, y); path.closeSubpath(); painter.drawPath(path)
            painter.drawEllipse(QPointF(x, y), 1.2, 1.2)
        elif name in ("cash_in", "cash_out"):
            d = -1 if name == "cash_in" else 1
            painter.drawRoundedRect(x - 7, y - 7, 14, 14, 2, 2)
            painter.drawLine(QPointF(x, y - 6 * d), QPointF(x, y + 5 * d))
            painter.drawLine(QPointF(x, y + 5 * d), QPointF(x - 3.5, y + 1.5 * d))
            painter.drawLine(QPointF(x, y + 5 * d), QPointF(x + 3.5, y + 1.5 * d))
        elif name == "delete":
            painter.drawLine(QPointF(x - 6, y - 5), QPointF(x + 6, y + 5))
            painter.drawLine(QPointF(x + 6, y - 5), QPointF(x - 6, y + 5))
        elif name == "switch":
            painter.drawLine(QPointF(x - 7, y - 3), QPointF(x + 5, y - 3))
            painter.drawLine(QPointF(x + 5, y - 3), QPointF(x + 2, y - 6))
            painter.drawLine(QPointF(x + 5, y - 3), QPointF(x + 2, y))
            painter.drawLine(QPointF(x + 7, y + 3), QPointF(x - 5, y + 3))
            painter.drawLine(QPointF(x - 5, y + 3), QPointF(x - 2, y))
            painter.drawLine(QPointF(x - 5, y + 3), QPointF(x - 2, y + 6))
        elif name == "pending":
            painter.drawEllipse(QPointF(x, y), 6.5, 6.5)
            painter.drawLine(QPointF(x, y), QPointF(x, y - 4))
            painter.drawLine(QPointF(x, y), QPointF(x + 3.2, y + 2.2))
        elif name == "print":
            painter.drawRoundedRect(x - 6.5, y - 2, 13, 8, 2, 2)
            painter.drawRoundedRect(x - 5, y - 7, 10, 7, 1.5, 1.5)
            painter.drawLine(QPointF(x - 4, y + 6), QPointF(x + 4, y + 6))
        painter.restore()

    def set_variant(self, variant):
        self._variant = variant
        self.update()

    def variant(self):
        return self._variant

    # =============================================================
    # Special Estado-button sparkle animation
    # =============================================================

    def _advance_sparkles(self):
        if self.objectName() not in (
            "stateGlassButton",
            "timelineGlassButton",
        ):
            return

        self._sparkle_phase += 0.22
        self.update()

    # =============================================================
    # Interaction
    # =============================================================

    def enterEvent(self, event):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(1.0)

        self._hover_animation.start()

        if (
            self.objectName() in (
                "stateGlassButton",
                "timelineGlassButton",
            )
            and self.isEnabled()
        ):
            self._sparkle_timer.start()

        super().enterEvent(event)

    def leaveEvent(self, event):
        if self.objectName() in (
            "stateGlassButton",
            "timelineGlassButton",
        ):
            self._sparkle_timer.stop()

        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(0.0)

        self._hover_animation.start()

        self._mouse_position = QPointF(
            -1000,
            -1000,
        )

        # The click flash is transient. Leaving the button must never
        # leave a purple glow painted on the control.
        self._glow_animation.stop()
        self._glow_animation.setStartValue(
            self._glow_progress
        )
        self._glow_animation.setEndValue(0.0)
        self._glow_animation.start()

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

            self._press_animation.setEndValue(1.0)

            self._press_animation.start()

            # Internal glass illumination.
            self._glow_animation.stop()

            self._glow_animation.setStartValue(0.0)
            self._glow_animation.setEndValue(1.0)

            self._glow_animation.start()

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._press_animation.stop()

        self._press_animation.setStartValue(
            self._press_progress
        )

        self._press_animation.setEndValue(0.0)

        self._press_animation.start()

        # The purple illumination is only click feedback, never a
        # persistent selected state.
        self._glow_animation.stop()
        self._glow_animation.setStartValue(
            self._glow_progress
        )
        self._glow_animation.setEndValue(0.0)
        self._glow_animation.start()

        super().mouseReleaseEvent(event)

    # =============================================================
    # Colors
    # =============================================================

    def _colors(self):
        if self._variant == self.PRIMARY:
            return {
                "top": QColor(164, 116, 219, 205),
                "middle": QColor(139, 88, 199, 188),
                "bottom": QColor(112, 66, 168, 180),
                "border": QColor(255, 255, 255, 125),
                "inner": QColor(255, 255, 255, 58),
                "text": QColor(255, 255, 255, 255),
            }

        if self._variant == self.SUCCESS:
            return {
                "top": QColor(226, 250, 235, 190),
                "middle": QColor(199, 240, 214, 175),
                "bottom": QColor(168, 226, 188, 160),
                "border": QColor(255, 255, 255, 185),
                "inner": QColor(255, 255, 255, 82),
                "text": QColor(38, 111, 67, 255),
            }

        if self._variant == self.DANGER:
            return {
                "top": QColor(156, 73, 91, 190),
                "middle": QColor(132, 54, 73, 178),
                "bottom": QColor(105, 39, 56, 165),
                "border": QColor(255, 255, 255, 145),
                "inner": QColor(255, 255, 255, 70),
                "text": QColor(255, 244, 247, 255),
            }

        if self._variant == self.OUTLINE:
            return {
                "top": QColor(255, 255, 255, 125),
                "middle": QColor(255, 255, 255, 98),
                "bottom": QColor(242, 237, 249, 88),
                "border": QColor(105, 91, 122, 135),
                "inner": QColor(255, 255, 255, 72),
                "text": QColor(76, 58, 91, 255),
            }

        if self._variant == self.GHOST:
            return {
                "top": QColor(255, 255, 255, 120),
                "middle": QColor(255, 255, 255, 92),
                "bottom": QColor(242, 237, 249, 82),
                "border": QColor(255, 255, 255, 150),
                "inner": QColor(255, 255, 255, 70),
                "text": QColor(91, 70, 111, 255),
            }

        return {
            "top": QColor(255, 255, 255, 178),
            "middle": QColor(250, 247, 253, 158),
            "bottom": QColor(230, 221, 240, 145),
            "border": QColor(255, 255, 255, 175),
            "inner": QColor(255, 255, 255, 78),
            "text": QColor(76, 58, 91, 255),
        }

    # =============================================================
    # Paint
    # =============================================================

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

        # ---------------------------------------------------------
        # Extremely subtle physical lift.
        # ---------------------------------------------------------

        lift = hover * 0.8
        sink = press * 0.7

        body = rect.adjusted(
            5,
            5 - lift + sink,
            -5,
            -5 + lift - sink,
        )

        radius = body.height() / 2.0

        # ---------------------------------------------------------
        # Soft floating shadow.
        # ---------------------------------------------------------

        shadow = body.adjusted(
            1,
            2.5,
            -1,
            3.5,
        )

        shadow_path = QPainterPath()

        shadow_path.addRoundedRect(
            shadow,
            radius,
            radius,
        )

        shadow_alpha = int(
            14 + hover * 7 - press * 4
        )

        painter.fillPath(
            shadow_path,
            QColor(
                56,
                42,
                70,
                shadow_alpha,
            ),
        )

        # ---------------------------------------------------------
        # Main glass body.
        # ---------------------------------------------------------

        colors = self._colors()

        if not self.isEnabled():
            hover = 0.0
            press = 0.0
            glow = 0.0

            for key in ("top", "middle", "bottom", "border", "inner", "text"):
                color = colors[key]
                color.setAlpha(
                    int(color.alpha() * 0.42)
                )

        gradient = QLinearGradient(
            QPointF(
                0,
                body.top(),
            ),
            QPointF(
                0,
                body.bottom(),
            ),
        )

        gradient.setColorAt(
            0.0,
            colors["top"],
        )

        gradient.setColorAt(
            0.46,
            colors["middle"],
        )

        gradient.setColorAt(
            1.0,
            colors["bottom"],
        )

        body_path = QPainterPath()

        body_path.addRoundedRect(
            body,
            radius,
            radius,
        )

        painter.fillPath(
            body_path,
            gradient,
        )

        # ---------------------------------------------------------
        # Hover illumination.
        # This follows the pointer instead of simply changing color.
        # ---------------------------------------------------------

        if hover > 0.0:
            glow_center = self._mouse_position

            if glow_center.x() < -500:
                glow_center = QPointF(
                    body.center().x(),
                    body.center().y(),
                )

            glow_radius = max(
                body.width(),
                body.height(),
            ) * 0.72

            hover_glow = QRadialGradient(
                glow_center,
                glow_radius,
            )

            if self._variant == self.PRIMARY:
                glow_color = QColor(
                    255,
                    255,
                    255,
                    int(72 * hover),
                )
            elif self._variant == self.SUCCESS:
                glow_color = QColor(
                    145,
                    232,
                    173,
                    int(92 * hover),
                )
            elif self._variant == self.DANGER:
                glow_color = QColor(
                    215,
                    119,
                    141,
                    int(92 * hover),
                )
            else:
                glow_color = QColor(
                    184,
                    137,
                    224,
                    int(92 * hover),
                )

            hover_glow.setColorAt(
                0.0,
                glow_color,
            )

            hover_glow.setColorAt(
                0.34,
                QColor(
                    255,
                    255,
                    255,
                    int(24 * hover),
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
                body_path,
                hover_glow,
            )

            # Purple hover edge so white buttons have a clear
            # visual state even on the light glass canvas.
            painter.setPen(
                QColor(
                    154,
                    105,
                    205,
                    int(115 * hover),
                )
            )
            painter.drawPath(body_path)

        # ---------------------------------------------------------
        # Click illumination.
        # A short internal flash replaces the old "button drops".
        # ---------------------------------------------------------

        if glow > 0.0:
            glow_center = self._mouse_position

            if glow_center.x() < -500:
                glow_center = QPointF(
                    body.center().x(),
                    body.center().y(),
                )

            press_glow = QRadialGradient(
                glow_center,
                body.width() * 0.58,
            )

            press_glow.setColorAt(
                0.0,
                QColor(
                    214,
                    181,
                    240,
                    int(155 * glow),
                ),
            )

            press_glow.setColorAt(
                0.32,
                QColor(
                    181,
                    132,
                    220,
                    int(72 * glow),
                ),
            )

            press_glow.setColorAt(
                1.0,
                QColor(
                    255,
                    255,
                    255,
                    0,
                ),
            )

            painter.fillPath(
                body_path,
                press_glow,
            )

            painter.setPen(
                QColor(
                    139,
                    88,
                    199,
                    int(145 * glow),
                )
            )
            painter.drawPath(body_path)

        # ---------------------------------------------------------
        # Top glass reflection.
        # ---------------------------------------------------------

        reflection = body.adjusted(
            1.2,
            1.2,
            -1.2,
            -body.height() * 0.52,
        )

        reflection_path = QPainterPath()

        reflection_path.addRoundedRect(
            reflection,
            radius - 1,
            radius - 1,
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
                int(72 + hover * 32),
            ),
        )

        reflection_gradient.setColorAt(
            0.42,
            QColor(
                255,
                255,
                255,
                int(24 + hover * 12),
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
        # Very subtle edge.
        # ---------------------------------------------------------

        painter.setPen(
            colors["border"]
        )

        painter.drawPath(
            body_path
        )

        # ---------------------------------------------------------
        # State-button sparkles.
        # A white glass button gets a small purple constellation
        # that wakes up on hover without changing the base system.
        # ---------------------------------------------------------

        if self.objectName() == "stateGlassButton":
            sparkle_points = (
                QPointF(body.left() + 14, body.top() + 8),
                QPointF(body.right() - 14, body.bottom() - 8),
                QPointF(body.right() - 23, body.top() + 10),
                QPointF(body.left() + 23, body.bottom() - 10),
            )

            for index, point in enumerate(sparkle_points):
                # Each light has its own phase, so they twinkle
                # independently like tiny tree lights.
                wave = (
                    0.5
                    + 0.5
                    * math.sin(
                        self._sparkle_phase
                        + index * 1.65
                    )
                )

                brightness = hover * wave
                sparkle_alpha = int(
                    48 + 205 * brightness
                )

                sparkle_pen = QColor(
                    139,
                    88,
                    199,
                    sparkle_alpha,
                )

                painter.setPen(sparkle_pen)
                painter.setBrush(
                    QColor(
                        190,
                        145,
                        232,
                        int(45 * brightness),
                    )
                )

                size = (
                    1.2
                    + 2.7 * brightness
                )

                painter.drawEllipse(
                    point,
                    max(0.8, size * 0.34),
                    max(0.8, size * 0.34),
                )

                painter.drawLine(
                    QPointF(
                        point.x() - size,
                        point.y(),
                    ),
                    QPointF(
                        point.x() + size,
                        point.y(),
                    ),
                )
                painter.drawLine(
                    QPointF(
                        point.x(),
                        point.y() - size,
                    ),
                    QPointF(
                        point.x(),
                        point.y() + size,
                    ),
                )

        # ---------------------------------------------------------
        # Timeline-button animation.
        # A tiny vertical glass rail travels inside the button,
        # making the purpose readable even before the label is read.
        # ---------------------------------------------------------

        if self.objectName() == "timelineGlassButton":
            rail_x = body.left() + 15
            rail_top = body.top() + 9
            rail_bottom = body.bottom() - 9

            painter.setPen(
                QColor(
                    139,
                    88,
                    199,
                    int(105 + 75 * hover),
                )
            )
            painter.drawLine(
                QPointF(rail_x, rail_top),
                QPointF(rail_x, rail_bottom),
            )

            for index, fraction in enumerate((0.0, 0.5, 1.0)):
                y = (
                    rail_top
                    + fraction
                    * (rail_bottom - rail_top)
                )

                wave = (
                    0.5
                    + 0.5
                    * math.sin(
                        self._sparkle_phase
                        + index * 1.8
                    )
                )

                pulse = hover * wave
                radius = 2.1 + 1.5 * pulse

                painter.setPen(
                    QColor(
                        139,
                        88,
                        199,
                        int(145 + 80 * pulse),
                    )
                )
                painter.setBrush(
                    QColor(
                        205,
                        171,
                        236,
                        int(105 + 90 * pulse),
                    )
                )
                painter.drawEllipse(
                    QPointF(rail_x, y),
                    radius,
                    radius,
                )

        # ---------------------------------------------------------
        # Icon + text.
        # ---------------------------------------------------------

        painter.setFont(self.font())
        metrics = QFontMetrics(self.font())
        text_width = metrics.horizontalAdvance(self.text())
        icon_width = 18 if self._icon_symbol else 0
        gap = 7 if self._icon_symbol and self.text() else 0
        total_width = icon_width + gap + text_width
        start_x = body.center().x() - total_width / 2.0

        if self._icon_symbol:
            self._paint_icon(
                painter,
                QPointF(start_x + icon_width / 2.0, body.center().y()),
                self._icon_symbol,
            )
            start_x += icon_width + gap

        painter.setPen(colors["text"])
        painter.drawText(
            int(start_x),
            int(body.top()),
            max(0, int(text_width)),
            int(body.height()),
            Qt.AlignmentFlag.AlignCenter,
            self.text(),
        )

        painter.end()