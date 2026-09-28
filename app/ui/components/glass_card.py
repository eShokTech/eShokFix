from PySide6.QtCore import QPointF, Qt, QRectF
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import QFrame


class GlassCard(QFrame):
    """
    Premium content surface for eShokFix.

    Cards are intentionally quieter than interactive Liquid Glass
    controls. They provide hierarchy without competing with content.
    """

    def __init__(
        self,
        parent=None,
        radius=22,
        shadow=True,
        tint="soft",
    ):
        super().__init__(parent)

        self._radius = float(radius)
        self._shadow = bool(shadow)
        self._tint = tint

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setAutoFillBackground(False)

    def set_radius(self, radius):
        self._radius = float(radius)
        self.update()

    def radius(self):
        return self._radius

    def set_tint(self, tint):
        self._tint = tint
        self.update()

    def tint(self):
        return self._tint

    def _colors(self):
        if self._tint == "purple":
            return (
                QColor(250, 247, 253, 220),
                QColor(246, 241, 251, 210),
                QColor(240, 232, 248, 198),
            )

        if self._tint == "clear":
            return (
                QColor(255, 255, 255, 138),
                QColor(255, 255, 255, 120),
                QColor(248, 245, 251, 108),
            )

        return (
            QColor(255, 255, 255, 224),
            QColor(252, 250, 254, 215),
            QColor(246, 242, 250, 202),
        )

    def paintEvent(self, event):
        del event

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = QRectF(self.rect())

        surface = rect.adjusted(
            3,
            4,
            -3,
            -4,
        )

        radius = self._radius

        # ---------------------------------------------------------
        # Very soft ambient shadow.
        # ---------------------------------------------------------

        if self._shadow:
            shadow = surface.adjusted(
                1,
                3,
                -1,
                5,
            )

            shadow_path = QPainterPath()

            shadow_path.addRoundedRect(
                shadow,
                radius,
                radius,
            )

            painter.fillPath(
                shadow_path,
                QColor(
                    54,
                    39,
                    69,
                    13,
                ),
            )

        # ---------------------------------------------------------
        # 3D ambient shadow: multiple translucent layers create
        # depth without QGraphicsEffect, keeping custom painting stable.
        # ---------------------------------------------------------

        if self._shadow:
            for offset, alpha in ((6, 9), (4, 12), (2, 15)):
                shadow_rect = surface.translated(0, offset)
                shadow_path = QPainterPath()
                shadow_path.addRoundedRect(shadow_rect, radius, radius)
                painter.fillPath(shadow_path, QColor(69, 47, 92, alpha))

        # ---------------------------------------------------------
        # Surface.
        # ---------------------------------------------------------

        top, middle, bottom = self._colors()

        gradient = QLinearGradient(
            QPointF(
                surface.left(),
                surface.top(),
            ),
            QPointF(
                surface.left(),
                surface.bottom(),
            ),
        )

        gradient.setColorAt(
            0.0,
            top,
        )

        gradient.setColorAt(
            0.5,
            middle,
        )

        gradient.setColorAt(
            1.0,
            bottom,
        )

        surface_path = QPainterPath()

        surface_path.addRoundedRect(
            surface,
            radius,
            radius,
        )

        painter.fillPath(
            surface_path,
            gradient,
        )

        # ---------------------------------------------------------
        # Very restrained upper light.
        # ---------------------------------------------------------

        highlight = surface.adjusted(
            1,
            1,
            -1,
            -surface.height() * 0.64,
        )

        highlight_path = QPainterPath()

        highlight_path.addRoundedRect(
            highlight,
            radius - 1,
            radius - 1,
        )

        highlight_gradient = QLinearGradient(
            QPointF(
                0,
                highlight.top(),
            ),
            QPointF(
                0,
                highlight.bottom(),
            ),
        )

        highlight_gradient.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                42,
            ),
        )

        highlight_gradient.setColorAt(
            1.0,
            QColor(
                255,
                255,
                255,
                0,
            ),
        )

        painter.fillPath(
            highlight_path,
            highlight_gradient,
        )

        # ---------------------------------------------------------
        # Fine border.
        # ---------------------------------------------------------

        if self.property("dark_border"):
            painter.setPen(QColor(112, 91, 132, 105))
        elif self._tint == "purple":
            painter.setPen(QColor(151, 112, 190, 155))
        else:
            # Soft lilac glass edge, visible enough to separate nested
            # white surfaces without becoming a purple outline.
            painter.setPen(QColor(178, 145, 213, 105))

        painter.drawPath(
            surface_path
        )

        # ---------------------------------------------------------
        # Very subtle inner edge.
        # ---------------------------------------------------------

        inner = surface.adjusted(
            1.2,
            1.2,
            -1.2,
            -1.2,
        )

        inner_path = QPainterPath()

        inner_path.addRoundedRect(
            inner,
            max(1, radius - 1),
            max(1, radius - 1),
        )

        painter.setPen(
            QColor(
                210,
                197,
                222,
                48,
            )
        )

        painter.drawPath(
            inner_path
        )

        painter.end()