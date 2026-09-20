from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.services.service_order_service import (
    get_service_order,
    get_service_order_status_history,
    STATUS_REGISTRADO,
)
from app.services.service_order_status_visual import get_status_visual
from app.services.device_service import get_device
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.utils.identifiers import format_order_code


class TimelineRail(QWidget):
    """Riel vertical animado de la línea de tiempo."""

    def __init__(self, is_last=False, parent=None):
        super().__init__(parent)

        self.is_last = bool(is_last)
        self._phase = 0.0

        self.setFixedWidth(28)
        self.setMinimumHeight(82)

        self.timer = QTimer(self)
        self.timer.setInterval(45)
        self.timer.timeout.connect(self.advance)
        self.timer.start()

    def advance(self):
        self._phase = (self._phase + 0.055) % 1.0
        self.update()

    def paintEvent(self, event):
        del event

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        center_x = self.width() / 2.0
        dot_y = 14.0

        if not self.is_last:
            painter.setPen(
                QColor(218, 207, 236, 190)
            )
            painter.drawLine(
                center_x,
                dot_y + 7,
                center_x,
                self.height(),
            )

        pulse_y = (
            dot_y
            + 10
            + self._phase
            * max(
                1.0,
                self.height() - dot_y - 18,
            )
        )

        painter.setPen(Qt.PenStyle.NoPen)

        painter.setBrush(
            QColor(139, 88, 199, 65)
        )
        painter.drawEllipse(
            center_x - 4.5,
            pulse_y - 4.5,
            9,
            9,
        )

        painter.setBrush(
            QColor(139, 88, 199, 255)
        )
        painter.drawEllipse(
            center_x - 5,
            dot_y - 5,
            10,
            10,
        )

        painter.setBrush(
            QColor(255, 255, 255, 235)
        )
        painter.drawEllipse(
            center_x - 2,
            dot_y - 2,
            4,
            4,
        )

        painter.end()


