from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QFrame,
    QSizePolicy,
)

from app.services.service_order_service import get_service_order
from app.services.service_order_status_visual import get_status_visual
from app.services.client_service import get_client
from app.services.device_service import get_device
from app.utils.identifiers import (
    format_client_code,
    format_device_code,
    format_order_code,
)


class ExpedienteView(QWidget):
    """Vista compacta y operativa del expediente de servicio."""

    back_requested = Signal()

    def __init__(self, order_id: int, parent=None):
        super().__init__(parent)

        self.order_id = order_id

        self.setObjectName("expedienteView")

        self.setup_ui()
        self.load_data()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def setup_ui(self):
        self.setStyleSheet(
            """
            QWidget#expedienteView {
                background: #f7f7fb;
            }

            QFrame#headerFrame {
                background: white;
                border-bottom: 1px solid #e5e5eb;
            }

            QFrame#heroCard,
            QFrame#infoCard,
            QFrame#financeCard,
            QFrame#notesCard {
                background: white;
                border: 1px solid #e4e4eb;
                border-radius: 12px;
            }

            QPushButton#backButton {
                background: transparent;
                border: none;
                color: #6b46c1;
                font-size: 14px;
                font-weight: 600;
                padding: 8px 10px;
                border-radius: 8px;
            }

            QPushButton#backButton:hover {
                background: #f1edff;
            }

            QPushButton#editButton {
                background: #eeeafc;
                color: #6b46c1;
                border: none;
                border-radius: 8px;
                padding: 9px 18px;
                font-size: 13px;
                font-weight: 600;
            }

            QPushButton#editButton:disabled {
                background: #eeeeF2;
                color: #aaaab3;
            }

            QLabel#pageTitle {
                color: #292934;
                font-size: 27px;
                font-weight: 800;
            }

            QLabel#pageSubtitle {
                color: #888894;
                font-size: 14px;
                font-weight: 500;
            }

            /* --------------------------------------------------------
               HERO
               -------------------------------------------------------- */

            QLabel#heroCaption {
                color: #292934;
                font-size: 11px;
                font-weight: 800;
            }

            QLabel#heroFolio {
                color: #6b46c1;
                font-size: 22px;
                font-weight: 800;
            }

            QLabel#heroDevice {
                color: #6b46c1;
                font-size: 20px;
                font-weight: 800;
            }

            QLabel#heroService {
                color: #8b72d6;
                font-size: 16px;
                font-weight: 700;
            }

            QLabel#statusBadge {
                background: #eeeafd;
                color: #6b46c1;
                border-radius: 8px;
                padding: 8px 14px;
                font-size: 13px;
                font-weight: 800;
            }

            /* --------------------------------------------------------
               TITULOS Y CAMPOS
               -------------------------------------------------------- */

            QLabel#sectionTitle {
                color: #292934;
                font-size: 15px;
                font-weight: 700;
            }

            QLabel#sectionId {
                color: #292934;
                font-size: 15px;
                font-weight: 700;
                font-style: italic;
            }

            QLabel#fieldLabel {
                color: #858591;
                font-size: 11px;
                font-weight: 600;
            }

            QLabel#fieldValue {
                color: #292934;
                font-size: 15px;
                font-weight: 750;
            }

            QLabel#fieldValueNormal {
                color: #292934;
                font-size: 15px;
                font-weight: 700;
            }

            QLabel#fieldValueHighlight {
                color: #8b72d6;
                font-size: 16px;
                font-weight: 750;
            }

            /* --------------------------------------------------------
               FINANZAS
               -------------------------------------------------------- */

            QLabel#moneyLabel {
                color: #858591;
                font-size: 11px;
                font-weight: 600;
            }

            QLabel#moneyValue {
                color: #292934;
                font-size: 18px;
                font-weight: 800;
            }

            QLabel#moneyBalance {
                color: #6b46c1;
                font-size: 19px;
                font-weight: 800;
            }

            /* --------------------------------------------------------
               NOTAS / OBSERVACIONES
               -------------------------------------------------------- */

            QLabel#notesText {
                color: #292934;
                font-size: 15px;
                font-weight: 750;
                line-height: 1.35;
            }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 22)
        root.setSpacing(14)

        # ==============================================================
        # HEADER
        # ==============================================================

        header = QFrame()
        header.setObjectName("headerFrame")
        header.setFixedHeight(76)

        header_layout = QGridLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)

        self.back_button = QPushButton("←  Servicios")
        self.back_button.setObjectName("backButton")
        self.back_button.setCursor(Qt.PointingHandCursor)
        self.back_button.clicked.connect(self.back_requested.emit)

        header_layout.addWidget(
            self.back_button,
            0,
            0,
            Qt.AlignLeft | Qt.AlignVCenter,
        )

        title_layout = QVBoxLayout()
        title_layout.setSpacing(0)

        self.page_title = QLabel("Expediente")
        self.page_title.setObjectName("pageTitle")
        self.page_title.setAlignment(Qt.AlignCenter)

        self.page_subtitle = QLabel("Detalle del servicio")
        self.page_subtitle.setObjectName("pageSubtitle")
        self.page_subtitle.setAlignment(Qt.AlignCenter)

        title_layout.addWidget(self.page_title)
        title_layout.addWidget(self.page_subtitle)

        header_layout.addLayout(
            title_layout,
            0,
            1,
        )

        self.edit_button = QPushButton("Editar")
        self.edit_button.setObjectName("editButton")
        self.edit_button.setEnabled(False)

        header_layout.addWidget(
            self.edit_button,
            0,
            2,
            Qt.AlignRight | Qt.AlignVCenter,
        )

        header_layout.setColumnStretch(0, 1)
        header_layout.setColumnStretch(1, 2)
        header_layout.setColumnStretch(2, 1)

        root.addWidget(header)

        # ==============================================================
        # HERO
        # ==============================================================

        self.hero_card = QFrame()
        self.hero_card.setObjectName("heroCard")
        self.hero_card.setMinimumHeight(108)
        self.hero_card.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed,
        )

        hero_layout = QHBoxLayout(self.hero_card)
        hero_layout.setContentsMargins(20, 16, 20, 16)
        hero_layout.setSpacing(24)

        # Folio
        folio_layout = QVBoxLayout()
        folio_layout.setSpacing(2)

        folio_caption = QLabel("ORDEN")
        folio_caption.setObjectName("heroCaption")

        self.folio_label = QLabel("-")
        self.folio_label.setObjectName("heroFolio")

        folio_layout.addWidget(folio_caption)
        folio_layout.addWidget(self.folio_label)

        hero_layout.addLayout(folio_layout)

        separator = QFrame()
        separator.setFrameShape(QFrame.VLine)
        separator.setFrameShadow(QFrame.Plain)
        separator.setStyleSheet(
            "background: #e6e6ed; max-width: 1px;"
        )

        hero_layout.addWidget(separator)

        # Equipo
        device_layout = QVBoxLayout()
        device_layout.setSpacing(2)

        device_caption = QLabel("EQUIPO")
        device_caption.setObjectName("heroCaption")

        self.device_label = QLabel("-")
        self.device_label.setObjectName("heroDevice")
        self.device_label.setWordWrap(True)

        device_layout.addWidget(device_caption)
        device_layout.addWidget(self.device_label)

        hero_layout.addLayout(device_layout, 1)

        # ID del equipo
        device_id_layout = QVBoxLayout()
        device_id_layout.setSpacing(2)

        device_id_caption = QLabel("ID EQUIPO")
        device_id_caption.setObjectName("heroCaption")

        self.device_id_label = QLabel("-")
        self.device_id_label.setObjectName("heroDevice")

        device_id_layout.addWidget(device_id_caption)
        device_id_layout.addWidget(self.device_id_label)

        hero_layout.addLayout(device_id_layout)

        # Servicio
        service_layout = QVBoxLayout()
        service_layout.setSpacing(2)

        service_caption = QLabel("SERVICIO SOLICITADO")
        service_caption.setObjectName("heroCaption")

        self.service_label = QLabel("-")
        self.service_label.setObjectName("heroService")
        self.service_label.setWordWrap(False)
        self.service_label.setMaximumHeight(42)

        service_layout.addWidget(service_caption)
        service_layout.addWidget(self.service_label)

        hero_layout.addLayout(service_layout, 2)

        # Estado
        self.status_label = QLabel("-")
        self.status_label.setObjectName("statusBadge")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setMinimumWidth(145)

        hero_layout.addWidget(self.status_label)

        root.addWidget(self.hero_card)

        # ==============================================================
        # CLIENTE + EQUIPO
        # ==============================================================

        info_grid = QGridLayout()
        info_grid.setContentsMargins(0, 0, 0, 0)
        info_grid.setHorizontalSpacing(14)
        info_grid.setVerticalSpacing(0)

        # Cliente
        client_card = self.create_card("CLIENTE")
        client_layout = client_card.layout()

        client_title_layout = QHBoxLayout()
        client_title_layout.setSpacing(8)

        client_title_layout.addWidget(
            self.section_label("CLIENTE")
        )

        self.client_id_label = QLabel("-")
        self.client_id_label.setObjectName("sectionId")

        client_title_layout.addWidget(
            self.client_id_label
        )

        client_title_layout.addStretch()

        self.client_name = self.create_field(
            client_layout,
            "Nombre",
            highlight=True,
        )

        self.client_phone = self.create_field(
            client_layout,
            "Teléfono",
        )

        self.client_email = self.create_field(
            client_layout,
            "Correo",
        )

        client_row = QHBoxLayout()
        client_row.setSpacing(28)

        client_row.addLayout(self.client_name[0], 2)
        client_row.addLayout(self.client_phone[0], 1)
        client_row.addLayout(self.client_email[0], 2)

        self.clear_layout(client_layout)

        client_layout.addLayout(
            client_title_layout
        )

        client_layout.addLayout(client_row)

        # Equipo
        equipment_card = self.create_card("EQUIPO")
        equipment_layout = equipment_card.layout()

        self.brand_model = self.create_field(
            equipment_layout,
            "Marca / Modelo",
            highlight=True,
        )

        self.imei = self.create_field(
            equipment_layout,
            "IMEI",
        )

        self.serial = self.create_field(
            equipment_layout,
            "Serie",
        )

        equipment_row = QHBoxLayout()
        equipment_row.setSpacing(28)

        equipment_row.addLayout(self.brand_model[0], 2)
        equipment_row.addLayout(self.imei[0], 2)
        equipment_row.addLayout(self.serial[0], 1)

        self.clear_layout(equipment_layout)

        equipment_layout.addWidget(
            self.section_label("EQUIPO")
        )

        equipment_layout.addLayout(equipment_row)

        info_grid.addWidget(client_card, 0, 0)
        info_grid.addWidget(equipment_card, 0, 1)

        info_grid.setColumnStretch(0, 1)
        info_grid.setColumnStretch(1, 1)

        root.addLayout(info_grid)

        # ==============================================================
        # SERVICIO + FINANZAS
        # ==============================================================

        lower_grid = QGridLayout()
        lower_grid.setContentsMargins(0, 0, 0, 0)
        lower_grid.setHorizontalSpacing(14)
        lower_grid.setVerticalSpacing(0)

        # Servicio
        service_card = self.create_card("SERVICIO")
        service_layout = service_card.layout()

        service_details = QGridLayout()
        service_details.setHorizontalSpacing(32)
        service_details.setVerticalSpacing(12)

        self.technician = self.create_grid_field(
            service_details,
            0,
            0,
            "Técnico asignado",
            highlight=True,
        )

        self.received = self.create_grid_field(
            service_details,
            0,
            1,
            "Registrado",
        )

        self.estimated = self.create_grid_field(
            service_details,
            0,
            2,
            "Entrega estimada",
        )

        self.completed = self.create_grid_field(
            service_details,
            1,
            0,
            "Terminado",
        )

        self.delivered = self.create_grid_field(
            service_details,
            1,
            1,
            "Entregado",
        )

        self.security = self.create_grid_field(
            service_details,
            1,
            2,
            "Seguridad",
        )

        service_layout.addLayout(service_details)

        # Finanzas
        finance_card = self.create_card("FINANZAS")
        finance_layout = finance_card.layout()

        money_layout = QHBoxLayout()
        money_layout.setSpacing(28)

        self.price_value = self.create_money_field(
            money_layout,
            "Cotización",
        )

        self.advance_value = self.create_money_field(
            money_layout,
            "Anticipo",
        )

        self.balance_value = self.create_money_field(
            money_layout,
            "Saldo",
            balance=True,
        )

        finance_layout.addLayout(money_layout)

        payment_layout = QHBoxLayout()
        payment_layout.setSpacing(8)

        payment_caption = QLabel("Método:")
        payment_caption.setObjectName("moneyLabel")

        self.payment_value = QLabel("-")
        self.payment_value.setObjectName("fieldValueNormal")

        payment_layout.addWidget(payment_caption)
        payment_layout.addWidget(self.payment_value)
        payment_layout.addStretch()

        finance_layout.addLayout(payment_layout)

        lower_grid.addWidget(service_card, 0, 0)
        lower_grid.addWidget(finance_card, 0, 1)

        lower_grid.setColumnStretch(0, 2)
        lower_grid.setColumnStretch(1, 1)

        root.addLayout(lower_grid)

        # ==============================================================
        # NOTAS
        # ==============================================================

        self.notes_card = self.create_card(
            "NOTAS / OBSERVACIONES"
        )

        notes_layout = self.notes_card.layout()

        self.notes_text = QLabel("-")
        self.notes_text.setObjectName("notesText")
        self.notes_text.setWordWrap(True)
        self.notes_text.setMinimumHeight(48)
        self.notes_text.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Preferred,
        )

        notes_layout.addWidget(self.notes_text)

        root.addWidget(self.notes_card)

        # ==============================================================
        # ESPACIO RESERVADO PARA ACCIONES
        # ==============================================================

        root.addStretch()

    # ------------------------------------------------------------------
    # Helpers UI
    # ------------------------------------------------------------------

    def create_card(self, title: str) -> QFrame:
        card = QFrame()
        card.setObjectName("infoCard")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 15)
        layout.setSpacing(10)

        layout.addWidget(
            self.section_label(title)
        )

        return card

    def section_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    def create_field(
        self,
        parent_layout,
        label_text: str,
        highlight: bool = False,
    ):
        layout = QVBoxLayout()
        layout.setSpacing(2)

        label = QLabel(label_text)
        label.setObjectName("fieldLabel")

        value = QLabel("-")

        if highlight:
            value.setObjectName("fieldValueHighlight")
        else:
            value.setObjectName("fieldValue")

        value.setWordWrap(True)

        layout.addWidget(label)
        layout.addWidget(value)

        return layout, value

    def create_grid_field(
        self,
        grid,
        row: int,
        column: int,
        label_text: str,
        highlight: bool = False,
    ):
        container = QWidget()

        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        label = QLabel(label_text)
        label.setObjectName("fieldLabel")

        value = QLabel("-")

        if highlight:
            value.setObjectName("fieldValueHighlight")
        else:
            value.setObjectName("fieldValue")

        value.setWordWrap(True)

        layout.addWidget(label)
        layout.addWidget(value)

        grid.addWidget(
            container,
            row,
            column,
        )

        return value

    def create_money_field(
        self,
        parent_layout,
        label_text: str,
        balance: bool = False,
    ):
        layout = QVBoxLayout()
        layout.setSpacing(1)

        label = QLabel(label_text)
        label.setObjectName("moneyLabel")

        value = QLabel("$0.00")

        if balance:
            value.setObjectName("moneyBalance")
        else:
            value.setObjectName("moneyValue")

        layout.addWidget(label)
        layout.addWidget(value)

        parent_layout.addLayout(layout)

        return value

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)

            widget = item.widget()
            child_layout = item.layout()

            if widget is not None:
                widget.deleteLater()

            if child_layout is not None:
                self.clear_layout(child_layout)

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------

    def load_data(self):
        order = get_service_order(self.order_id)

        if order is None:
            self.page_subtitle.setText(
                "No se encontró el expediente"
            )
            return

        client = None
        device = None

        if order.client_id is not None:
            client = get_client(order.client_id)

        if order.device_id is not None:
            device = get_device(order.device_id)

        # --------------------------------------------------------------
        # Hero
        # --------------------------------------------------------------

        self.folio_label.setText(
            format_order_code(order.folio)
        )

        status = order.status or "REGISTRADO"

        if status == "RECIBIDO":
            status = "REGISTRADO"

        visual = get_status_visual(status)

        self.status_label.setText(
            visual["label"]
        )

        self.status_label.setStyleSheet(
            f"""
            background-color: {visual["color"]}22;
            color: {visual["color"]};
            border-radius: 8px;
            padding: 8px 14px;
            font-size: 13px;
            font-weight: 800;
            """
        )

        if device:
            code = format_device_code(
                device.client_device_number
            )

            brand = (device.brand or "").strip()
            model = (device.model or "").strip()

            device_name = " ".join(
                part
                for part in [brand, model]
                if part
            )

            self.device_id_label.setText(
                code
            )

            if device_name:
                self.device_label.setText(
                    device_name
                )
            else:
                self.device_label.setText(
                    "Equipo sin identificar"
                )
        else:
            self.device_id_label.setText("-")

            self.device_label.setText(
                "Equipo sin identificar"
            )

        # IMPORTANTE:
        # Aquí mostramos únicamente el nombre del servicio.
        # La descripción extensa queda fuera del HERO.
        self.service_label.setText(
            self.extract_service_name(
                order.failure_description
            )
        )

        # --------------------------------------------------------------
        # Cliente
        # --------------------------------------------------------------

        if client:
            client_code = format_client_code(
                client.client_number
            )

            client_name = (
                client.name.strip()
                or "Sin nombre"
            )

            self.client_id_label.setText(
                client_code
            )

            self.client_name[1].setText(
                client_name
            )

            self.client_phone[1].setText(
                client.phone or "Sin teléfono"
            )

            self.client_email[1].setText(
                getattr(client, "email", "")
                or "Sin correo"
            )
        else:
            self.client_id_label.setText("-")

            self.client_name[1].setText(
                "Sin cliente"
            )

            self.client_phone[1].setText("-")
            self.client_email[1].setText("-")

        # --------------------------------------------------------------
        # Equipo
        # --------------------------------------------------------------

        if device:
            code = format_device_code(
                device.client_device_number
            )

            brand = device.brand or ""
            model = device.model or ""

            brand_model = " ".join(
                part
                for part in [brand, model]
                if part
            )

            if brand_model:
                self.brand_model[1].setText(
                    brand_model
                )
            else:
                self.brand_model[1].setText(
                    "Sin marca / modelo"
                )

            self.imei[1].setText(
                device.imei or "Sin IMEI"
            )

            self.serial[1].setText(
                device.serial_number
                or "Sin número de serie"
            )
        else:
            self.brand_model[1].setText("-")
            self.imei[1].setText("-")
            self.serial[1].setText("-")

        # --------------------------------------------------------------
        # Servicio
        # --------------------------------------------------------------

        self.technician.setText(
            order.technician or "Sin asignar"
        )

        self.received.setText(
            order.received_at or "-"
        )

        self.estimated.setText(
            order.estimated_delivery_at or "-"
        )

        self.completed.setText(
            order.completed_at or "-"
        )

        self.delivered.setText(
            order.delivered_at or "-"
        )

        self.security.setText(
            self.extract_note_value(
                order.notes,
                "Seguridad",
            )
        )

        # --------------------------------------------------------------
        # Finanzas
        # --------------------------------------------------------------

        self.price_value.setText(
            self.money(order.price)
        )

        self.advance_value.setText(
            self.money(order.advance)
        )

        self.balance_value.setText(
            self.money(order.balance)
        )

        self.payment_value.setText(
            order.payment_method
            or "No especificado"
        )

        # --------------------------------------------------------------
        # Notas / Observaciones
        # --------------------------------------------------------------

        notes = self.clean_notes(
            order.notes
        )

        self.notes_text.setText(
            notes
            if notes
            else "Sin notas u observaciones."
        )

    # ------------------------------------------------------------------
    # Helpers data
    # ------------------------------------------------------------------

    @staticmethod
    def money(value) -> str:
        try:
            return f"${float(value):,.2f}"
        except (TypeError, ValueError):
            return "$0.00"

    @staticmethod
    def extract_service_name(
        service_text: str,
    ) -> str:
        """
        Obtiene solamente el nombre del servicio solicitado.

        Soporta información guardada con formatos como:
            Servicio: Cambio de pantalla
            Cambio de pantalla
        """

        if not service_text:
            return "Sin servicio especificado"

        text = service_text.strip()

        for line in text.splitlines():
            clean_line = line.strip()

            if clean_line.lower().startswith(
                "servicio:"
            ):
                value = clean_line[
                    len("servicio:"):
                ].strip()

                if value:
                    return value

        # Si no existe una etiqueta explícita, tomamos
        # la primera línea como nombre del servicio.
        first_line = text.splitlines()[0].strip()

        if ":" in first_line:
            service_name = first_line.split(":", 1)[0].strip()

            if service_name:
                return service_name

        if first_line:
            return first_line

        return "Sin servicio especificado"

    @staticmethod
    def clean_notes(
        notes: str,
    ) -> str:
        """
        Limpia información que no pertenece a
        NOTAS / OBSERVACIONES.

        La moneda no debe mostrarse aquí porque
        pertenece exclusivamente a FINANZAS.
        """

        if not notes:
            return ""

        clean_lines = []

        for line in notes.splitlines():
            clean_line = line.strip()

            if not clean_line:
                continue

            lowered = clean_line.lower()

            # Quitar cualquier línea de moneda.
            if (
                lowered.startswith("moneda:")
                or lowered.startswith("currency:")
            ):
                continue

            # Quitar también variantes de texto que
            # puedan haberse guardado accidentalmente.
            if lowered in (
                "pesos mexicanos",
                "peso mexicano",
                "mxn",
            ):
                continue

            clean_lines.append(
                clean_line
            )

        return "\n".join(
            clean_lines
        ).strip()

    @staticmethod
    def extract_note_value(
        notes: str,
        key: str,
    ) -> str:
        if not notes:
            return "-"

        prefix = f"{key}:"

        for line in notes.splitlines():
            clean_line = line.strip()

            if clean_line.lower().startswith(
                prefix.lower()
            ):
                value = clean_line[
                    len(prefix):
                ].strip()

                if value:
                    return value

        return "-"
