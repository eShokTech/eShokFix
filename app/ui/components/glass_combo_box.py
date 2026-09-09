from PySide6.QtCore import (
    QEvent,
    QEasingCurve,
    Property,
    QPropertyAnimation,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QApplication,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QWidget,
)


class GlassComboSurface(QWidget):
    """
    Superficie Glass del pergamino.

    Es una capa visual interna de la misma ventana.
    No es una ventana independiente.
    """

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )

        self._progress = 0.0

    def set_progress(
        self,
        value,
    ):
        self._progress = float(
            value
        )

        self.update()

    def paintEvent(
        self,
        event,
    ):
        del event

        painter = QPainter(
            self
        )

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect().adjusted(
            1,
            1,
            -1,
            -1,
        )

        radius = 13

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        # -----------------------------------------------------
        # Fondo Glass
        # -----------------------------------------------------

        painter.fillPath(
            path,
            QColor(
                255,
                255,
                255,
                224,
            ),
        )

        # -----------------------------------------------------
        # Borde
        # -----------------------------------------------------

        painter.setPen(
            QColor(
                232,
                226,
                238,
                220,
            )
        )

        painter.drawPath(
            path
        )

        # -----------------------------------------------------
        # Reflejo superior
        # -----------------------------------------------------

        reflection_height = min(
            26,
            rect.height() * 0.30,
        )

        reflection_rect = rect.adjusted(
            1,
            1,
            -1,
            -int(
                rect.height()
                - reflection_height
            ),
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
                38,
            ),
        )

        # -----------------------------------------------------
        # Línea interna muy sutil
        # -----------------------------------------------------

        painter.setPen(
            QColor(
                255,
                255,
                255,
                75,
            )
        )

        painter.drawLine(
            10,
            1,
            self.width() - 10,
            1,
        )

        painter.end()


