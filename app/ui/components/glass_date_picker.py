from __future__ import annotations

from PIL import Image, ImageFilter

from PySide6.QtCore import (
    QDate,
    QPoint,
    QRect,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


# ============================================================
# PALETA LOCAL
# ============================================================

PURPLE = QColor(139, 88, 199)
PURPLE_DARK = QColor(112, 66, 168)
PURPLE_LIGHT = QColor(185, 157, 223)

TEXT = QColor(45, 40, 53)
TEXT_SOFT = QColor(105, 98, 113)
TEXT_MUTED = QColor(145, 137, 153)

WHITE = QColor(255, 255, 255)

MONTH_NAMES = (
    "ENERO",
    "FEBRERO",
    "MARZO",
    "ABRIL",
    "MAYO",
    "JUNIO",
    "JULIO",
    "AGOSTO",
    "SEPTIEMBRE",
    "OCTUBRE",
    "NOVIEMBRE",
    "DICIEMBRE",
)

MONTH_SHORT = (
    "ENE",
    "FEB",
    "MAR",
    "ABR",
    "MAY",
    "JUN",
    "JUL",
    "AGO",
    "SEP",
    "OCT",
    "NOV",
    "DIC",
)

WEEK_NAMES = (
    "L",
    "M",
    "M",
    "J",
    "V",
    "S",
    "D",
)


# ============================================================
# BOTÓN GLASS INTERNO
# ============================================================

class _GlassButton(QPushButton):
    def __init__(
        self,
        text: str = "",
        *,
        selected: bool = False,
        compact: bool = False,
        parent: QWidget | None = None,
    ):
        super().__init__(text, parent)

        self._selected = selected
        self._compact = compact
        self._hover = False
        self._press = False

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setMouseTracking(True)

        self.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self.setFlat(True)

        if compact:
            self.setFixedSize(34, 34)
        else:
            self.setFixedHeight(30)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

    def set_selected(self, value: bool):
        if self._selected == value:
            return

        self._selected = value
        self.update()

    def mousePressEvent(self, event):
        self._press = True
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._press = False
        self.update()
        super().mouseReleaseEvent(event)

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self._press = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        rect = QRect(
            1,
            1,
            self.width() - 2,
            self.height() - 2,
        )

        radius = min(
            9,
            rect.height() / 2,
        )

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        if self._selected:
            fill = QColor(PURPLE)

            fill.setAlpha(
                205
                if not self._press
                else 230
            )

            painter.fillPath(
                path,
                fill,
            )

            painter.setPen(
                QPen(
                    QColor(
                        164,
                        116,
                        219,
                        225,
                    ),
                    1,
                )
            )

            painter.drawPath(path)

            text_color = WHITE

        elif self._hover:
            painter.fillPath(
                path,
                QColor(
                    247,
                    242,
                    251,
                    242,
                ),
            )

            painter.setPen(
                QPen(
                    QColor(
                        207,
                        190,
                        222,
                        200,
                    ),
                    1,
                )
            )

            painter.drawPath(path)

            text_color = TEXT

        else:
            text_color = TEXT

        font = QFont(
            "Segoe UI",
            9,
        )

        font.setWeight(
            QFont.Weight.DemiBold
            if self._selected
            else QFont.Weight.Medium
        )

        painter.setFont(font)
        painter.setPen(text_color)

        painter.drawText(
            rect,
            Qt.AlignmentFlag.AlignCenter,
            self.text(),
        )


# ============================================================
# SUPERFICIE GLASS DEL POPUP
# ============================================================

class _GlassPopupSurface(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        rect = QRect(
            1,
            1,
            self.width() - 2,
            self.height() - 2,
        )

        radius = 20

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        shadow_rect = rect.adjusted(
            2,
            3,
            -2,
            3,
        )

        shadow_path = QPainterPath()

        shadow_path.addRoundedRect(
            shadow_rect,
            radius,
            radius,
        )

        painter.fillPath(
            shadow_path,
            QColor(
                78,
                59,
                94,
                16,
            ),
        )

        painter.fillPath(
            path,
            QColor(
                255,
                255,
                255,
                244,
            ),
        )

        painter.save()

        painter.setClipPath(path)

        painter.fillRect(
            QRect(
                0,
                0,
                self.width(),
                48,
            ),
            QColor(
                245,
                238,
                251,
                32,
            ),
        )

        painter.fillRect(
            QRect(
                12,
                7,
                self.width() - 24,
                1,
            ),
            QColor(
                255,
                255,
                255,
                125,
            ),
        )

        painter.restore()

        painter.setPen(
            QPen(
                QColor(
                    218,
                    209,
                    225,
                    225,
                ),
                1,
            )
        )

        painter.drawPath(path)

        inner = QRect(
            2,
            2,
            self.width() - 4,
            self.height() - 4,
        )

        inner_path = QPainterPath()

        inner_path.addRoundedRect(
            inner,
            radius - 1,
            radius - 1,
        )

        painter.setPen(
            QPen(
                QColor(
                    255,
                    255,
                    255,
                    95,
                ),
                1,
            )
        )

        painter.drawPath(inner_path)


# ============================================================
# CELDA DE DÍA
# ============================================================

class _DayButton(_GlassButton):
    def __init__(
        self,
        qdate: QDate,
        *,
        current_month: bool,
        selected: bool,
        today: bool,
        parent=None,
    ):
        super().__init__(
            str(qdate.day()),
            selected=selected,
            compact=True,
            parent=parent,
        )

        self.qdate = qdate
        self.current_month = current_month
        self.today = today

        if not current_month:
            self.setEnabled(False)

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        rect = QRect(
            2,
            2,
            self.width() - 4,
            self.height() - 4,
        )

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            9,
            9,
        )

        if self._selected:
            painter.fillPath(
                path,
                QColor(
                    PURPLE.red(),
                    PURPLE.green(),
                    PURPLE.blue(),
                    215,
                ),
            )

            painter.setPen(
                QPen(
                    QColor(
                        164,
                        116,
                        219,
                        225,
                    ),
                    1,
                )
            )

            painter.drawPath(path)

            text_color = WHITE

        elif self._hover and self.isEnabled():
            painter.fillPath(
                path,
                QColor(
                    245,
                    239,
                    250,
                    235,
                ),
            )

            painter.setPen(
                QPen(
                    QColor(
                        207,
                        190,
                        222,
                        180,
                    ),
                    1,
                )
            )

            painter.drawPath(path)

            text_color = TEXT

        else:
            text_color = (
                TEXT
                if self.current_month
                else TEXT_MUTED
            )

        font = QFont(
            "Segoe UI",
            9,
        )

        font.setWeight(
            QFont.Weight.DemiBold
            if self._selected or self.today
            else QFont.Weight.Normal
        )

        painter.setFont(font)
        painter.setPen(text_color)

        painter.drawText(
            rect,
            Qt.AlignmentFlag.AlignCenter,
            self.text(),
        )

        if (
            self.today
            and self.isEnabled()
            and not self._selected
        ):
            painter.setPen(
                QPen(
                    QColor(
                        185,
                        157,
                        223,
                        220,
                    ),
                    1.2,
                )
            )

            painter.drawEllipse(
                QRect(
                    self.width() // 2 - 2,
                    self.height() // 2 - 2,
                    4,
                    4,
                )
            )


# ============================================================
# CUERPO DEL CALENDARIO
# ============================================================

class _CalendarBody(QWidget):
    date_clicked = Signal(QDate)

    def __init__(
        self,
        selected_date: QDate,
        parent=None,
    ):
        super().__init__(parent)

        self.selected_date = selected_date

        self.view_date = QDate(
            selected_date.year(),
            selected_date.month(),
            1,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.grid = QGridLayout(self)

        self.grid.setContentsMargins(
            15,
            2,
            15,
            10,
        )

        self.grid.setHorizontalSpacing(3)
        self.grid.setVerticalSpacing(3)

        self._build_week_header()
        self.rebuild()

    def _build_week_header(self):
        for index, name in enumerate(WEEK_NAMES):
            label = QLabel(name)

            label.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            label.setAttribute(
                Qt.WidgetAttribute.WA_TransparentForMouseEvents,
                True,
            )

            label.setStyleSheet(
                """
                QLabel {
                    background: transparent;
                    border: none;
                    color: #958E9F;
                    font-size: 9px;
                    font-weight: 600;
                }
                """
            )

            self.grid.addWidget(
                label,
                0,
                index,
            )

    def clear_days(self):
        while self.grid.count() > 7:
            item = self.grid.takeAt(7)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

    def rebuild(self):
        self.clear_days()

        year = self.view_date.year()
        month = self.view_date.month()

        first_day = QDate(
            year,
            month,
            1,
        )

        first_weekday = first_day.dayOfWeek()
        days_in_month = first_day.daysInMonth()

        previous_month = first_day.addMonths(-1)
        next_month = first_day.addMonths(1)

        previous_days = (
            previous_month.daysInMonth()
        )

        today = QDate.currentDate()

        cell = 0

        for row in range(6):
            for column in range(7):

                if cell < first_weekday - 1:
                    day = previous_days - (
                        first_weekday - 2 - cell
                    )

                    qdate = QDate(
                        previous_month.year(),
                        previous_month.month(),
                        day,
                    )

                    current = False

                elif (
                    cell
                    < first_weekday - 1
                    + days_in_month
                ):
                    day = (
                        cell
                        - (first_weekday - 2)
                    )

                    qdate = QDate(
                        year,
                        month,
                        day,
                    )

                    current = True

                else:
                    day = (
                        cell
                        - (
                            first_weekday
                            - 2
                            + days_in_month
                        )
                        + 1
                    )

                    qdate = QDate(
                        next_month.year(),
                        next_month.month(),
                        day,
                    )

                    current = False

                button = _DayButton(
                    qdate,
                    current_month=current,
                    selected=(
                        qdate == self.selected_date
                    ),
                    today=(
                        qdate == today
                    ),
                    parent=self,
                )

                button.clicked.connect(
                    lambda checked=False,
                    d=qdate:
                    self._date_selected(d)
                )

                self.grid.addWidget(
                    button,
                    row + 1,
                    column,
                )

                cell += 1

    def _date_selected(self, qdate: QDate):
        self.selected_date = qdate
        self.date_clicked.emit(qdate)


# ============================================================
# CAPA GLASS CON BLUR VISUAL
# ============================================================

class _BlurOverlay(QWidget):
    def __init__(
        self,
        source: QWidget,
        parent=None,
    ):
        super().__init__(parent)

        self.source = source
        self._pixmap = None

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )

        self.update_blur()

    def update_blur(self):
        pixmap = self.source.grab()

        if pixmap.isNull():
            return

        image = pixmap.toImage().convertToFormat(
            QImage.Format.Format_RGBA8888
        )

        width = image.width()
        height = image.height()

        bits = image.bits()

        data = bits.tobytes()

        pil_image = Image.frombytes(
            "RGBA",
            (width, height),
            data,
        )

        pil_image = pil_image.filter(
            ImageFilter.GaussianBlur(8)
        )

        blurred_data = pil_image.tobytes(
            "raw",
            "RGBA",
        )

        blurred_image = QImage(
            blurred_data,
            width,
            height,
            width * 4,
            QImage.Format.Format_RGBA8888,
        ).copy()

        self._pixmap = QPixmap.fromImage(
            blurred_image
        )

        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )

        if self._pixmap is not None:
            painter.drawPixmap(
                self.rect(),
                self._pixmap,
            )

        # Velo Glass sobre el blur
        painter.fillRect(
            self.rect(),
            QColor(
                255,
                255,
                255,
                68,
            ),
        )


