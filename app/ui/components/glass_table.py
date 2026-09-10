from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPropertyAnimation,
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
    QHeaderView,
    QTableWidget,
)


class GlassTable(QTableWidget):
    """
    Tabla visual sobria de eShokFix.

    La tabla conserva su apariencia limpia.
    El hover agrega una iluminación Glass morada
    sobre toda la fila y un pequeño reflejo blanco
    dinámico alrededor de la posición del cursor.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self._hover_row = -1
        self._hover_progress = 0.0
        self._mouse_position = None

        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )

        self.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.setShowGrid(False)
        self.setAlternatingRowColors(False)

        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(46)

        header = self.horizontalHeader()

        header.setVisible(True)
        header.setStretchLastSection(True)

        header.setDefaultAlignment(
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter
        )

        header.setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        self.setHorizontalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )

        self.setVerticalScrollMode(
            QAbstractItemView.ScrollMode.ScrollPerPixel
        )

        self.setStyleSheet(
            """
            QTableWidget {
                background: transparent;
                border: none;
                outline: none;
                color: #332D38;
                selection-background-color: transparent;
                selection-color: #332D38;
            }

            QTableWidget::item {
                border: none;
                padding: 0 12px;
                background: transparent;
            }

            QTableWidget::item:selected {
                background: transparent;
                color: #332D38;
            }

            QHeaderView {
                background: transparent;
                border: none;
            }

            QHeaderView::section {
                background: transparent;
                color: #756C7B;
                border: none;
                border-bottom: 1px solid rgba(214, 204, 220, 150);
                padding: 0 12px;
                font-size: 11px;
                font-weight: 600;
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

    # ---------------------------------------------------------
    # Hover progress
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Mouse tracking
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Painting
    # ---------------------------------------------------------

    def paintEvent(self, event):

        super().paintEvent(event)

        painter = QPainter(self.viewport())

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        self._paint_glass_row(painter)

        painter.end()

    def _paint_glass_row(self, painter):

        if self._hover_row < 0:
            return

        if self._hover_progress <= 0.001:
            return

        if self._hover_row >= self.rowCount():
            return

        index = self.model().index(
            self._hover_row,
            0,
        )

        rect = self.visualRect(index)

        if not rect.isValid():
            return

        viewport_rect = self.viewport().rect()

        row_rect = rect

        row_rect.setLeft(
            viewport_rect.left() + 4
        )

        row_rect.setRight(
            viewport_rect.right() - 4
        )

        row_rect.setTop(
            rect.top() + 2
        )

        row_rect.setBottom(
            rect.bottom() - 2
        )

        radius = 9.0
        progress = self._hover_progress

        path = QPainterPath()

        path.addRoundedRect(
            row_rect,
            radius,
            radius,
        )

        # -----------------------------------------------------
        # ILUMINACIÓN GLASS MORADA
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # BRILLO BLANCO DINÁMICO DEL CURSOR
        # -----------------------------------------------------

        if self._mouse_position is not None:

            mouse_x = self._mouse_position.x()
            mouse_y = self._mouse_position.y()

            if row_rect.contains(
                mouse_x,
                mouse_y,
            ):

                painter.save()

                painter.setClipPath(path)

                glow_radius = 58.0

                gradient = QRadialGradient(
                    mouse_x,
                    mouse_y,
                    glow_radius,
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

        # -----------------------------------------------------
        # BORDE GLASS
        # -----------------------------------------------------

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

    # ---------------------------------------------------------
    # Utility
    # ---------------------------------------------------------

    def clearHover(self):

        self._hover_animation.stop()

        self._hover_row = -1
        self._hover_progress = 0.0
        self._mouse_position = None

        self.viewport().update()