class GlassComboBox(QWidget):
    """
    BurbujasGlass tipo Pergamino.

    El campo permanece ocupando solamente 42 px
    dentro del layout.

    La superficie desplegada y la lista viven dentro
    de la misma ventana principal.
    """

    currentIndexChanged = Signal(int)
    currentTextChanged = Signal(str)
    activated = Signal(int)

    CLOSED_HEIGHT = 42
    ROW_HEIGHT = 36
    LIST_PADDING = 6

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self.setFixedHeight(
            self.CLOSED_HEIGHT
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self._items = []
        self._current_index = -1
        self._expanded = False
        self._progress = 0.0
        self._hover_progress = 0.0

        # =====================================================
        # SUPERFICIE DEL PERGAMINO
        # =====================================================

        self._surface = GlassComboSurface(
            self.parentWidget()
        )

        self._surface.hide()

        # =====================================================
        # LISTA
        # =====================================================

        self._list = QListWidget(
            self.parentWidget()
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

        self._list.setSelectionMode(
            QListWidget.SelectionMode.SingleSelection
        )

        self._list.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self._list.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self._list.setStyleSheet(
            """
            QListWidget {
                background: transparent;
                border: none;
                outline: none;
                padding: 0px;
                color: #292532;
                font-family: "Segoe UI";
                font-size: 12px;
            }

            QListWidget::item {
                background: transparent;
                border: none;
                padding: 0px 12px;
                margin: 0px;
                min-height: 36px;
            }

            QListWidget::item:hover {
                background: #F0E9F9;
                color: #633FA0;
                border-radius: 9px;
            }

            QListWidget::item:selected {
                background: #EDE5FA;
                color: #633FA0;
                border-radius: 9px;
            }
            """
        )

        self._list.hide()

        self._list.itemClicked.connect(
            self._on_item_clicked
        )

        # =====================================================
        # ANIMACIONES
        # =====================================================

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

        # =====================================================
        # CLICK FUERA
        # =====================================================

        app = QApplication.instance()

        if app is not None:
            app.installEventFilter(
                self
            )

    # =========================================================
    # PROPERTIES
    # =========================================================

    def get_expand_progress(
        self,
    ):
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

    def get_hover_progress(
        self,
    ):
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

    # =========================================================
    # COMBO API
    # =========================================================

    def addItem(
        self,
        text,
    ):
        text = str(
            text
        )

        self._items.append(
            text
        )

        if self._current_index == -1:
            self._current_index = 0

        self._rebuild_list()

        self.update()

    def addItems(
        self,
        items,
    ):
        for item in items:
            self.addItem(
                item
            )

    def clear(self):
        self._items.clear()

        self._list.clear()

        self._current_index = -1
        self._expanded = False
        self._progress = 0.0

        self._surface.hide()
        self._list.hide()

        self.update()

    def count(self):
        return len(
            self._items
        )

    def itemText(
        self,
        index,
    ):
        if 0 <= index < len(
            self._items
        ):
            return self._items[index]

        return ""

    def currentIndex(self):
        return self._current_index

    def currentText(self):
        return self.itemText(
            self._current_index
        )

    def setCurrentIndex(
        self,
        index,
    ):
        if not self._items:
            self._current_index = -1

            self._rebuild_list()

            self.update()

            return

        index = max(
            0,
            min(
                int(index),
                len(self._items) - 1,
            ),
        )

        changed = (
            index
            != self._current_index
        )

        self._current_index = index

        # -----------------------------------------------------
        # IMPORTANTE:
        #
        # La opción seleccionada NO aparece dentro
        # de la lista desplegable.
        # -----------------------------------------------------

        self._rebuild_list()

        if changed:

            self.currentIndexChanged.emit(
                index
            )

            self.currentTextChanged.emit(
                self.currentText()
            )

        self.update()

    def showPopup(self):
        self.setExpanded(
            True
        )

    def hidePopup(self):
        self.setExpanded(
            False
        )

    # =========================================================
    # LISTA ELEGIBLE
    # =========================================================

    def _rebuild_list(
        self,
    ):
        """
        Reconstruye únicamente las opciones elegibles.

        La selección actual funciona como encabezado
        y nunca forma parte de esta lista.
        """

        self._list.clear()

        for index, text in enumerate(
            self._items
        ):

            if index == self._current_index:
                continue

            item = QListWidgetItem(
                text
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                index,
            )

            item.setSizeHint(
                QSize(
                    0,
                    self.ROW_HEIGHT,
                )
            )

            self._list.addItem(
                item
            )

    # =========================================================
    # EXPANSION
    # =========================================================

    def isExpanded(self):
        return self._expanded

    def setExpanded(
        self,
        expanded,
    ):
        expanded = bool(
            expanded
        )

        if expanded == self._expanded:
            return

        self._expanded = expanded

        parent = self.parentWidget()

        if parent is None:
            return

        # -----------------------------------------------------
        # Transferimos las capas al mismo padre del combo.
        # -----------------------------------------------------

        if self._surface.parentWidget() is not parent:

            self._surface.setParent(
                parent
            )

        if self._list.parentWidget() is not parent:

            self._list.setParent(
                parent
            )

        # -----------------------------------------------------
        # Antes de abrir, aseguramos que solamente existan
        # opciones elegibles.
        # -----------------------------------------------------

        if expanded:
            self._rebuild_list()

        self._animation.stop()

        self._animation.setStartValue(
            self._progress
        )

        self._animation.setEndValue(
            1.0
            if expanded
            else 0.0
        )

        if expanded:

            self._surface.show()

            self._list.show()

            self._position_layers()

            # -------------------------------------------------
            # Orden visual:
            #
            # combo
            # superficie
            # lista
            # -------------------------------------------------

            self.raise_()

            self._surface.raise_()

            self._list.raise_()

        self._animation.start()

        self.update()

    def toggleExpanded(self):
        self.setExpanded(
            not self._expanded
        )

    # =========================================================
    # LAYER POSITION
    # =========================================================

    def _position_layers(
        self,
    ):
        parent = self.parentWidget()

        if parent is None:
            return

        if self._list.count() == 0:
            self._surface.hide()
            self._list.hide()
            return

        combo_x = self.x()
        combo_y = self.y()

        surface_x = combo_x
        surface_y = combo_y

        surface_width = self.width()

        full_height = (
            self._list.count()
            * self.ROW_HEIGHT
        )

        expanded_height = (
            self.CLOSED_HEIGHT
            + self.LIST_PADDING
            + full_height
            + self.LIST_PADDING
        )

        current_height = int(
            self.CLOSED_HEIGHT
            + (
                expanded_height
                - self.CLOSED_HEIGHT
            )
            * self._progress
        )

        # -----------------------------------------------------
        # La superficie empieza exactamente donde empieza
        # el combo y crece hacia abajo.
        # -----------------------------------------------------

        if self._progress <= 0.001:

            self._surface.hide()
            self._list.hide()

            return

        self._surface.setGeometry(
            surface_x,
            surface_y,
            surface_width,
            max(
                self.CLOSED_HEIGHT,
                current_height,
            ),
        )

        # -----------------------------------------------------
        # Lista dentro de la superficie.
        # -----------------------------------------------------

        list_x = (
            combo_x
            + 8
        )

        list_y = (
            combo_y
            + self.CLOSED_HEIGHT
            + self.LIST_PADDING
        )

        list_width = max(
            1,
            self.width()
            - 16,
        )

        visible_height = int(
            full_height
            * self._progress
        )

        self._list.setGeometry(
            list_x,
            list_y,
            list_width,
            max(
                1,
                visible_height,
            ),
        )

        self._surface.show()
        self._list.show()

        self._surface.raise_()
        self._list.raise_()

    # =========================================================
    # ITEM
    # =========================================================

    def _on_item_clicked(
        self,
        item,
    ):
        # -----------------------------------------------------
        # Recuperamos el índice REAL del elemento.
        #
        # No usamos row(), porque la lista ya no contiene
        # la selección actual y por lo tanto sus posiciones
        # visuales no coinciden necesariamente con los índices.
        # -----------------------------------------------------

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

        self.setExpanded(
            False
        )

    # =========================================================
    # RESIZE
    # =========================================================

    def resizeEvent(
        self,
        event,
    ):
        super().resizeEvent(
            event
        )

        self._position_layers()

    # =========================================================
    # CLICK FUERA
    # =========================================================

    def eventFilter(
        self,
        watched,
        event,
    ):
        if (
            self._expanded
            and event.type()
            == QEvent.Type.MouseButtonPress
            and event.button()
            == Qt.MouseButton.LeftButton
        ):

            widget = watched

            inside = False

            # -------------------------------------------------
            # El propio combo forma parte del área activa.
            # -------------------------------------------------

            if widget is self:
                inside = True

            # -------------------------------------------------
            # La lista y cualquiera de sus hijos también.
            #
            # Esto permite hacer click sobre las opciones
            # sin que el click exterior cierre antes la lista.
            # -------------------------------------------------

            current = widget

            while current is not None:

                if current is self._list:
                    inside = True
                    break

                if current is self:
                    inside = True
                    break

                if current is self._surface:
                    inside = True
                    break

                current = current.parentWidget()

            # -------------------------------------------------
            # Si el click ocurrió fuera de todo el combo,
            # cerramos sin cambiar la selección.
            # -------------------------------------------------

            if not inside:

                self.setExpanded(
                    False
                )

        return super().eventFilter(
            watched,
            event,
        )

    # =========================================================
    # MOUSE
    # =========================================================

    def mousePressEvent(
        self,
        event,
    ):
        if event.button() == Qt.MouseButton.LeftButton:

            if (
                event.position().y()
                <= self.CLOSED_HEIGHT
            ):

                # -------------------------------------------------
                # El encabezado NO selecciona nada.
                #
                # Solo abre/cierra el pergamino.
                # -------------------------------------------------

                self.toggleExpanded()

                event.accept()

                return

        super().mousePressEvent(
            event
        )

    # =========================================================
    # TECLADO
    # =========================================================

    def keyPressEvent(
        self,
        event,
    ):
        if (
            event.key()
            == Qt.Key.Key_Escape
            and self._expanded
        ):

            self.setExpanded(
                False
            )

            event.accept()

            return

        super().keyPressEvent(
            event
        )

    # =========================================================
    # HOVER
    # =========================================================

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

    # =========================================================
    # PAINT
    # =========================================================

    def paintEvent(
        self,
        event,
    ):
        del event

        painter = QPainter(
            self
        )

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect().adjusted(
            1,
            1,
            -1,
            -1,
        )

        radius = 13
        hover = self._hover_progress

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        # -----------------------------------------------------
        # Campo cerrado
        # -----------------------------------------------------

        painter.fillPath(
            path,
            QColor(
                255,
                255,
                255,
                int(
                    205
                    + (
                        25
                        * hover
                    )
                ),
            ),
        )

        painter.setPen(
            QColor(
                232,
                226,
                238,
                int(
                    210
                    + (
                        25
                        * hover
                    )
                ),
            )
        )

        painter.drawPath(
            path
        )

        # -----------------------------------------------------
        # Reflexión
        # -----------------------------------------------------

        reflection_rect = rect.adjusted(
            1,
            1,
            -1,
            -int(
                rect.height()
                * 0.48
            ),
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
                30,
            ),
        )

        # -----------------------------------------------------
        # Texto
        # -----------------------------------------------------

        font = QFont(
            "Segoe UI",
            12,
        )

        font.setWeight(
            QFont.Weight.Normal
        )

        painter.setFont(
            font
        )

        painter.setPen(
            QColor(
                41,
                37,
                50,
                255,
            )
        )

        text_rect = rect.adjusted(
            14,
            0,
            -42,
            0,
        )

        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignVCenter
            | Qt.AlignmentFlag.AlignLeft,
            self.currentText()
            if self.currentText()
            else "Seleccionar...",
        )

        # -----------------------------------------------------
        # Flecha
        # -----------------------------------------------------

        arrow_x = (
            self.width()
            - 24
        )

        arrow_y = 21

        painter.save()

        painter.translate(
            arrow_x,
            arrow_y,
        )

        if self._progress > 0.5:
            painter.rotate(
                180
            )

        painter.setPen(
            QColor(
                111,
                104,
                121,
                230,
            )
        )

        arrow_path = QPainterPath()

        arrow_path.moveTo(
            -5,
            -2,
        )

        arrow_path.lineTo(
            0,
            3,
        )

        arrow_path.lineTo(
            5,
            -2,
        )

        painter.drawPath(
            arrow_path
        )

        painter.restore()

        painter.end()