# ============================================================
# SELECTOR MINI MES / AÑO
# ============================================================

class _SelectorPanel(QWidget):
    value_selected = Signal(int)

    def __init__(
        self,
        mode: str,
        current_value: int,
        parent=None,
    ):
        super().__init__(parent)

        self.mode = mode
        self.current_value = current_value

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setFixedSize(
            228,
            166,
        )

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            10,
            8,
            10,
            9,
        )

        layout.setSpacing(5)

        title = QLabel(
            "MES"
            if mode == "month"
            else "AÑO"
        )

        title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        title.setStyleSheet(
            """
            QLabel {
                background: transparent;
                border: none;
                color: #958E9F;
                font-size: 8px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            """
        )

        layout.addWidget(title)

        if mode == "month":
            self._build_months(layout)
        else:
            self._build_years(layout)

    def _build_months(
        self,
        parent_layout: QVBoxLayout,
    ):
        grid = QGridLayout()

        grid.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(3)

        for index, name in enumerate(
            MONTH_SHORT
        ):
            button = _GlassButton(
                name,
                selected=(
                    index + 1
                    == self.current_value
                ),
                parent=self,
            )

            button.setFixedSize(
                50,
                27,
            )

            button.clicked.connect(
                lambda checked=False,
                value=index + 1:
                self.value_selected.emit(
                    value
                )
            )

            grid.addWidget(
                button,
                index // 4,
                index % 4,
            )

        parent_layout.addLayout(grid)

    def _build_years(
        self,
        parent_layout: QVBoxLayout,
    ):
        current_year = self.current_value

        start_year = (
            current_year - 5
        )

        grid = QGridLayout()

        grid.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        grid.setHorizontalSpacing(4)
        grid.setVerticalSpacing(3)

        for index in range(12):
            year = start_year + index

            button = _GlassButton(
                str(year),
                selected=(
                    year == current_year
                ),
                parent=self,
            )

            button.setFixedSize(
                50,
                27,
            )

            button.clicked.connect(
                lambda checked=False,
                value=year:
                self.value_selected.emit(
                    value
                )
            )

            grid.addWidget(
                button,
                index // 4,
                index % 4,
            )

        parent_layout.addLayout(grid)

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        rect = QRect(
            1,
            1,
            self.width() - 2,
            self.height() - 2,
        )

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            15,
            15,
        )

        painter.fillPath(
            path,
            QColor(
                255,
                255,
                255,
                248,
            ),
        )

        painter.save()

        painter.setClipPath(path)

        painter.fillRect(
            QRect(
                0,
                0,
                self.width(),
                30,
            ),
            QColor(
                245,
                237,
                251,
                38,
            ),
        )

        painter.restore()

        painter.setPen(
            QPen(
                QColor(
                    205,
                    192,
                    216,
                    225,
                ),
                1,
            )
        )

        painter.drawPath(path)

        painter.setPen(
            QPen(
                QColor(
                    255,
                    255,
                    255,
                    115,
                ),
                1,
            )
        )

        painter.drawLine(
            12,
            6,
            self.width() - 12,
            6,
        )


