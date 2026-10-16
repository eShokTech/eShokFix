from PySide6.QtCore import (
    QEvent,
    QEasingCurve,
    Property,
    QPropertyAnimation,
    QSize,
    Qt,
    Signal,
    QPoint,
    QRect,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
    QRegion,
)
from PySide6.QtWidgets import (
    QApplication,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QWidget,
)

from app.ui.components.glass_list import GlassList


class GlassComboList(GlassList):
    """Lista del combo con superficie Glass propia y esquinas redondeadas."""

    def paintEvent(self, event):
        painter = QPainter(self.viewport())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.viewport().rect().adjusted(0, 0, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 11, 11)

        painter.fillPath(
            path,
            QColor(255, 255, 255, 232),
        )

        painter.setPen(
            QColor(232, 226, 238, 235)
        )
        painter.drawPath(path)

        reflection = QPainterPath()
        reflection.addRoundedRect(
            rect.adjusted(1, 1, -1, -1),
            10,
            10,
        )
        painter.setPen(
            QColor(255, 255, 255, 125)
        )
        painter.drawPath(reflection)

        painter.setPen(
            QColor(255, 255, 255, 165)
        )
        painter.drawLine(
            12,
            1,
            max(12, self.width() - 12),
            1,
        )
        painter.end()

        super().paintEvent(event)

        # Redibujar únicamente el borde Glass después del contenido de la
        # lista para que las esquinas inferiores queden realmente curvas.
        overlay = QPainter(self.viewport())
        overlay.setRenderHint(QPainter.RenderHint.Antialiasing)
        edge = self.viewport().rect().adjusted(0, 0, -1, -1)
        edge_path = QPainterPath()
        edge_path.addRoundedRect(edge, 11, 11)
        overlay.setBrush(Qt.BrushStyle.NoBrush)
        overlay.setPen(QColor(232, 226, 238, 235))
        overlay.drawPath(edge_path)
        overlay.end()


