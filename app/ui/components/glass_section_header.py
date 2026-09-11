from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QLabel,
    QVBoxLayout,
    QWidget,
)


class GlassSectionHeader(QWidget):
    """
    Quiet Glass section header for eShokFix.

    Visual hierarchy only.
    No business logic.
    """

    def __init__(
        self,
        title="",
        subtitle="",
        parent=None,
    ):
        super().__init__(parent)

        self._title = title
        self._subtitle = subtitle

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setMinimumHeight(62)

        self._build_ui()

    # =============================================================
    # UI
    # =============================================================

    def _build_ui(self):
        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            22,
            9,
            18,
            9,
        )

        layout.setSpacing(2)

        self._title_label = QLabel(
            self._title,
            self,
        )

        self._title_label.setStyleSheet(
            """
            QLabel {
                color: rgb(70, 50, 86);
                background: transparent;
                font-family: "Segoe UI";
                font-size: 17px;
                font-weight: 600;
            }
            """
        )

        self._title_label.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )

        layout.addWidget(
            self._title_label
        )

        self._subtitle_label = QLabel(
            self._subtitle,
            self,
        )

        self._subtitle_label.setStyleSheet(
            """
            QLabel {
                color: rgba(99, 63, 160, 175);
                background: transparent;
                font-family: "Segoe UI";
                font-size: 11px;
                font-weight: 400;
            }
            """
        )

        self._subtitle_label.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )

        self._subtitle_label.setVisible(
            bool(self._subtitle)
        )

        layout.addWidget(
            self._subtitle_label
        )

    # =============================================================
    # Public API
    # =============================================================

    def set_title(self, title):
        self._title = str(title)

        self._title_label.setText(
            self._title
        )

    def title(self):
        return self._title

    def set_subtitle(self, subtitle):
        self._subtitle = str(subtitle)

        self._subtitle_label.setText(
            self._subtitle
        )

        self._subtitle_label.setVisible(
            bool(self._subtitle)
        )

    def subtitle(self):
        return self._subtitle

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

        surface = rect.adjusted(
            3,
            3,
            -3,
            -3,
        )

        radius = 16.0

        path = QPainterPath()

        path.addRoundedRect(
            surface,
            radius,
            radius,
        )

        # =========================================================
        # Glass surface
        # =========================================================

        gradient = QLinearGradient(
            surface.left(),
            surface.top(),
            surface.left(),
            surface.bottom(),
        )

        gradient.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                175,
            ),
        )

        gradient.setColorAt(
            0.48,
            QColor(
                252,
                249,
                254,
                155,
            ),
        )

        gradient.setColorAt(
            1.0,
            QColor(
                240,
                233,
                248,
                125,
            ),
        )

        painter.fillPath(
            path,
            gradient,
        )

        # =========================================================
        # Upper reflection
        # =========================================================

        reflection = surface.adjusted(
            1,
            1,
            -1,
            -surface.height() * 0.50,
        )

        reflection_path = QPainterPath()

        reflection_path.addRoundedRect(
            reflection,
            radius - 1,
            radius - 1,
        )

        reflection_gradient = QLinearGradient(
            0,
            reflection.top(),
            0,
            reflection.bottom(),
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

        # =========================================================
        # Fine outer border
        # =========================================================

        painter.setPen(
            QColor(
                255,
                255,
                255,
                175,
            )
        )

        painter.drawPath(
            path
        )

        # =========================================================
        # Inner edge
        # =========================================================

        inner = surface.adjusted(
            1.2,
            1.2,
            -1.2,
            -1.2,
        )

        inner_path = QPainterPath()

        inner_path.addRoundedRect(
            inner,
            radius - 1,
            radius - 1,
        )

        painter.setPen(
            QColor(
                210,
                197,
                222,
                58,
            )
        )

        painter.drawPath(
            inner_path
        )

        # =========================================================
        # Purple section accent
        # =========================================================

        accent_x = surface.left() + 8
        accent_top = surface.top() + 13
        accent_bottom = surface.bottom() - 13

        accent = QPainterPath()

        accent.addRoundedRect(
            accent_x,
            accent_top,
            3,
            max(
                8,
                accent_bottom - accent_top,
            ),
            1.5,
            1.5,
        )

        accent_gradient = QLinearGradient(
            accent_x,
            accent_top,
            accent_x,
            accent_bottom,
        )

        accent_gradient.setColorAt(
            0.0,
            QColor(
                164,
                116,
                219,
                225,
            ),
        )

        accent_gradient.setColorAt(
            1.0,
            QColor(
                112,
                66,
                168,
                195,
            ),
        )

        painter.fillPath(
            accent,
            accent_gradient,
        )

        painter.end()