# ============================================================
# POPUP GLASS
# ============================================================

class GlassCalendarPopup(QWidget):
    date_selected = Signal(QDate)

    def __init__(
        self,
        selected_date: QDate,
        parent=None,
    ):
        super().__init__(
            parent,
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setFixedSize(
            280,
            340,
        )

        self.selected_date = selected_date
        self.mode = "days"
        self.selector = None
        self.blur_overlay = None

        # ----------------------------------------------------
        # SUPERFICIE
        # ----------------------------------------------------

        self.surface = _GlassPopupSurface(
            self
        )

        self.surface.setGeometry(
            0,
            0,
            self.width(),
            self.height(),
        )

        # ----------------------------------------------------
        # CUERPO
        # ----------------------------------------------------

        self.body = _CalendarBody(
            self.selected_date,
            self,
        )

        self.body.setGeometry(
            0,
            68,
            self.width(),
            260,
        )

        # ----------------------------------------------------
        # HEADER
        # ----------------------------------------------------

        self.header = QWidget(self)

        self.header.setGeometry(
            10,
            10,
            self.width() - 20,
            48,
        )

        self.header.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self._build_header()

        self.body.date_clicked.connect(
            self._on_date_clicked
        )

    # ========================================================
    # HEADER
    # ========================================================

    def _build_header(self):
        layout = QHBoxLayout(
            self.header
        )

        layout.setContentsMargins(
            2,
            0,
            2,
            0,
        )

        layout.setSpacing(1)

        self.previous_button = _GlassButton(
            "‹",
            compact=True,
            parent=self.header,
        )

        self.previous_button.clicked.connect(
            self._previous_month
        )

        layout.addWidget(
            self.previous_button
        )

        self.title_container = QWidget(
            self.header
        )

        self.title_container.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        title_layout = QHBoxLayout(
            self.title_container
        )

        title_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        title_layout.setSpacing(1)

        # ----------------------------------------------------
        # MES
        # ----------------------------------------------------

        self.month_button = QPushButton(
            parent=self.title_container
        )

        self.month_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.month_button.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self.month_button.setStyleSheet(
            """
            QPushButton {
                background: transparent;
                border: none;
                color: #2D2835;
                padding: 0 1px;
                font-size: 10px;
                font-weight: 700;
            }

            QPushButton:hover {
                color: #8B58C7;
            }

            QPushButton:pressed {
                color: #7042A8;
            }
            """
        )

        self.month_button.clicked.connect(
            self._open_month_selector
        )

        title_layout.addWidget(
            self.month_button
        )

        # ----------------------------------------------------
        # AÑO
        # ----------------------------------------------------

        self.year_button = QPushButton(
            parent=self.title_container
        )

        self.year_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.year_button.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self.year_button.setStyleSheet(
            """
            QPushButton {
                background: transparent;
                border: none;
                color: #958E9F;
                padding: 0 1px;
                font-size: 10px;
                font-weight: 600;
            }

            QPushButton:hover {
                color: #8B58C7;
            }

            QPushButton:pressed {
                color: #7042A8;
            }
            """
        )

        self.year_button.clicked.connect(
            self._open_year_selector
        )

        title_layout.addWidget(
            self.year_button
        )

        layout.addWidget(
            self.title_container,
            1,
        )

        # ----------------------------------------------------
        # SIGUIENTE
        # ----------------------------------------------------

        self.next_button = _GlassButton(
            "›",
            compact=True,
            parent=self.header,
        )

        self.next_button.clicked.connect(
            self._next_month
        )

        layout.addWidget(
            self.next_button
        )

        self._update_title()

    def _update_title(self):
        month = MONTH_NAMES[
            self.body.view_date.month() - 1
        ]

        year = self.body.view_date.year()

        self.month_button.setText(
            month
        )

        self.year_button.setText(
            str(year)
        )

    # ========================================================
    # NAVEGACIÓN
    # ========================================================

    def _previous_month(self):
        self._close_selector()

        self.body.view_date = (
            self.body.view_date.addMonths(-1)
        )

        self.body.rebuild()
        self._update_title()

    def _next_month(self):
        self._close_selector()

        self.body.view_date = (
            self.body.view_date.addMonths(1)
        )

        self.body.rebuild()
        self._update_title()

    # ========================================================
    # FECHA
    # ========================================================

    def _on_date_clicked(
        self,
        qdate: QDate,
    ):
        self.selected_date = qdate

        self.date_selected.emit(
            qdate
        )

        self.close()

    # ========================================================
    # BLUR
    # ========================================================

    def _show_blur(self):
        self._hide_blur()

        self.blur_overlay = _BlurOverlay(
            self.body,
            self,
        )

        self.blur_overlay.setGeometry(
            self.body.geometry()
        )

        self.blur_overlay.show()
        self.blur_overlay.raise_()

    def _hide_blur(self):
        if self.blur_overlay is not None:
            overlay = self.blur_overlay

            self.blur_overlay = None

            overlay.close()
            overlay.deleteLater()

    # ========================================================
    # SELECTOR MES
    # ========================================================

    def _open_month_selector(self):
        if self.mode == "month":
            self._close_selector()
            return

        self._close_selector()

        self.mode = "month"

        self._show_blur()

        self.selector = _SelectorPanel(
            "month",
            self.body.view_date.month(),
            self,
        )

        self._position_selector()

        self.selector.value_selected.connect(
            self._month_selected
        )

        self.selector.show()
        self.selector.raise_()

    def _month_selected(
        self,
        month: int,
    ):
        self.body.view_date = QDate(
            self.body.view_date.year(),
            month,
            1,
        )

        self.body.rebuild()
        self._update_title()

        self._close_selector()

    # ========================================================
    # SELECTOR AÑO
    # ========================================================

    def _open_year_selector(self):
        if self.mode == "year":
            self._close_selector()
            return

        self._close_selector()

        self.mode = "year"

        self._show_blur()

        self.selector = _SelectorPanel(
            "year",
            self.body.view_date.year(),
            self,
        )

        self._position_selector()

        self.selector.value_selected.connect(
            self._year_selected
        )

        self.selector.show()
        self.selector.raise_()

    def _year_selected(
        self,
        year: int,
    ):
        self.body.view_date = QDate(
            year,
            self.body.view_date.month(),
            1,
        )

        self.body.rebuild()
        self._update_title()

        self._close_selector()

    # ========================================================
    # POSICIÓN SELECTOR
    # ========================================================

    def _position_selector(self):
        if self.selector is None:
            return

        x = (
            self.width()
            - self.selector.width()
        ) // 2

        y = 72

        self.selector.move(
            x,
            y,
        )

    # ========================================================
    # CERRAR SELECTOR
    # ========================================================

    def _close_selector(self):
        self._hide_blur()

        if self.selector is not None:
            selector = self.selector

            self.selector = None

            selector.close()
            selector.deleteLater()

        self.mode = "days"

    # ========================================================
    # CLICK EXTERIOR
    # ========================================================

    def mousePressEvent(self, event):
        if self.mode != "days":
            if (
                self.selector is not None
                and not self.selector.geometry().contains(
                    event.position().toPoint()
                )
            ):
                self._close_selector()

                event.accept()
                return

        super().mousePressEvent(event)

    # ========================================================
    # TECLADO
    # ========================================================

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self.mode != "days":
                self._close_selector()

                event.accept()
                return

            self.close()

            event.accept()
            return

        super().keyPressEvent(event)

    # ========================================================
    # SHOW
    # ========================================================

    def showEvent(self, event):
        self._update_title()

        super().showEvent(event)


# ============================================================
# DATE PICKER PRINCIPAL
# ============================================================

class GlassDatePicker(QWidget):
    dateChanged = Signal(QDate)

    def __init__(
        self,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)

        self._date = QDate.currentDate()
        self._placeholder = (
            "Seleccionar fecha"
        )

        self._hover = False
        self._press = False
        self._focus = False

        self._popup = None

        self.setFixedHeight(42)

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setMouseTracking(True)

        self.setFocusPolicy(
            Qt.FocusPolicy.StrongFocus
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

    # ========================================================
    # API
    # ========================================================

    def setPlaceholderText(
        self,
        text: str,
    ):
        self._placeholder = (
            text or "Seleccionar fecha"
        )

        self.update()

    def placeholderText(self) -> str:
        return self._placeholder

    def setDate(
        self,
        qdate: QDate,
    ):
        if not qdate.isValid():
            return

        self._date = qdate

        self.update()

        self.dateChanged.emit(
            qdate
        )

    def date(self) -> QDate:
        return self._date

    def text(self) -> str:
        return self._date.toString(
            "dd/MM/yyyy"
        )

    # ========================================================
    # EVENTOS
    # ========================================================

    def enterEvent(self, event):
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if (
            event.button()
            == Qt.MouseButton.LeftButton
        ):
            self._press = True
            self._focus = True

            self.setFocus()
            self.update()

        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if (
            event.button()
            == Qt.MouseButton.LeftButton
        ):
            self._press = False
            self.update()

            self._open_popup()

        super().mouseReleaseEvent(event)

    def focusInEvent(self, event):
        self._focus = True
        self.update()

        super().focusInEvent(event)

    def focusOutEvent(self, event):
        self._focus = False
        self.update()

        super().focusOutEvent(event)

    # ========================================================
    # POPUP
    # ========================================================

    def _open_popup(self):
        if self._popup is not None:
            self._popup.close()
            self._popup.deleteLater()
            self._popup = None

        self._popup = GlassCalendarPopup(
            self._date,
            self.window(),
        )

        self._popup.date_selected.connect(
            self._date_selected
        )

        self._popup.destroyed.connect(
            self._popup_destroyed
        )

        popup = self._popup

        global_pos = self.mapToGlobal(
            QPoint(
                0,
                self.height() + 7,
            )
        )

        screen = QApplication.screenAt(
            global_pos
        )

        if screen is not None:
            available = (
                screen.availableGeometry()
            )

            if (
                global_pos.x()
                + popup.width()
                > available.right()
            ):
                global_pos.setX(
                    available.right()
                    - popup.width()
                )

            if (
                global_pos.y()
                + popup.height()
                > available.bottom()
            ):
                global_pos.setY(
                    self.mapToGlobal(
                        QPoint()
                    ).y()
                    - popup.height()
                    - 7
                )

        popup.move(global_pos)

        popup.show()
        popup.raise_()

    def _date_selected(
        self,
        qdate: QDate,
    ):
        self.setDate(qdate)

    def _popup_destroyed(self):
        self._popup = None

    # ========================================================
    # PINTURA
    # ========================================================

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        rect = QRect(
            1,
            1,
            self.width() - 2,
            self.height() - 2,
        )

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            13,
            13,
        )

        if self._press:
            background = QColor(
                247,
                242,
                251,
                235,
            )

        elif self._hover:
            background = QColor(
                255,
                255,
                255,
                235,
            )

        else:
            background = QColor(
                255,
                255,
                255,
                220,
            )

        painter.fillPath(
            path,
            background,
        )

        border_alpha = (
            235
            if self._hover or self._focus
            else 205
        )

        border = QColor(
            218,
            210,
            224,
            border_alpha,
        )

        if self._focus:
            border = QColor(
                185,
                157,
                223,
                205,
            )

        painter.setPen(
            QPen(
                border,
                1,
            )
        )

        painter.drawPath(path)

        painter.setPen(
            QPen(
                QColor(
                    255,
                    255,
                    255,
                    115,
                ),
                1,
            )
        )

        painter.drawLine(
            13,
            4,
            self.width() - 13,
            4,
        )

        # ====================================================
        # ICONO CALENDARIO
        # ====================================================

        icon_x = 14
        icon_y = 12

        icon_rect = QRect(
            icon_x,
            icon_y,
            18,
            18,
        )

        icon_path = QPainterPath()

        icon_path.addRoundedRect(
            icon_rect,
            4,
            4,
        )

        painter.setPen(
            QPen(
                QColor(
                    139,
                    88,
                    199,
                    210,
                ),
                1.4,
            )
        )

        painter.drawPath(
            icon_path
        )

        painter.drawLine(
            icon_x + 1,
            icon_y + 6,
            icon_x + 17,
            icon_y + 6,
        )

        painter.drawLine(
            icon_x + 5,
            icon_y - 1,
            icon_x + 5,
            icon_y + 4,
        )

        painter.drawLine(
            icon_x + 13,
            icon_y - 1,
            icon_x + 13,
            icon_y + 4,
        )

        # ====================================================
        # TEXTO
        # ====================================================

        text_rect = QRect(
            43,
            0,
            self.width() - 78,
            self.height(),
        )

        painter.setFont(
            QFont(
                "Segoe UI",
                10,
                QFont.Weight.Medium,
            )
        )

        painter.setPen(TEXT)

        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignVCenter
            | Qt.AlignmentFlag.AlignLeft,
            self.text()
            if self._date.isValid()
            else self._placeholder,
        )

        # ====================================================
        # CHEVRON
        # ====================================================

        cx = self.width() - 19
        cy = self.height() // 2

        chevron = QPainterPath()

        chevron.moveTo(
            cx - 4,
            cy - 2,
        )

        chevron.lineTo(
            cx,
            cy + 2,
        )

        chevron.lineTo(
            cx + 4,
            cy - 2,
        )

        painter.setPen(
            QPen(
                QColor(
                    145,
                    137,
                    153,
                    210,
                ),
                1.5,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
        )

        painter.drawPath(
            chevron
        )

    # ========================================================
    # TECLADO
    # ========================================================

    def keyPressEvent(self, event):
        if event.key() in (
            Qt.Key.Key_Return,
            Qt.Key.Key_Enter,
            Qt.Key.Key_Space,
            Qt.Key.Key_Down,
        ):
            self._open_popup()
            return

        super().keyPressEvent(event)