class GlassComboSurface(QWidget):
    """
    Superficie Glass del pergamino.

    Se dibuja detrás de la lista para que el dropdown
    conserve el acabado blanco translúcido del sistema.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed,
        )

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        rect = self.rect().adjusted(
            0,
            0,
            -1,
            -1,
        )

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            11,
            11,
        )

        painter.fillPath(
            path,
            QColor(
                255,
                255,
                255,
                224,
            ),
        )

        painter.setPen(
            QColor(
                232,
                226,
                238,
                220,
            )
        )

        painter.drawPath(path)

        reflection = QPainterPath()

        reflection.addRoundedRect(
            rect.adjusted(
                1,
                1,
                -1,
                -1,
            ),
            10,
            10,
        )

        painter.setPen(
            QColor(
                255,
                255,
                255,
                110,
            )
        )

        painter.drawPath(
            reflection
        )

        painter.setPen(
            QColor(
                255,
                255,
                255,
                150,
            )
        )

        painter.drawLine(
            12,
            1,
            self.width() - 12,
            1,
        )

        painter.end()


class GlassComboBox(QWidget):

    currentIndexChanged = Signal(int)
    currentTextChanged = Signal(str)
    activated = Signal(int)

    CLOSED_HEIGHT = 44
    ROW_HEIGHT = 46
    LIST_PADDING = 8
    DROPDOWN_MAX_HEIGHT = 330

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self.setFixedHeight(
            self.CLOSED_HEIGHT
        )

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_InputMethodEnabled,
            True,
        )

        self._items = []
        self._data = []

        self._current_index = -1

        self._placeholder_text = "Seleccionar..."

        self._expanded = False

        self._progress = 0.0

        self._hover_progress = 0.0

        self._opens_upward = False

        # IMPORTANTE: estas superficies son widgets hijos del diálogo,
        # no ventanas Qt independientes. Un Qt.Popup/Qt.Tool puede tomar
        # el grab de teclado/mouse de toda la aplicación en Windows.
        # Eso era exactamente lo que dejaba "muerto" el teclado después
        # de seleccionar una moneda.
        self._surface = GlassComboSurface()
        self._surface.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )
        self._surface.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )
        self._surface.hide()

        self._list = GlassComboList()
        self._list.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self._list.setFrameShape(
            QListWidget.Shape.NoFrame
        )

        self._list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self._list.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        self._list.setSpacing(0)

        self._list.setUniformItemSizes(
            True
        )

        self._list.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )
        self._list.setAttribute(
            Qt.WidgetAttribute.WA_OpaquePaintEvent,
            False,
        )

        self._list.setStyleSheet(
            """
            QListWidget {
                background: transparent;
                border: none;
                border-radius: 11px;
                outline: none;
                padding: 0px;
                color: #292532;
                font-family: "Segoe UI";
                font-size: 13px;
            }

            QListWidget::item {
                background: transparent;
                border: none;
                padding: 0px 16px;
                margin: 0px;
                min-height: 44px;
            }

            QListWidget::item:focus {
                outline: none;
                border: none;
            }
            """
        )

        self._list.hide()
        self._list.installEventFilter(self)

        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

        self._list.itemPressed.connect(
            self._on_item_clicked
        )

        self._animation = QPropertyAnimation(
            self,
            b"expandProgress",
            self,
        )

        self._animation.setDuration(
            210
        )

        self._animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
            self,
        )

        self._hover_animation.setDuration(
            150
        )

        self._hover_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )


    def setPlaceholderText(
        self,
        text,
    ):
        self._placeholder_text = str(
            text
        )

        self.update()

    def placeholderText(self):
        return self._placeholder_text

    def addItem(
        self,
        text,
        userData=None,
    ):
        text = str(text)

        self._items.append(
            text
        )
        self._data.append(
            userData
        )

        self._rebuild_list()

        self.update()

    def addItems(
        self,
        items,
    ):
        for item in items:
            if isinstance(item, (tuple, list)) and len(item) >= 2:
                self.addItem(item[0], item[1])
            else:
                self.addItem(item)

    def clear(self):
        self._items.clear()
        self._data.clear()

        self._current_index = -1

        self._list.clear()

        self.update()

    def count(self):
        return len(
            self._items
        )

    def itemText(
        self,
        index,
    ):
        if (
            0 <= index
            < len(self._items)
        ):
            return self._items[
                index
            ]

        return ""

    def currentIndex(self):
        return self._current_index

    def currentText(self):
        if (
            0 <= self._current_index
            < len(self._items)
        ):
            return self._items[
                self._current_index
            ]

        return self._placeholder_text

    def setCurrentIndex(
        self,
        index,
    ):
        index = int(
            index
        )

        if index < -1:
            index = -1

        if index >= len(
            self._items
        ):
            index = -1

        if index == self._current_index:
            return

        self._current_index = index

        self._rebuild_list()

        self.update()

        self.currentIndexChanged.emit(
            self._current_index
        )

        self.currentTextChanged.emit(
            self.currentText()
        )

    def setCurrentText(self, text):
        """Selecciona el primer elemento cuyo texto coincida."""
        target = str(text)
        for index, item in enumerate(self._items):
            if item == target:
                self.setCurrentIndex(index)
                return

        self.setCurrentIndex(-1)

    def currentData(self):
        if (
            0 <= self._current_index
            < len(self._data)
        ):
            return self._data[
                self._current_index
            ]

        return None

    def itemData(self, index):
        """Devuelve el dato asociado a una opción, como QComboBox."""
        index = int(index)
        if 0 <= index < len(self._data):
            return self._data[index]
        return None

    def findData(self, data):
        """Devuelve el índice de la primera opción cuyo userData coincida."""
        for index, item_data in enumerate(self._data):
            if item_data == data:
                return index
        return -1

    def _rebuild_list(self):
        self._list.clear()

        for index, text in enumerate(
            self._items
        ):
            item = QListWidgetItem(
                text
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                index,
            )

            item.setSizeHint(
                QSize(
                    self.width(),
                    self.ROW_HEIGHT,
                )
            )

            self._list.addItem(
                item
            )

    def get_expand_progress(self):
        return self._progress

    def set_expand_progress(
        self,
        value,
    ):
        self._progress = float(
            value
        )

        self._position_layers()

        self.update()

    expandProgress = Property(
        float,
        get_expand_progress,
        set_expand_progress,
    )

    def get_hover_progress(self):
        return self._hover_progress

    def set_hover_progress(
        self,
        value,
    ):
        self._hover_progress = float(
            value
        )

        self.update()

    hoverProgress = Property(
        float,
        get_hover_progress,
        set_hover_progress,
    )

    def toggleExpanded(self):
        self.setExpanded(
            not self._expanded
        )

    def setExpanded(
        self,
        expanded,
    ):
        expanded = bool(
            expanded
        )

        if expanded == self._expanded:
            return

        if self.window() is None:
            return

        if expanded:
            self._rebuild_list()

        self._expanded = expanded

        if expanded:
            self._position_layers()

            self.raise_()
            self._list.raise_()

        self._animation.stop()

        self._animation.setStartValue(
            self._progress
        )

        self._animation.setEndValue(
            1.0 if expanded else 0.0
        )

        self._animation.start()

        if not expanded:
            self._position_layers()

    def _apply_rounded_mask(self, widget, radius=11):
        width = widget.width()
        height = widget.height()
        if width <= 0 or height <= 0:
            return

        radius = max(1, min(radius, width // 2, height // 2))
        diameter = radius * 2

        region = QRegion(
            QRect(0, radius, width, height - diameter),
            QRegion.RegionType.Rectangle,
        )
        region = region.united(QRegion(
            QRect(radius, 0, width - diameter, height),
            QRegion.RegionType.Rectangle,
        ))
        region = region.united(QRegion(
            QRect(0, 0, diameter, diameter),
            QRegion.RegionType.Ellipse,
        ))
        region = region.united(QRegion(
            QRect(width - diameter, 0, diameter, diameter),
            QRegion.RegionType.Ellipse,
        ))
        region = region.united(QRegion(
            QRect(0, height - diameter, diameter, diameter),
            QRegion.RegionType.Ellipse,
        ))
        region = region.united(QRegion(
            QRect(width - diameter, height - diameter, diameter, diameter),
            QRegion.RegionType.Ellipse,
        ))

        widget.setMask(region)

    def _position_layers(self):
        if self.window() is None:
            return

        full_height = (
            self._list.count()
            * self.ROW_HEIGHT
        )

        full_height = min(
            full_height,
            self.DROPDOWN_MAX_HEIGHT,
        )

        expanded_height = (
            self.CLOSED_HEIGHT
            + self.LIST_PADDING
            + full_height
            + self.LIST_PADDING
        )

        current_height = (
            self.CLOSED_HEIGHT
            + (
                expanded_height
                - self.CLOSED_HEIGHT
            )
            * self._progress
        )

        global_top = self.mapToGlobal(
            self.rect().topLeft()
        )

        global_bottom = self.mapToGlobal(
            self.rect().bottomLeft()
        )

        if self._progress <= 0.001:
            self._surface.hide()
            self._list.hide()
            return

        screen = QApplication.screenAt(global_top)
        if screen is None:
            screen = QApplication.primaryScreen()

        available = (
            screen.availableGeometry()
            if screen is not None
            else None
        )

        space_below = (
            available.bottom()
            - global_bottom.y()
            if available is not None
            else expanded_height + 1
        )

        space_above = (
            global_top.y()
            - available.top()
            if available is not None
            else 0
        )

        self._opens_upward = (
            space_below < expanded_height
            and space_above > space_below
        )

        list_height = int(
            full_height
            * self._progress
        )

        if self._opens_upward:
            surface_top = int(
                global_top.y()
                - (
                    current_height
                    - self.CLOSED_HEIGHT
                )
            )
        else:
            surface_top = int(
                global_top.y()
            )

        self._surface.setGeometry(
            int(global_top.x()),
            surface_top,
            self.width(),
            int(current_height),
        )
        self._apply_rounded_mask(self._surface)

        if self._opens_upward:
            list_global_x = int(global_top.x())
            list_global_y = int(
                global_top.y()
                - self.LIST_PADDING
                - list_height
            )
        else:
            list_global_x = int(global_top.x())
            list_global_y = int(
                global_bottom.y()
                + self.LIST_PADDING
            )

        # Las capas son widgets hijos del diálogo. Convertimos las
        # coordenadas globales a coordenadas del host para mantener el
        # dropdown en la posición correcta sin crear otra ventana nativa.
        host = self.window()
        if host is None:
            return

        if self._surface.parentWidget() is not host:
            self._surface.setParent(host)
            self._surface.setWindowFlags(Qt.WindowType.Widget)
            self._surface.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self._surface.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents,
                True,
            )

        if self._list.parentWidget() is not host:
            self._list.setParent(host)
            self._list.setWindowFlags(Qt.WindowType.Widget)
            self._list.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        surface_pos = host.mapFromGlobal(
            QPoint(int(global_top.x()), int(surface_top))
        )
        list_pos = host.mapFromGlobal(
            QPoint(int(list_global_x), int(list_global_y))
        )

        self._surface.setGeometry(
            surface_pos.x(),
            surface_pos.y(),
            self.width(),
            int(current_height),
        )
        self._apply_rounded_mask(self._surface)

        self._list.setGeometry(
            list_pos.x(),
            list_pos.y(),
            self.width(),
            list_height,
        )
        self._apply_rounded_mask(self._list)

        self._surface.show()
        self._surface.raise_()
        self._list.show()
        self._list.raise_()

    def _on_item_clicked(
        self,
        item,
    ):
        index = item.data(
            Qt.ItemDataRole.UserRole
        )

        if index is None:
            return

        index = int(
            index
        )

        self.setCurrentIndex(
            index
        )

        self.activated.emit(
            index
        )

        # Al seleccionar una opción desde el popup no debemos forzar
        # el foco sobre el combo. El control que abrió el combo debe
        # conservar/recuperar el foco para que teclado y touch sigan
        # funcionando de forma natural en toda la aplicación.
        self.setExpanded(
            False
        )

    def mousePressEvent(
        self,
        event,
    ):
        if (
            event.button()
            == Qt.MouseButton.LeftButton
        ):
            if (
                event.position().y()
                <= self.CLOSED_HEIGHT
            ):
                self.toggleExpanded()

                event.accept()

                return

        super().mousePressEvent(
            event
        )

    def eventFilter(
        self,
        watched,
        event,
    ):
        if (
            self._expanded
            and event.type()
            == QEvent.Type.MouseButtonPress
        ):
            position = event.globalPosition().toPoint()
            combo_rect = QRect(
                self.mapToGlobal(self.rect().topLeft()),
                self.size(),
            )

            list_rect = QRect(
                self._list.mapToGlobal(self._list.rect().topLeft()),
                self._list.size(),
            )

            if not combo_rect.contains(position) and not list_rect.contains(position):
                self.setExpanded(False)
                return True

        return super().eventFilter(watched, event)

    def keyPressEvent(
        self,
        event,
    ):
        if (
            event.key()
            == Qt.Key.Key_Escape
        ):
            if self._expanded:
                self.setExpanded(
                    False
                )

                event.accept()

                return

        super().keyPressEvent(
            event
        )

    def enterEvent(
        self,
        event,
    ):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(
            1.0
        )

        self._hover_animation.start()

        super().enterEvent(
            event
        )

    def leaveEvent(
        self,
        event,
    ):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(
            0.0
        )

        self._hover_animation.start()

        super().leaveEvent(
            event
        )

    def eventFilter(
        self,
        watched,
        event,
    ):
        if (
            watched is self._list
            and event.type() == QEvent.Type.Hide
            and self._expanded
        ):
            self._expanded = False
            self._animation.stop()
            self._animation.setStartValue(self._progress)
            self._animation.setEndValue(0.0)
            self._animation.start()

        if (
            event.type()
            == QEvent.Type.MouseButtonPress
        ):
            # El dropdown es una ventana independiente. El clic de una
            # opción debe llegar intacto a QListWidget::itemClicked.
            # El filtro global solo debe cerrar cuando el clic ocurre
            # realmente fuera del combo y de toda su ventana/lista.
            if isinstance(watched, QWidget):
                if (
                    watched is self._list
                    or watched is self._list.viewport()
                    or self._list.isAncestorOf(watched)
                ):
                    return super().eventFilter(
                        watched,
                        event,
                    )

                if watched is self._surface:
                    self.setExpanded(False)
                    return True

            global_pos = event.globalPosition().toPoint()

            combo_top_left = self.mapToGlobal(
                self.rect().topLeft()
            )
            combo_global_rect = self.rect().translated(
                combo_top_left
            )

            surface_top_left = self._surface.mapToGlobal(
                self._surface.rect().topLeft()
            )
            surface_global_rect = self._surface.rect().translated(
                surface_top_left
            )

            if (
                combo_global_rect.contains(global_pos)
                or surface_global_rect.contains(global_pos)
            ):
                return super().eventFilter(
                    watched,
                    event,
                )

            self.setExpanded(
                False
            )

        return super().eventFilter(
            watched,
            event,
        )


    def paintEvent(
        self,
        event,
    ):
        painter = QPainter(
            self
        )

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        rect = self.rect().adjusted(
            0,
            0,
            -1,
            -1,
        )

        hover_alpha = int(
            205
            + (
                250
                - 205
            )
            * self._hover_progress
        )

        painter.setBrush(
            QColor(
                255,
                255,
                255,
                hover_alpha,
            )
        )

        border_alpha = int(
            210
            + (
                235
                - 210
            )
            * self._hover_progress
        )

        painter.setPen(
            QColor(
                232,
                226,
                238,
                border_alpha,
            )
        )

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            11,
            11,
        )

        painter.drawPath(
            path
        )

        painter.setPen(
            QColor(
                255,
                255,
                255,
                150,
            )
        )

        painter.drawLine(
            12,
            1,
            self.width() - 12,
            1,
        )

        painter.setPen(
            QColor(
                41,
                37,
                50,
            )
        )

        font = QFont(
            "Segoe UI",
            12,
        )

        painter.setFont(
            font
        )

        text = self.currentText()

        painter.drawText(
            13,
            0,
            self.width() - 45,
            self.height(),
            Qt.AlignmentFlag.AlignVCenter
            | Qt.AlignmentFlag.AlignLeft,
            text,
        )

        painter.save()

        center_x = (
            self.width()
            - 20
        )

        center_y = (
            self.height()
            // 2
        )

        painter.translate(
            center_x,
            center_y,
        )

        angle = (
            180
            * self._progress
        )

        painter.rotate(
            angle
        )

        arrow = QPainterPath()

        arrow.moveTo(
            -5,
            -2,
        )

        arrow.lineTo(
            0,
            3,
        )

        arrow.lineTo(
            5,
            -2,
        )

        painter.setPen(
            QColor(
                99,
                63,
                160,
            )
        )

        painter.setBrush(
            Qt.BrushStyle.NoBrush
        )

        painter.drawPath(
            arrow
        )

        painter.restore()

        painter.end()

    def resizeEvent(
        self,
        event,
    ):
        super().resizeEvent(
            event
        )

        if self._expanded:
            self._rebuild_list()
            self._position_layers()

    def focusInEvent(
        self,
        event,
    ):
        self.update()

        super().focusInEvent(
            event
        )

    def focusOutEvent(
        self,
        event,
    ):
        self.update()

        super().focusOutEvent(
            event
        )