class TimelineView(QWidget):
    """Vista independiente para consultar la línea de tiempo de un expediente."""

    back_requested = Signal()

    def __init__(self, order_id: int, parent=None):
        super().__init__(parent)

        self.order_id = order_id
        self.setObjectName("timelineView")

        self.setStyleSheet(
            """
            QWidget#timelineView {
                background: transparent;
            }

            QFrame#timelineHeader {
                background: transparent;
            }

            QLabel#timelineTitle {
                color: #292934;
                font-size: 27px;
                font-weight: 800;
            }

            QLabel#timelineSubtitle {
                color: #888894;
                font-size: 14px;
                font-weight: 500;
            }

            QFrame#timelineHero {
                background: rgba(255, 255, 255, 205);
                border: 1px solid rgba(255, 255, 255, 185);
                border-radius: 20px;
            }

            QLabel#timelineHeroCaption {
                color: #858591;
                font-size: 10px;
                font-weight: 800;
            }

            QLabel#timelineHeroValue {
                color: #6b46c1;
                font-size: 17px;
                font-weight: 800;
            }

            QLabel#timelineCount {
                color: #8b72d6;
                font-size: 12px;
                font-weight: 750;
            }

            QLabel#timelineStatus {
                font-size: 14px;
                font-weight: 800;
            }

            QLabel#timelineDate {
                color: #858591;
                font-size: 11px;
                font-weight: 600;
            }

            QLabel#timelineNote {
                color: #686875;
                font-size: 12px;
                font-weight: 500;
            }

            QLabel#timelineUser {
                color: #8b72d6;
                font-size: 11px;
                font-weight: 700;
            }

            QLabel#timelineEmpty {
                color: #858591;
                font-size: 13px;
                font-weight: 600;
                padding: 30px;
            }
            """
        )

        self.build_ui()
        self.load_data()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 22)
        root.setSpacing(14)

        header = QFrame()
        header.setObjectName("timelineHeader")
        header.setFixedHeight(70)

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(14)

        self.back_button = GlassButton(
            "←  Expediente",
            variant=GlassButton.GHOST,
        )
        self.back_button.setMinimumWidth(145)
        self.back_button.setMinimumHeight(44)
        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        header_layout.addWidget(
            self.back_button,
            0,
            Qt.AlignLeft | Qt.AlignVCenter,
        )

        title_box = QVBoxLayout()
        title_box.setSpacing(0)

        self.title_label = QLabel("Línea de tiempo")
        self.title_label.setObjectName("timelineTitle")
        self.title_label.setAlignment(Qt.AlignCenter)

        self.subtitle_label = QLabel(
            "Historial de movimientos del expediente"
        )
        self.subtitle_label.setObjectName("timelineSubtitle")
        self.subtitle_label.setAlignment(Qt.AlignCenter)

        title_box.addWidget(self.title_label)
        title_box.addWidget(self.subtitle_label)

        header_layout.addLayout(title_box, 1)

        spacer = QWidget()
        spacer.setFixedWidth(145)
        header_layout.addWidget(spacer)

        root.addWidget(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )
        self.scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        self.content = QWidget()

        content_layout = QVBoxLayout(self.content)
        content_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )
        content_layout.setSpacing(14)

        self.hero = QFrame()
        self.hero.setObjectName("timelineHero")

        hero_layout = QHBoxLayout(self.hero)
        hero_layout.setContentsMargins(
            18,
            14,
            18,
            14,
        )
        hero_layout.setSpacing(28)

        self.folio_caption = QLabel("EXPEDIENTE")
        self.folio_caption.setObjectName(
            "timelineHeroCaption"
        )

        self.folio_value = QLabel("-")
        self.folio_value.setObjectName(
            "timelineHeroValue"
        )

        folio_box = QVBoxLayout()
        folio_box.setSpacing(2)
        folio_box.addWidget(self.folio_caption)
        folio_box.addWidget(self.folio_value)

        hero_layout.addLayout(folio_box)

        self.device_caption = QLabel("EQUIPO")
        self.device_caption.setObjectName(
            "timelineHeroCaption"
        )

        self.device_value = QLabel("-")
        self.device_value.setObjectName(
            "timelineHeroValue"
        )
        self.device_value.setWordWrap(True)

        device_box = QVBoxLayout()
        device_box.setSpacing(2)
        device_box.addWidget(self.device_caption)
        device_box.addWidget(self.device_value)

        hero_layout.addLayout(
            device_box,
            1,
        )

        self.service_caption = QLabel("SERVICIO")
        self.service_caption.setObjectName(
            "timelineHeroCaption"
        )

        self.service_value = QLabel("-")
        self.service_value.setObjectName(
            "timelineHeroValue"
        )
        self.service_value.setWordWrap(True)

        service_box = QVBoxLayout()
        service_box.setSpacing(2)
        service_box.addWidget(self.service_caption)
        service_box.addWidget(self.service_value)

        hero_layout.addLayout(
            service_box,
            1,
        )

        self.count_label = QLabel("")
        self.count_label.setObjectName(
            "timelineCount"
        )

        hero_layout.addWidget(
            self.count_label,
            0,
            Qt.AlignRight | Qt.AlignVCenter,
        )

        content_layout.addWidget(self.hero)

        self.events_layout = QVBoxLayout()
        self.events_layout.setContentsMargins(
            8,
            2,
            8,
            8,
        )
        self.events_layout.setSpacing(0)

        content_layout.addLayout(
            self.events_layout
        )
        content_layout.addStretch()

        self.scroll.setWidget(
            self.content
        )

        root.addWidget(
            self.scroll,
            1,
        )

    def load_data(self):
        order = get_service_order(
            self.order_id
        )

        if order is None:
            self.folio_value.setText(
                "No encontrado"
            )
            self.device_value.setText("-")
            self.service_value.setText("-")
            self.count_label.setText(
                "Sin eventos"
            )
            self.clear_events()
            return

        self.folio_value.setText(
            format_order_code(
                order.folio
            )
        )

        device = None

        if order.device_id is not None:
            device = get_device(
                order.device_id
            )

        if device is not None:
            device_name = " ".join(
                part
                for part in (
                    device.brand or "",
                    device.model or "",
                )
                if part
            ).strip()

            self.device_value.setText(
                device_name
                or "Equipo no disponible"
            )
        else:
            self.device_value.setText(
                "Equipo no disponible"
            )

        self.service_value.setText(
            self.extract_service_name(
                order.failure_description
            )
        )

        history = (
            get_service_order_status_history(
                self.order_id
            )
        )

        self.count_label.setText(
            f"{len(history)} eventos"
            if history
            else "Sin eventos"
        )

        self.render_events(history)

    def clear_events(self):
        while self.events_layout.count():
            item = self.events_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

    def render_events(self, history):
        self.clear_events()

        if not history:
            empty_card = GlassCard(
                tint="clear",
                radius=20,
                shadow=True,
            )

            empty_layout = QVBoxLayout(
                empty_card
            )
            empty_layout.setContentsMargins(
                18,
                18,
                18,
                18,
            )

            empty = QLabel(
                "Todavía no hay movimientos registrados."
            )
            empty.setObjectName(
                "timelineEmpty"
            )
            empty.setAlignment(
                Qt.AlignCenter
            )

            empty_layout.addWidget(
                empty
            )

            self.events_layout.addWidget(
                empty_card
            )
            return

        for index, event in enumerate(history):
            row = QWidget()

            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(
                0,
                0,
                0,
                0,
            )
            row_layout.setSpacing(10)

            rail = TimelineRail(
                is_last=(
                    index == len(history) - 1
                )
            )

            row_layout.addWidget(
                rail,
                0,
                Qt.AlignTop,
            )

            card = GlassCard(
                tint="soft",
                radius=18,
                shadow=True,
            )

            card.setSizePolicy(
                QSizePolicy.Expanding,
                QSizePolicy.Minimum,
            )

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(
                16,
                13,
                16,
                13,
            )
            card_layout.setSpacing(3)

            status = (
                event.get("status")
                or STATUS_REGISTRADO
            )

            visual = get_status_visual(
                status
            )

            status_label = QLabel(
                visual.get(
                    "label",
                    status,
                )
            )

            status_label.setObjectName(
                "timelineStatus"
            )

            status_label.setStyleSheet(
                f"color: {visual.get('color', '#6b46c1')};"
            )

            card_layout.addWidget(
                status_label
            )

            date_label = QLabel(
                self.format_date(
                    event.get("created_at")
                )
            )

            date_label.setObjectName(
                "timelineDate"
            )

            card_layout.addWidget(
                date_label
            )

            note = (
                event.get("notes")
                or ""
            ).strip()

            if note:
                note_label = QLabel(
                    note
                )
                note_label.setObjectName(
                    "timelineNote"
                )
                note_label.setWordWrap(
                    True
                )

                card_layout.addWidget(
                    note_label
                )

            changed_by = event.get(
                "changed_by"
            )

            if changed_by:
                user_label = QLabel(
                    f"Usuario #{changed_by}"
                )

                user_label.setObjectName(
                    "timelineUser"
                )

                card_layout.addWidget(
                    user_label
                )

            row_layout.addWidget(
                card,
                1,
            )

            self.events_layout.addWidget(
                row
            )

    def extract_service_name(self, text):
        if not text:
            return "Sin servicio especificado"

        return (
            text.split(
                "\n",
                1,
            )[0].strip()
            or "Sin servicio especificado"
        )

    def format_date(self, value):
        if not value:
            return "Fecha no disponible"

        text = str(value).strip()

        if "T" in text:
            date_part, time_part = (
                text.split(
                    "T",
                    1,
                )
            )
        elif " " in text:
            date_part, time_part = (
                text.split(
                    " ",
                    1,
                )
            )
        else:
            return text

        time_part = time_part[:5]

        try:
            year, month, day = (
                int(part)
                for part in date_part.split(
                    "-"
                )
            )

            return (
                f"{day:02d}/{month:02d}/{year:04d}"
                f" • {time_part}"
            )

        except (
            TypeError,
            ValueError,
        ):
            return text