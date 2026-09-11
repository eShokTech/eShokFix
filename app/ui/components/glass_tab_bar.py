from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QWidget,
)


class GlassTabBar(QWidget):
    """
    Glass tab bar for eShokFix.

    Visual navigation only.
    No business logic.
    """

    def __init__(
        self,
        tabs=None,
        parent=None,
    ):
        super().__init__(parent)

        self._tabs = list(tabs or [])
        self._buttons = []
        self._active_index = 0 if self._tabs else -1

        self._hover_progress = {}
        self._active_progress = {}

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setMinimumHeight(46)

        self._build_ui()

    def _build_ui(self):
        layout = QHBoxLayout(self)

        layout.setContentsMargins(
            4,
            4,
            4,
            4,
        )

        layout.setSpacing(4)

        self._layout = layout

        self._rebuild()

    def _rebuild(self):
        while self._layout.count():
            item = self._layout.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        self._buttons.clear()
        self._hover_progress.clear()
        self._active_progress.clear()

        for index, text in enumerate(self._tabs):
            button = QPushButton(
                str(text),
                self,
            )

            button.setCursor(
                Qt.CursorShape.PointingHandCursor
            )

            button.setFocusPolicy(
                Qt.FocusPolicy.NoFocus
            )

            button.setMouseTracking(True)

            button.setMinimumHeight(38)

            button.setFont(
                QFont(
                    "Segoe UI",
                    10,
                    QFont.Weight.DemiBold,
                )
            )

            button.setStyleSheet(
                """
                QPushButton {
                    background: transparent;
                    border: none;
                    padding: 0 16px;
                    color: rgb(91, 70, 111);
                }

                QPushButton:hover {
                    background: transparent;
                }

                QPushButton:pressed {
                    background: transparent;
                }
                """
            )

            self._hover_progress[index] = 0.0
            self._active_progress[index] = (
                1.0 if index == self._active_index else 0.0
            )

            button.enterEvent = (
                lambda event, i=index:
                self._button_enter(i, event)
            )

            button.leaveEvent = (
                lambda event, i=index:
                self._button_leave(i, event)
            )

            button.clicked.connect(
                lambda checked=False, i=index:
                self._set_active(i)
            )

            self._buttons.append(button)

            self._layout.addWidget(
                button
            )

        self._layout.addStretch()

        self.update()

    def _button_enter(self, index, event):
        self._hover_progress[index] = 1.0

        self.update()

        QWidget.enterEvent(
            self._buttons[index],
            event,
        )

    def _button_leave(self, index, event):
        self._hover_progress[index] = 0.0

        self.update()

        QWidget.leaveEvent(
            self._buttons[index],
            event,
        )

    def _set_active(self, index):
        if index < 0 or index >= len(self._tabs):
            return

        previous = self._active_index

        self._active_index = index

        if previous >= 0:
            self._active_progress[previous] = 0.0

        self._active_progress[index] = 1.0

        self.update()

    def set_current_index(self, index):
        self._set_active(index)

    def current_index(self):
        return self._active_index

    def set_tabs(self, tabs):
        self._tabs = list(tabs or [])

        self._active_index = (
            0 if self._tabs else -1
        )

        self._rebuild()

    def tabs(self):
        return list(self._tabs)

    def paintEvent(self, event):
        del event

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect().toRectF()

        surface = rect.adjusted(
            2,
            2,
            -2,
            -2,
        )

        radius = 15.0

        path = QPainterPath()

        path.addRoundedRect(
            surface,
            radius,
            radius,
        )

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
                250,
                247,
                253,
                152,
            ),
        )

        gradient.setColorAt(
            1.0,
            QColor(
                238,
                231,
                245,
                120,
            ),
        )

        painter.fillPath(
            path,
            gradient,
        )

        reflection = surface.adjusted(
            1,
            1,
            -1,
            -surface.height() * 0.48,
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
                55,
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

        painter.setPen(
            QColor(
                255,
                255,
                255,
                165,
            )
        )

        painter.drawPath(
            path
        )

        if self._active_index >= 0:
            button = self._buttons[
                self._active_index
            ]

            button_rect = button.geometry().toRectF()

            active_rect = button_rect.adjusted(
                2,
                4,
                -2,
                -4,
            )

            active_path = QPainterPath()

            active_path.addRoundedRect(
                active_rect,
                11,
                11,
            )

            active_gradient = QLinearGradient(
                0,
                active_rect.top(),
                0,
                active_rect.bottom(),
            )

            active_gradient.setColorAt(
                0.0,
                QColor(
                    255,
                    255,
                    255,
                    125,
                ),
            )

            active_gradient.setColorAt(
                0.5,
                QColor(
                    164,
                    116,
                    219,
                    52,
                ),
            )

            active_gradient.setColorAt(
                1.0,
                QColor(
                    139,
                    88,
                    199,
                    38,
                ),
            )

            painter.fillPath(
                active_path,
                active_gradient,
            )

            painter.setPen(
                QColor(
                    164,
                    116,
                    219,
                    105,
                )
            )

            painter.drawPath(
                active_path
            )

        painter.end()