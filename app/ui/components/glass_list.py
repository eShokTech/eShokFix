from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPropertyAnimation,
    QSize,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QListWidget,
)


class GlassList(QListWidget):
    """
    Lista visual sobria de eShokFix.

    Hover:
        Iluminación Glass morada y reflejo blanco
        dinámico alrededor del cursor.

    Selección:
        Superficie lila tenue con borde Glass.

    Al seleccionar:
        Un reflejo luminoso recorre la fila
        de izquierda a derecha una sola vez.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self._hover_row = -1
        self._hover_progress = 0.0

        self._selection_progress = 0.0

        self._reflection_progress = 0.0
        self._reflection_row = -1

        self._mouse_position = None

        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectItems
        )

        self.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.setVerticalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )

        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self.setSpacing(2)

        self.setStyleSheet(
            """
            QListWidget {
                background: transparent;
                border: none;
                outline: none;
                color: #332D38;
                selection-background-color: transparent;
                selection-color: #332D38;
            }

            QListWidget::item {
                background: transparent;
                border: none;
                padding: 0 14px;
            }

            QListWidget::item:selected {
                background: transparent;
                color: #332D38;
            }

            QScrollBar:vertical {
                background: transparent;
                width: 8px;
                margin: 4px 1px 4px 1px;
            }

            QScrollBar::handle:vertical {
                background: rgba(180, 160, 190, 90);
                border-radius: 4px;
                min-height: 28px;
            }

            QScrollBar::handle:vertical:hover {
                background: rgba(139, 88, 199, 130);
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
            }

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
            """
        )

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
            self,
        )

        self._hover_animation.setDuration(150)

        self._hover_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._selection_animation = QPropertyAnimation(
            self,
            b"selectionProgress",
            self,
        )

        self._selection_animation.setDuration(140)

        self._selection_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._reflection_animation = QPropertyAnimation(
            self,
            b"reflectionProgress",
            self,
        )

        self._reflection_animation.setDuration(720)

        self._reflection_animation.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )

        self.itemSelectionChanged.connect(
            self._animate_selection
        )

    def getHoverProgress(self):
        return self._hover_progress

    def setHoverProgress(self, value):
        self._hover_progress = float(value)
        self.viewport().update()

    hoverProgress = Property(
        float,
        getHoverProgress,
        setHoverProgress,
    )

    def getSelectionProgress(self):
        return self._selection_progress

    def setSelectionProgress(self, value):
        self._selection_progress = float(value)
        self.viewport().update()

    selectionProgress = Property(
        float,
        getSelectionProgress,
        setSelectionProgress,
    )

    def getReflectionProgress(self):
        return self._reflection_progress

    def setReflectionProgress(self, value):
        self._reflection_progress = float(value)
        self.viewport().update()

    reflectionProgress = Property(
        float,
        getReflectionProgress,
        setReflectionProgress,
    )

    def _animate_selection(self):

        selected_row = self.currentRow()

        selected = selected_row >= 0

        self._selection_animation.stop()

        self._selection_animation.setStartValue(
            self._selection_progress
        )

        self._selection_animation.setEndValue(
            1.0 if selected else 0.0
        )

        self._selection_animation.start()

        if selected:

            self._reflection_row = selected_row

            self._reflection_animation.stop()

            self._reflection_progress = 0.0

            self._reflection_animation.setStartValue(
                0.0
            )

            self._reflection_animation.setEndValue(
                1.0
            )

            self._reflection_animation.start()

    def mouseMoveEvent(self, event):

        position = event.position().toPoint()

        self._mouse_position = position

        index = self.indexAt(position)

        new_row = index.row()

        if new_row != self._hover_row:

            self._hover_row = new_row

            self._hover_animation.stop()

            self._hover_animation.setStartValue(
                self._hover_progress
            )

            self._hover_animation.setEndValue(
                1.0 if new_row >= 0 else 0.0
            )

            self._hover_animation.start()

        self.viewport().update()

        super().mouseMoveEvent(event)

    def leaveEvent(self, event):

        self._hover_row = -1
        self._mouse_position = None

        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(0.0)

        self._hover_animation.start()

        super().leaveEvent(event)

    def paintEvent(self, event):

        super().paintEvent(event)

        painter = QPainter(self.viewport())

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        self._paint_selection(painter)
        self._paint_glass_row(painter)
        self._paint_reflection(painter)

        painter.end()

    def _row_rect(self, row):

        if row < 0 or row >= self.count():
            return None

        item = self.item(row)

        if item is None:
            return None

        rect = self.visualItemRect(item)

        if not rect.isValid():
            return None

        viewport_rect = self.viewport().rect()

        rect.setLeft(
            viewport_rect.left() + 4
        )

        rect.setRight(
            viewport_rect.right() - 4
        )

        rect.setTop(
            rect.top() + 2
        )

        rect.setBottom(
            rect.bottom() - 2
        )

        return rect

    def _paint_selection(self, painter):

        selected_row = self.currentRow()

        if selected_row < 0:
            return

        if self._selection_progress <= 0.001:
            return

        row_rect = self._row_rect(
            selected_row
        )

        if row_rect is None:
            return

        progress = self._selection_progress

        path = QPainterPath()

        path.addRoundedRect(
            row_rect,
            9.0,
            9.0,
        )

        painter.fillPath(
            path,
            QColor(
                139,
                88,
                199,
                int(30 * progress),
            ),
        )

        inner_rect = row_rect.adjusted(
            1,
            1,
            -1,
            -1,
        )

        inner_path = QPainterPath()

        inner_path.addRoundedRect(
            inner_rect,
            8,
            8,
        )

        painter.fillPath(
            inner_path,
            QColor(
                184,
                145,
                220,
                int(12 * progress),
            ),
        )

        painter.setPen(
            QPen(
                QColor(
                    139,
                    88,
                    199,
                    int(80 * progress),
                ),
                0.9,
            )
        )

        painter.drawPath(path)

    def _paint_glass_row(self, painter):

        if self._hover_row < 0:
            return

        if self._hover_progress <= 0.001:
            return

        row_rect = self._row_rect(
            self._hover_row
        )

        if row_rect is None:
            return

        progress = self._hover_progress

        path = QPainterPath()

        path.addRoundedRect(
            row_rect,
            9.0,
            9.0,
        )

        painter.fillPath(
            path,
            QColor(
                139,
                88,
                199,
                int(24 * progress),
            ),
        )

        inner_rect = row_rect.adjusted(
            1,
            1,
            -1,
            -1,
        )

        inner_path = QPainterPath()

        inner_path.addRoundedRect(
            inner_rect,
            8,
            8,
        )

        painter.fillPath(
            inner_path,
            QColor(
                184,
                145,
                220,
                int(10 * progress),
            ),
        )

        if self._mouse_position is not None:

            mouse_x = self._mouse_position.x()
            mouse_y = self._mouse_position.y()

            if row_rect.contains(
                mouse_x,
                mouse_y,
            ):

                painter.save()

                painter.setClipPath(path)

                gradient = QRadialGradient(
                    mouse_x,
                    mouse_y,
                    58.0,
                )

                gradient.setColorAt(
                    0.0,
                    QColor(
                        255,
                        255,
                        255,
                        int(62 * progress),
                    ),
                )

                gradient.setColorAt(
                    0.28,
                    QColor(
                        255,
                        255,
                        255,
                        int(34 * progress),
                    ),
                )

                gradient.setColorAt(
                    0.60,
                    QColor(
                        255,
                        255,
                        255,
                        int(12 * progress),
                    ),
                )

                gradient.setColorAt(
                    1.0,
                    QColor(
                        255,
                        255,
                        255,
                        0,
                    ),
                )

                painter.fillRect(
                    row_rect,
                    gradient,
                )

                painter.restore()

        painter.setPen(
            QPen(
                QColor(
                    170,
                    130,
                    215,
                    int(55 * progress),
                ),
                0.8,
            )
        )

        painter.drawPath(path)

    def _paint_reflection(self, painter):

        row = self._reflection_row

        if row < 0:
            return

        if self._reflection_progress <= 0.001:
            return

        row_rect = self._row_rect(row)

        if row_rect is None:
            return

        progress = self._reflection_progress

        width = row_rect.width()

        center_x = (
            row_rect.left()
            + width * progress
        )

        reflection_width = 105.0

        left = center_x - reflection_width
        right = center_x + reflection_width

        painter.save()

        path = QPainterPath()

        path.addRoundedRect(
            row_rect,
            9.0,
            9.0,
        )

        painter.setClipPath(path)

        gradient = QRadialGradient(
            center_x,
            row_rect.center().y(),
            reflection_width,
        )

        gradient.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                48,
            ),
        )

        gradient.setColorAt(
            0.18,
            QColor(
                232,
                214,
                248,
                40,
            ),
        )

        gradient.setColorAt(
            0.45,
            QColor(
                196,
                155,
                226,
                22,
            ),
        )

        gradient.setColorAt(
            0.75,
            QColor(
                196,
                155,
                226,
                7,
            ),
        )

        gradient.setColorAt(
            1.0,
            QColor(
                196,
                155,
                226,
                0,
            ),
        )

        painter.fillRect(
            row_rect,
            gradient,
        )

        painter.restore()

    def clearHover(self):

        self._hover_animation.stop()
        self._selection_animation.stop()
        self._reflection_animation.stop()

        self._hover_row = -1
        self._hover_progress = 0.0

        self._selection_progress = 0.0

        self._reflection_progress = 0.0
        self._reflection_row = -1

        self._mouse_position = None

        self.clearSelection()

        self.viewport().update()

    def sizeHintForRow(self, row):

        return QSize(
            super().sizeHintForRow(row).width(),
            46,
        )