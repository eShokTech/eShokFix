from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget


class AppCanvas(QWidget):
    """
    Ambient visual canvas for eShokFix.

    The background provides enough variation for translucent controls
    to react to light without becoming visually noisy.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setAttribute(
            Qt.WidgetAttribute.WA_OpaquePaintEvent,
            True,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_StyledBackground,
            False,
        )

        self.setMinimumSize(
            760,
            520,
        )

    def paintEvent(self, event):
        del event

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = QRectF(
            self.rect()
        )

        # ---------------------------------------------------------
        # Base
        # ---------------------------------------------------------

        base = QLinearGradient(
            QPointF(
                0,
                0,
            ),
            QPointF(
                0,
                rect.height(),
            ),
        )

        base.setColorAt(
            0.0,
            QColor("#F7F4FB"),
        )

        base.setColorAt(
            0.45,
            QColor("#FAF9FC"),
        )

        base.setColorAt(
            1.0,
            QColor("#F0EDF5"),
        )

        painter.fillRect(
            rect,
            base,
        )

        # ---------------------------------------------------------
        # Large, very soft purple atmosphere.
        # ---------------------------------------------------------

        purple = QRadialGradient(
            QPointF(
                rect.width() * 0.88,
                rect.height() * 0.10,
            ),
            max(
                rect.width(),
                rect.height(),
            ) * 0.66,
        )

        purple.setColorAt(
            0.0,
            QColor(
                166,
                119,
                218,
                34,
            ),
        )

        purple.setColorAt(
            0.35,
            QColor(
                166,
                119,
                218,
                15,
            ),
        )

        purple.setColorAt(
            1.0,
            QColor(
                166,
                119,
                218,
                0,
            ),
        )

        painter.fillRect(
            rect,
            purple,
        )

        # ---------------------------------------------------------
        # Tiny violet counter-light.
        # ---------------------------------------------------------

        violet = QRadialGradient(
            QPointF(
                rect.width() * 0.04,
                rect.height() * 0.88,
            ),
            max(
                rect.width(),
                rect.height(),
            ) * 0.48,
        )

        violet.setColorAt(
            0.0,
            QColor(
                142,
                101,
                195,
                20,
            ),
        )

        violet.setColorAt(
            0.45,
            QColor(
                142,
                101,
                195,
                7,
            ),
        )

        violet.setColorAt(
            1.0,
            QColor(
                142,
                101,
                195,
                0,
            ),
        )

        painter.fillRect(
            rect,
            violet,
        )

        # ---------------------------------------------------------
        # Clean central light.
        # ---------------------------------------------------------

        center = QRadialGradient(
            QPointF(
                rect.width() * 0.48,
                rect.height() * 0.40,
            ),
            max(
                rect.width(),
                rect.height(),
            ) * 0.60,
        )

        center.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                125,
            ),
        )

        center.setColorAt(
            0.42,
            QColor(
                255,
                255,
                255,
                52,
            ),
        )

        center.setColorAt(
            1.0,
            QColor(
                255,
                255,
                255,
                0,
            ),
        )

        painter.fillRect(
            rect,
            center,
        )

        painter.end()