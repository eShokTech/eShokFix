from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPropertyAnimation,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QPushButton,
    QSizePolicy,
    QHBoxLayout,
    QWidget,
)


class GlassNavigationItem(QPushButton):
    """
    Isla individual de navegación.

    El componente conserva el lenguaje Glass de eShokFix,
    pero evita efectos invasivos.

    Estados:
    - normal
    - hover muy sutil
    - activo mediante superficie lila
    """

    def __init__(
        self,
        text="",
        parent=None,
        icon_text="",
    ):
        super().__init__(parent)

        self._text = text
        self._icon_text = icon_text

        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(42)
        self.setMinimumWidth(92)
        self.setSizePolicy(
            QSizePolicy.Minimum,
            QSizePolicy.Fixed,
        )

        self._hover_progress = 0.0
        self._active_progress = 0.0

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
        )
        self._hover_animation.setDuration(140)
        self._hover_animation.setEasingCurve(
            QEasingCurve.OutCubic
        )

        self._active_animation = QPropertyAnimation(
            self,
            b"activeProgress",
        )
        self._active_animation.setDuration(180)
        self._active_animation.setEasingCurve(
            QEasingCurve.OutCubic
        )

        self.toggled.connect(
            self._animate_active
        )

        self.setStyleSheet(
            """
            QPushButton {
                background: transparent;
                border: none;
                border-radius: 21px;
                color: #655B6D;
                padding-left: 15px;
                padding-right: 15px;
                font-size: 12px;
                font-weight: 600;
            }

            QPushButton:checked {
                color: #68419A;
            }
            """
        )

        self._update_width()

    # =========================================================
    # CONFIGURATION
    # =========================================================

    def setIconText(self, icon_text):
        self._icon_text = icon_text
        self._update_width()
        self.update()

    def setItemText(self, text):
        self._text = text
        self._update_width()
        self.update()

    def _update_width(self):
        extra = 22 if self._icon_text else 0
        self.setMinimumWidth(
            max(
                92,
                30 + len(self._text) * 7 + extra,
            )
        )

    # =========================================================
    # PROPERTIES
    # =========================================================

    def getHoverProgress(self):
        return self._hover_progress

    def setHoverProgress(self, value):
        self._hover_progress = float(value)
        self.update()

    hoverProgress = Property(
        float,
        getHoverProgress,
        setHoverProgress,
    )

    def getActiveProgress(self):
        return self._active_progress

    def setActiveProgress(self, value):
        self._active_progress = float(value)
        self.update()

    activeProgress = Property(
        float,
        getActiveProgress,
        setActiveProgress,
    )

    # =========================================================
    # ACTIVE
    # =========================================================

    def _animate_active(self, checked):
        self._active_animation.stop()

        self._active_animation.setStartValue(
            self._active_progress
        )

        self._active_animation.setEndValue(
            1.0 if checked else 0.0
        )

        self._active_animation.start()

    # =========================================================
    # HOVER
    # =========================================================

    def enterEvent(self, event):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(1.0)

        self._hover_animation.start()

        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(0.0)

        self._hover_animation.start()

        super().leaveEvent(event)

    # =========================================================
    # PAINT
    # =========================================================

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.Antialiasing
        )

        rect = self.rect().adjusted(
            1,
            1,
            -1,
            -1,
        )

        radius = rect.height() / 2

        hover = self._hover_progress
        active = self._active_progress

        path = QPainterPath()
        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        # -----------------------------------------------------
        # ACTIVE ISLAND
        # -----------------------------------------------------

        if active > 0.0:
            gradient = QLinearGradient(
                rect.topLeft(),
                rect.bottomLeft(),
            )

            gradient.setColorAt(
                0.0,
                QColor(
                    242,
                    234,
                    250,
                    int(235 * active),
                ),
            )

            gradient.setColorAt(
                1.0,
                QColor(
                    229,
                    216,
                    244,
                    int(195 * active),
                ),
            )

            painter.fillPath(
                path,
                gradient,
            )

            painter.setPen(
                QColor(
                    164,
                    116,
                    219,
                    int(48 * active),
                )
            )

            painter.drawPath(path)

        # -----------------------------------------------------
        # VERY SUBTLE HOVER
        # -----------------------------------------------------

        elif hover > 0.0:
            painter.fillPath(
                path,
                QColor(
                    139,
                    88,
                    199,
                    int(8 * hover),
                )
            )

        painter.end()

        # -----------------------------------------------------
        # TEXT / ICON
        # -----------------------------------------------------

        super().paintEvent(event)

        if self._icon_text:
            painter = QPainter(self)

            painter.setRenderHint(
                QPainter.Antialiasing
            )

            painter.setPen(
                QColor(
                    104,
                    80,
                    119,
                    235,
                )
            )

            icon_rect = self.rect().adjusted(
                14,
                0,
                0,
                0,
            )

            painter.drawText(
                icon_rect,
                Qt.AlignVCenter | Qt.AlignLeft,
                self._icon_text,
            )

            painter.end()


class GlassNavigation(QWidget):
    """
    Navegación principal horizontal de eShokFix.

    Cada sección es una isla independiente.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setAttribute(
            Qt.WA_TranslucentBackground
        )

        self._group = QButtonGroup(self)
        self._group.setExclusive(True)

        self._layout = QHBoxLayout(self)

        self._layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self._layout.setSpacing(6)

        self._items = []

    # =========================================================
    # ITEMS
    # =========================================================

    def addItem(
        self,
        text,
        icon_text="",
    ):
        item = GlassNavigationItem(
            text=text,
            parent=self,
            icon_text=icon_text,
        )

        self._group.addButton(item)

        self._layout.addWidget(item)

        self._items.append(item)

        return item

    # =========================================================
    # CURRENT
    # =========================================================

    def setCurrentIndex(self, index):
        if 0 <= index < len(self._items):
            self._items[index].setChecked(
                True
            )

    def currentIndex(self):
        for index, item in enumerate(
            self._items
        ):
            if item.isChecked():
                return index

        return -1

    def items(self):
        return list(self._items)