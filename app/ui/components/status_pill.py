from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import QSizePolicy, QWidget


class StatusPill(QWidget):
    """
    BurbujasGlass de estado para eShokFix.

    Componente puramente visual.
    No contiene lógica de negocio.
    """

    REGISTERED = "REGISTRADO"
    IN_PROGRESS = "EN PROCESO"
    DELIVERED = "ENTREGADO"
    QUOTE = "COTIZACIÓN"
    PENDING = "PENDIENTE"
    PAID = "LIQUIDADO"
    WARRANTY_ACTIVE = "GARANTÍA ACTIVA"
    WARRANTY_EXPIRED = "GARANTÍA VENCIDA"

    _STATUS_STYLES = {
        REGISTERED: {
            "background": (234, 247, 240, 210),
            "border": (66, 168, 121, 105),
            "text": (47, 126, 88, 255),
        },
        IN_PROGRESS: {
            "background": (244, 238, 251, 215),
            "border": (147, 103, 207, 110),
            "text": (99, 63, 160, 255),
        },
        DELIVERED: {
            "background": (238, 229, 250, 215),
            "border": (120, 80, 184, 115),
            "text": (91, 59, 145, 255),
        },
        QUOTE: {
            "background": (237, 243, 251, 215),
            "border": (98, 137, 199, 105),
            "text": (70, 104, 160, 255),
        },
        PENDING: {
            "background": (252, 244, 229, 215),
            "border": (212, 154, 58, 105),
            "text": (153, 105, 37, 255),
        },
        PAID: {
            "background": (234, 247, 240, 210),
            "border": (66, 168, 121, 105),
            "text": (47, 126, 88, 255),
        },
        WARRANTY_ACTIVE: {
            "background": (234, 247, 240, 210),
            "border": (66, 168, 121, 105),
            "text": (47, 126, 88, 255),
        },
        WARRANTY_EXPIRED: {
            "background": (238, 229, 250, 210),
            "border": (120, 80, 184, 105),
            "text": (91, 59, 145, 255),
        },
    }

    def __init__(
        self,
        status: str,
        parent=None,
    ):
        super().__init__(parent)

        self._status = str(
            status
        ).strip().upper()

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed,
        )

        self.setFixedHeight(30)

        self._update_size()

    def _font(self):
        font = QFont(
            "Segoe UI",
            10,
        )

        font.setWeight(
            QFont.Weight.DemiBold
        )

        return font

    def _update_size(self):
        font = self._font()

        metrics = QFontMetrics(font)

        text_width = metrics.horizontalAdvance(
            self._status
        )

        # Generous breathing room around the text.
        horizontal_padding = 30

        self.setFixedWidth(
            max(
                82,
                text_width + horizontal_padding,
            )
        )

    def status(self):
        return self._status

    def set_status(
        self,
        status: str,
    ):
        self._status = str(
            status
        ).strip().upper()

        self._update_size()
        self.update()

    def paintEvent(self, event):
        del event

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        style = self._STATUS_STYLES.get(
            self._status,
            {
                "background": (
                    248,
                    246,
                    250,
                    215,
                ),
                "border": (
                    216,
                    199,
                    239,
                    105,
                ),
                "text": (
                    70,
                    62,
                    82,
                    255,
                ),
            },
        )

        rect = self.rect().adjusted(
            1,
            1,
            -1,
            -1,
        )

        radius = rect.height() / 2

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        # Glass base
        painter.fillPath(
            path,
            QColor(
                *style["background"]
            ),
        )

        # Fine glass border
        painter.setPen(
            QColor(
                *style["border"]
            )
        )

        painter.drawPath(
            path
        )

        # Subtle upper glass reflection
        reflection_rect = rect.adjusted(
            1,
            1,
            -1,
            -int(rect.height() * 0.48),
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
                34,
            ),
        )

        # Text
        font = self._font()

        painter.setFont(
            font
        )

        painter.setPen(
            QColor(
                *style["text"]
            )
        )

        text_rect = rect.adjusted(
            15,
            0,
            -15,
            0,
        )

        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignCenter,
            self._status,
        )

        painter.end()