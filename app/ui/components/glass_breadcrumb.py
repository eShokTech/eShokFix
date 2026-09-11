from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QWidget,
)


class GlassBreadcrumb(QWidget):
    """
    Quiet Glass breadcrumb for eShokFix.

    Visual navigation hierarchy only.
    No business logic.
    """

    def __init__(
        self,
        items=None,
        parent=None,
    ):
        super().__init__(parent)

        self._items = list(items or [])

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setMinimumHeight(40)

        self._build_ui()

    # =============================================================
    # UI
    # =============================================================

    def _build_ui(self):
        layout = QHBoxLayout(self)

        layout.setContentsMargins(
            12,
            4,
            12,
            4,
        )

        layout.setSpacing(7)

        self._layout = layout

        self._rebuild()

    def _rebuild(self):
        while self._layout.count():
            item = self._layout.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        for index, text in enumerate(self._items):
            label = QLabel(
                str(text),
                self,
            )

            label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents,
                True,
            )

            if index == len(self._items) - 1:
                label.setStyleSheet(
                    """
                    QLabel {
                        color: rgb(76, 58, 91);
                        background: transparent;
                        font-family: "Segoe UI";
                        font-size: 12px;
                        font-weight: 600;
                    }
                    """
                )
            else:
                label.setStyleSheet(
                    """
                    QLabel {
                        color: rgba(99, 63, 160, 150);
                        background: transparent;
                        font-family: "Segoe UI";
                        font-size: 12px;
                        font-weight: 400;
                    }
                    """
                )

            self._layout.addWidget(label)

            if index < len(self._items) - 1:
                separator = QLabel(
                    "›",
                    self,
                )

                separator.setAttribute(
                    Qt.WidgetAttribute.WA_TransparentForMouseEvents,
                    True,
                )

                separator.setStyleSheet(
                    """
                    QLabel {
                        color: rgba(164, 116, 219, 150);
                        background: transparent;
                        font-family: "Segoe UI";
                        font-size: 14px;
                        font-weight: 400;
                    }
                    """
                )

                self._layout.addWidget(
                    separator
                )

        self._layout.addStretch()

    # =============================================================
    # Public API
    # =============================================================

    def set_items(self, items):
        self._items = list(items or [])
        self._rebuild()

    def items(self):
        return list(self._items)

    def add_item(self, text):
        self._items.append(str(text))
        self._rebuild()

    def clear(self):
        self._items.clear()
        self._rebuild()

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

        radius = 13.0

        path = QPainterPath()

        path.addRoundedRect(
            surface,
            radius,
            radius,
        )

        # =========================================================
        # Quiet Glass surface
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
                165,
            ),
        )

        gradient.setColorAt(
            0.5,
            QColor(
                252,
                249,
                254,
                145,
            ),
        )

        gradient.setColorAt(
            1.0,
            QColor(
                242,
                236,
                248,
                118,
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
                52,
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
        # Fine Glass border
        # =========================================================

        painter.setPen(
            QColor(
                255,
                255,
                255,
                155,
            )
        )

        painter.drawPath(
            path
        )

        # =========================================================
        # Inner edge
        # =========================================================

        inner = surface.adjusted(
            1.1,
            1.1,
            -1.1,
            -1.1,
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
                42,
            )
        )

        painter.drawPath(
            inner_path
        )

        painter.end()