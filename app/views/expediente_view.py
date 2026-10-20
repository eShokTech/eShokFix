from urllib.parse import quote

from PySide6.QtCore import QUrl, Qt, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QFrame,
    QSizePolicy,
    QTextEdit,
    QMessageBox,
    QScrollArea,
)
from app.services.permission_service import has_permission
from app.services.service_order_service import (
    get_service_order,
    has_final_evidence_warning,
    get_service_order_status_history,
    update_service_order,
    get_available_actions,
    apply_service_order_action,
    ACTION_REOPEN_DELIVERED,
    STATUS_REGISTRADO,
    STATUS_DIAGNOSTICO,
    STATUS_ESPERANDO_AUTORIZACION,
    STATUS_EN_REPARACION,
    STATUS_LISTO,
    STATUS_ENTREGADO,
    STATUS_CANCELADO,
)
from app.services.service_order_status_visual import get_status_visual
from app.services.diagnosis_service import (
    save_service_diagnosis,
    DIAGNOSIS_EDITABLE_STATUSES,
)
from app.services.client_service import get_client, update_client
from app.services.warranty_service import get_current_warranty
from app.services.device_service import get_device
from app.utils.identifiers import (
    format_client_code,
    format_device_code,
    format_order_code,
)
from app.ui.components.glass_message_box import GlassMessageBox
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_input import GlassInput
from app.ui.components.glass_combo_box import GlassComboBox


class ExpedienteView(QWidget):
    back_requested = Signal()
    evidence_requested = Signal()
    timeline_requested = Signal()
    new_repair_requested = Signal(int)

    def __init__(self, order_id: int, parent=None, user=None):
        super().__init__(parent)
        self.order_id = order_id
        self.user = user or getattr(parent, "user", None) or {}
        self.edit_mode = False
        self.current_order = None
        self.setObjectName("expedienteView")
        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        self.setStyleSheet("""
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

            QLabel#finalEvidenceWarning {
                color: #8A5A00;
                background: #FFF4D6;
                border: 1px solid #E8C76A;
                border-radius: 8px;
                padding: 7px 10px;
                font-size: 12px;
                font-weight: 700;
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

            QPushButton#evidenceButton {
                background: #6b46c1;
                color: white;
                border: none;
                border-radius: 9px;
                padding: 5px 16px;
                min-width: 150px;
                min-height: 30px;
                font-size: 14px;
                font-weight: 750;
            }

            QPushButton#evidenceButton:hover {
                background: #5b3ca8;
            }

            QPushButton#evidenceButton:pressed {
                background: #4d3290;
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
                background: #EEE7FA;
                color: #6b46c1;
                border: 1px solid #6b46c1;
                border-radius: 8px;
                padding: 8px 14px;
                font-size: 13px;
                font-weight: 800;
            }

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

            QLabel#notesText {
                color: #292934;
                font-size: 15px;
                font-weight: 750;
                line-height: 1.35;
            }


            QTextEdit#diagnosisEditor {
                background: #faf9fe;
                color: #292934;
                border: 1px solid #dcd5f1;
                border-radius: 8px;
                padding: 8px;
                font-size: 14px;
            }

            QTextEdit#diagnosisEditor:focus {
                border: 1px solid #8b72d6;
                background: #ffffff;
            }

            QPushButton#diagnosisSaveButton {
                background: #eeeafc;
                color: #6b46c1;
                border: 1px solid #d8cef4;
                border-radius: 8px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 700;
            }

            QPushButton#diagnosisSaveButton:hover {
                background: #e4dcf9;
            }

            QPushButton#diagnosisSaveButton:disabled {
                background: #eeeeF2;
                color: #aaaab3;
                border-color: #e5e5ea;
            }

            QLabel#diagnosisHint {
                color: #8b8895;
                font-size: 11px;
                font-weight: 500;
            }

            QScrollArea#expedienteScroll {
                background: transparent;
                border: none;
            }

            #statusActionsFrame {
                background: #FAF9FC;
                border: 1px solid #E7E0F0;
                border-radius: 11px;
            }

                        QScrollArea#expedienteScroll > QWidget > QWidget {
                background: transparent;
            }

            QScrollBar:vertical {
                background: transparent;
                width: 10px;
                margin: 4px 2px 4px 2px;
            }

            QScrollBar::handle:vertical {
                background: #d7d0ed;
                border-radius: 5px;
                min-height: 35px;
            }

            QScrollBar::handle:vertical:hover {
                background: #b9addb;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # ==========================================================
        # HEADER FIJO
        # ==========================================================

        header = QFrame()
        header.setObjectName("headerFrame")
        header.setFixedHeight(76)

        header_layout = QGridLayout(header)
        header_layout.setContentsMargins(24, 0, 24, 0)

        self.back_button = GlassButton(
            "←  Servicios",
            variant=GlassButton.GHOST,
        )
        self.back_button.setMinimumWidth(135)
        self.back_button.setMinimumHeight(44)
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

        header_layout.addLayout(title_layout, 0, 1)

        right_buttons = QHBoxLayout()
        right_buttons.setContentsMargins(0, 0, 0, 0)
        right_buttons.setSpacing(8)

        self.timeline_button = GlassButton(
            "⌁  Línea de tiempo",
            variant=GlassButton.SECONDARY,
        )
        self.timeline_button.setObjectName(
            "timelineGlassButton"
        )
        self.timeline_button.setMinimumWidth(170)
        self.timeline_button.setMinimumHeight(44)
        self.timeline_button.setToolTip(
            "Abrir la línea de tiempo del expediente"
        )
        self.timeline_button.clicked.connect(
            self.timeline_requested.emit
        )
        right_buttons.addWidget(
            self.timeline_button
        )

        self.edit_button = GlassButton(
            "Editar",
            variant=GlassButton.SECONDARY,
        )
        self.edit_button.setObjectName("editButton")
        self.edit_button.setEnabled(has_permission(self.user, "services.edit"))
        self.edit_button.clicked.connect(self.toggle_edit_mode)

        right_buttons.addWidget(
            self.edit_button
        )

        self.new_repair_button = GlassButton(
            "＋ Nueva reparación",
            variant=GlassButton.PRIMARY,
        )
        self.new_repair_button.setMinimumHeight(44)
        self.new_repair_button.setVisible(False)
        self.new_repair_button.setEnabled(has_permission(self.user, "services.create"))
        self.new_repair_button.clicked.connect(
            lambda: self.new_repair_requested.emit(self.order_id)
        )
        right_buttons.addWidget(self.new_repair_button)

        header_layout.addLayout(
            right_buttons,
            0,
            2,
            Qt.AlignRight | Qt.AlignVCenter,
        )

        header_layout.setColumnStretch(0, 1)
        header_layout.setColumnStretch(1, 2)
        header_layout.setColumnStretch(2, 1)

        outer_layout.addWidget(header)

        # ==========================================================
        # ÁREA DESPLAZABLE DEL EXPEDIENTE
        # ==========================================================

        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName("expedienteScroll")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )
        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        content_widget = QWidget()
        content_widget.setObjectName("expedienteContent")
        content_widget.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Preferred,
        )

        root = QVBoxLayout(content_widget)
        root.setContentsMargins(24, 18, 24, 22)
        root.setSpacing(14)

        self.scroll_area.setWidget(content_widget)
        outer_layout.addWidget(self.scroll_area, 1)

        # ==========================================================
        # HERO
        # ==========================================================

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

        device_id_layout = QVBoxLayout()
        device_id_layout.setSpacing(2)

        device_id_caption = QLabel("ID EQUIPO")
        device_id_caption.setObjectName("heroCaption")

        self.device_id_label = QLabel("-")
        self.device_id_label.setObjectName("heroDevice")

        device_id_layout.addWidget(device_id_caption)
        device_id_layout.addWidget(self.device_id_label)

        hero_layout.addLayout(device_id_layout)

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

        status_container = QHBoxLayout()
        status_container.setContentsMargins(0, 0, 0, 0)
        status_container.setSpacing(8)

        self.status_label = QLabel("-")
        self.status_label.setObjectName("statusBadge")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setMinimumWidth(145)

        self.change_status_button = GlassButton(
            "✦ Estado",
            variant=GlassButton.SECONDARY,
        )
        self.change_status_button.setObjectName(
            "stateGlassButton"
        )
        self.change_status_button.setToolTip(
            "Cambiar estado del expediente"
        )
        self.change_status_button.setEnabled(False)
        self.change_status_button.clicked.connect(
            self.toggle_status_actions
        )

        status_container.addWidget(
            self.status_label
        )
        status_container.addWidget(
            self.change_status_button
        )

        hero_layout.addLayout(status_container)

        root.addWidget(self.hero_card)

        self.status_actions_frame = QFrame()
        self.status_actions_frame.setObjectName(
            "statusActionsFrame"
        )
        self.status_actions_layout = QHBoxLayout(
            self.status_actions_frame
        )
        self.status_actions_layout.setContentsMargins(
            10, 8, 10, 8
        )
        self.status_actions_layout.setSpacing(8)
        self.status_actions_frame.setVisible(False)

        root.addWidget(self.status_actions_frame)

        # ==========================================================
        # EDICIÓN DEL EXPEDIENTE
        # ==========================================================

        self.edit_card = self.create_card(
            "EDITAR EXPEDIENTE"
        )
        self.edit_card.setVisible(False)

        edit_layout = self.edit_card.layout()

        edit_grid = QGridLayout()
        edit_grid.setHorizontalSpacing(14)
        edit_grid.setVerticalSpacing(10)

        self.edit_service = self.create_edit_field(
            edit_grid, 0, 0, "Servicio solicitado"
        )
        self.edit_technician = self.create_edit_field(
            edit_grid, 0, 1, "Técnico asignado"
        )
        self.edit_delivery = self.create_edit_field(
            edit_grid, 0, 2, "Fecha de entrega"
        )

        self.edit_warranty = self.create_edit_field(
            edit_grid, 1, 0, "Garantía (días)"
        )
        self.edit_price = self.create_edit_field(
            edit_grid, 1, 1, "Cotización"
        )
        self.edit_advance = self.create_edit_field(
            edit_grid, 1, 2, "Anticipo"
        )

        self.edit_payment = self.create_edit_field(
            edit_grid, 2, 0, "Método de pago"
        )
        self.edit_currency = GlassComboBox()
        self.edit_currency.addItems([
            ("MXN", "MXN"),
            ("USD", "USD"),
        ])
        self.edit_currency.setPlaceholderText("Moneda")
        currency_container = self.create_edit_container(
            "Moneda",
            self.edit_currency,
        )
        edit_grid.addWidget(currency_container, 2, 1)

        self.edit_notes = self.create_edit_field(
            edit_grid, 2, 2, "Notas / observaciones"
        )

        self.edit_phone = self.create_edit_field(
            edit_grid, 3, 0, "Teléfono (llamadas)"
        )
        self.edit_whatsapp = self.create_edit_field(
            edit_grid, 3, 1, "WhatsApp (mensajes)"
        )
        self.edit_email = self.create_edit_field(
            edit_grid, 3, 2, "Correo"
        )

        edit_grid.setColumnStretch(0, 1)
        edit_grid.setColumnStretch(1, 1)
        edit_grid.setColumnStretch(2, 1)

        edit_layout.addLayout(edit_grid)

        edit_buttons = QHBoxLayout()
        edit_buttons.addStretch()

        self.cancel_edit_button = GlassButton(
            "Cancelar",
            variant=GlassButton.SECONDARY,
        )
        self.cancel_edit_button.clicked.connect(
            lambda: self.set_edit_mode(False)
        )

        self.save_edit_button = GlassButton(
            "Guardar cambios",
            variant=GlassButton.PRIMARY,
        )
        self.save_edit_button.clicked.connect(
            self.save_expediente_changes
        )

        edit_buttons.addWidget(
            self.cancel_edit_button
        )
        edit_buttons.addWidget(
            self.save_edit_button
        )

        edit_layout.addLayout(edit_buttons)

        root.addWidget(self.edit_card)

        # ==========================================================
        # CLIENTE / EQUIPO
        # ==========================================================

        info_grid = QGridLayout()
        info_grid.setContentsMargins(0, 0, 0, 0)
        info_grid.setHorizontalSpacing(14)
        info_grid.setVerticalSpacing(0)

        client_card = self.create_card("CLIENTE")
        client_layout = client_card.layout()

        client_title_layout = QHBoxLayout()
        client_title_layout.setSpacing(8)

        client_title_layout.addWidget(
            self.section_label("CLIENTE")
        )

        self.client_id_label = QLabel("-")
        self.client_id_label.setObjectName("sectionId")

        client_title_layout.addWidget(self.client_id_label)
        client_title_layout.addStretch()

        self.client_name = self.create_field(
            client_layout,
            "Nombre",
            True,
        )

        self.client_phone = self.create_field(
            client_layout,
            "Teléfono",
        )

        self.client_whatsapp = self.create_field(
            client_layout,
            "WhatsApp",
        )

        self.client_email = self.create_field(
            client_layout,
            "Correo",
        )

        client_row = QHBoxLayout()
        client_row.setSpacing(28)

        client_row.addLayout(self.client_name[0], 2)
        client_row.addLayout(self.client_phone[0], 1)
        client_row.addLayout(self.client_whatsapp[0], 1)
        client_row.addLayout(self.client_email[0], 2)

        self.clear_layout(client_layout)

        client_layout.addLayout(client_title_layout)
        client_layout.addLayout(client_row)

        equipment_card = self.create_card("EQUIPO")
        equipment_layout = equipment_card.layout()

        self.brand_model = self.create_field(
            equipment_layout,
            "Marca / Modelo",
            True,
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

        # ==========================================================
        # SERVICIO / FINANZAS
        # ==========================================================

        lower_grid = QGridLayout()
        lower_grid.setContentsMargins(0, 0, 0, 0)
        lower_grid.setHorizontalSpacing(14)
        lower_grid.setVerticalSpacing(0)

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
            True,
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
            "Fecha de entrega",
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

        self.warranty = self.create_grid_field(
            service_details,
            2,
            0,
            "Garantía",
        )

        service_layout.addLayout(service_details)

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
            True,
        )

        finance_layout.addLayout(money_layout)

        payment_layout = QHBoxLayout()
        payment_layout.setSpacing(8)

        payment_caption = QLabel("Método:")
        payment_caption.setObjectName("moneyLabel")

        self.payment_value = QLabel("-")
        self.payment_value.setObjectName(
            "fieldValueNormal"
        )

        payment_layout.addWidget(payment_caption)
        payment_layout.addWidget(self.payment_value)
        payment_layout.addStretch()

        finance_layout.addLayout(payment_layout)

        lower_grid.addWidget(service_card, 0, 0)
        lower_grid.addWidget(finance_card, 0, 1)

        lower_grid.setColumnStretch(0, 2)
        lower_grid.setColumnStretch(1, 1)

        root.addLayout(lower_grid)

        # ==========================================================
        # DIAGNÓSTICO
        # ==========================================================

        diagnosis_card = self.create_card("DIAGNÓSTICO")
        diagnosis_layout = diagnosis_card.layout()

        diagnosis_top = QHBoxLayout()

        self.diagnosis_hint = QLabel(
            "Captura y actualiza el diagnóstico técnico del servicio."
        )
        self.diagnosis_hint.setObjectName("diagnosisHint")
        self.diagnosis_hint.setWordWrap(True)

        diagnosis_top.addWidget(self.diagnosis_hint)
        diagnosis_top.addStretch()

        self.diagnosis_save_button = GlassButton(
            "Guardar diagnóstico",
            variant=GlassButton.PRIMARY,
        )
        self.diagnosis_save_button.setMinimumWidth(170)
        self.diagnosis_save_button.setMinimumHeight(44)
        self.diagnosis_save_button.clicked.connect(
            self.save_diagnosis
        )

        diagnosis_top.addWidget(
            self.diagnosis_save_button
        )
        diagnosis_layout.addLayout(diagnosis_top)

        self.diagnosis_editor = QTextEdit()
        self.diagnosis_editor.setObjectName(
            "diagnosisEditor"
        )
        self.diagnosis_editor.setPlaceholderText(
            "Escribe aquí el diagnóstico técnico..."
        )
        self.diagnosis_editor.setMinimumHeight(82)
        self.diagnosis_editor.setMaximumHeight(120)

        diagnosis_layout.addWidget(
            self.diagnosis_editor
        )

        root.addWidget(diagnosis_card)

        # ==========================================================
        # NOTAS / OBSERVACIONES + EVIDENCIAS
        # ==========================================================

        self.notes_card = self.create_card(
            "NOTAS / OBSERVACIONES"
        )

        notes_layout = self.notes_card.layout()

        notes_content = QHBoxLayout()
        notes_content.setContentsMargins(0, 0, 0, 0)
        notes_content.setSpacing(18)

        self.notes_text = QLabel("-")
        self.notes_text.setObjectName("notesText")
        self.notes_text.setWordWrap(True)
        self.notes_text.setMinimumHeight(48)
        self.notes_text.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Preferred,
        )

        notes_content.addWidget(
            self.notes_text,
            4,
        )

        evidence_container = QHBoxLayout()
        evidence_container.setContentsMargins(0, 0, 0, 0)
        evidence_container.setSpacing(0)

        self.evidence_button = GlassButton(
            "📷  Evidencias",
            variant=GlassButton.PRIMARY,
        )
        self.evidence_button.setObjectName(
            "evidenceButton"
        )
        self.evidence_button.setCursor(
            Qt.PointingHandCursor
        )
        self.evidence_button.setToolTip(
            "Ver y administrar las evidencias fotográficas del servicio"
        )
        self.evidence_button.setMinimumHeight(40)
        self.evidence_button.clicked.connect(
            self.evidence_requested.emit
        )

        evidence_container.addStretch()
        self.final_evidence_warning = QLabel(
            "⚠️  Evidencia final no registrada al entregar"
        )
        self.final_evidence_warning.setObjectName(
            "finalEvidenceWarning"
        )
        self.final_evidence_warning.setWordWrap(True)
        self.final_evidence_warning.setToolTip(
            "Esta advertencia se conserva porque el expediente fue entregado sin evidencia final."
        )
        self.final_evidence_warning.setVisible(False)

        evidence_container.addWidget(
            self.final_evidence_warning,
            0,
            Qt.AlignVCenter,
        )
        evidence_container.addSpacing(10)
        evidence_container.addWidget(
            self.evidence_button,
            0,
            Qt.AlignVCenter,
        )

        notes_content.addLayout(
            evidence_container,
            1,
        )

        notes_layout.addLayout(notes_content)

        root.addWidget(self.notes_card)

        # El stretch queda dentro del contenido desplazable.
        # Si todo cabe, ayuda a mantener la composición.
        # Si no cabe, QScrollArea permite recorrer el contenido.
        root.addStretch()

    def create_card(self, title):
        card = QFrame()
        card.setObjectName("infoCard")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 15)
        layout.setSpacing(10)

        layout.addWidget(
            self.section_label(title)
        )

        return card

    def section_label(self, text):
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    def create_field(
        self,
        parent_layout,
        label_text,
        highlight=False,
    ):
        layout = QVBoxLayout()
        layout.setSpacing(2)

        label = QLabel(label_text)
        label.setObjectName("fieldLabel")

        value = QLabel("-")
        value.setObjectName(
            "fieldValueHighlight"
            if highlight
            else "fieldValue"
        )
        value.setWordWrap(True)

        layout.addWidget(label)
        layout.addWidget(value)

        return layout, value

    def create_grid_field(
        self,
        grid,
        row,
        column,
        label_text,
        highlight=False,
    ):
        container = QWidget()

        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        label = QLabel(label_text)
        label.setObjectName("fieldLabel")

        value = QLabel("-")
        value.setObjectName(
            "fieldValueHighlight"
            if highlight
            else "fieldValue"
        )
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
        label_text,
        balance=False,
    ):
        layout = QVBoxLayout()
        layout.setSpacing(1)

        label = QLabel(label_text)
        label.setObjectName("moneyLabel")

        value = QLabel("$0.00")
        value.setObjectName(
            "moneyBalance"
            if balance
            else "moneyValue"
        )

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

    def load_data(self):
        order = get_service_order(self.order_id)

        if order is None:
            self.page_subtitle.setText(
                "No se encontró el expediente"
            )
            return

        client = (
            get_client(order.client_id)
            if order.client_id is not None
            else None
        )

        device = (
            get_device(order.device_id)
            if order.device_id is not None
            else None
        )

        self.current_order = order

        self.folio_label.setText(
            format_order_code(order.folio)
        )

        status = order.status or "REGISTRADO"
        visual = get_status_visual(status)

        # C3: la advertencia es histórica. No se oculta aunque posteriormente
        # se agregue evidencia al expediente.
        self.final_evidence_warning.setVisible(
            status == STATUS_ENTREGADO
            and has_final_evidence_warning(self.order_id)
        )

        self.status_label.setText(
            visual["label"]
        )

        if status in ("REGISTRADO", "ENTREGADO"):
            background = "#EEE7FA"
            border = "#6C4AB6"
        else:
            background = "#FFFFFF"
            border = visual["color"]

        self.status_label.setStyleSheet(
            f"background-color: {background}; "
            f"color: {visual['color']}; "
            f"border: 1px solid {border}; "
            f"border-radius: 8px; "
            f"padding: 8px 14px; "
            f"font-size: 13px; "
            f"font-weight: 800;"
        )

        if device:
            code = format_device_code(
                device.client_device_number
            )
            brand = (device.brand or "").strip()
            model = (device.model or "").strip()

            self.device_id_label.setText(code)

            self.device_label.setText(
                " ".join(
                    part
                    for part in [brand, model]
                    if part
                )
                or "Equipo sin identificar"
            )
        else:
            self.device_id_label.setText("-")
            self.device_label.setText(
                "Equipo sin identificar"
            )

        self.service_label.setText(
            self.extract_service_name(
                order.failure_description
            )
        )

        if client:
            self.client_id_label.setText(
                format_client_code(
                    client.client_number
                )
            )

            self.client_name[1].setText(
                client.name.strip()
                or "Sin nombre"
            )

            self.client_phone[1].setText(
                client.phone
                or "Sin teléfono"
            )

            self.client_whatsapp[1].setText(
                client.whatsapp
                or "Sin WhatsApp"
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
            self.client_whatsapp[1].setText("-")
            self.client_email[1].setText("-")

        if device:
            brand_model = " ".join(
                part
                for part in [
                    device.brand or "",
                    device.model or "",
                ]
                if part
            )

            self.brand_model[1].setText(
                brand_model
                or "Sin marca / modelo"
            )

            self.imei[1].setText(
                device.imei
                or "Sin IMEI"
            )

            self.serial[1].setText(
                device.serial_number
                or "Sin número de serie"
            )
        else:
            self.brand_model[1].setText("-")
            self.imei[1].setText("-")
            self.serial[1].setText("-")

        self.technician.setText(
            order.technician
            or "Sin asignar"
        )

        self.received.setText(
            order.received_at
            or "-"
        )

        self.estimated.setText(
            order.estimated_delivery_at
            or "-"
        )

        current_warranty = get_current_warranty(self.order_id) if status == STATUS_ENTREGADO else None
        if current_warranty is not None:
            self.warranty.setText(
                f"{current_warranty.warranty_days} días · vence {self._format_warranty_date(current_warranty.expires_at)}"
            )
        elif int(order.warranty_days or 0) > 0:
            self.warranty.setText(
                f"{int(order.warranty_days)} días · fecha pendiente"
            )
        else:
            self.warranty.setText("Sin garantía")

        self.completed.setText(
            order.completed_at
            or "-"
        )

        self.delivered.setText(
            order.delivered_at
            or "-"
        )

        self.security.setText(
            self.extract_note_value(
                order.notes,
                "Seguridad",
            )
        )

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
            or "-"
        )

        self.notes_text.setText(
            self.clean_notes(order.notes)
        )


        self.diagnosis_editor.setPlainText(
            order.diagnosis
            or ""
        )

        self.populate_edit_fields(order)

        can_change_status = (
            self.edit_mode
            and status not in (STATUS_CANCELADO, STATUS_ENTREGADO)
            and bool(self.get_status_options(status))
        )

        self.change_status_button.setEnabled(
            can_change_status and has_permission(self.user, "services.status.change")
        )

        editable = status in DIAGNOSIS_EDITABLE_STATUSES

        self.diagnosis_editor.setReadOnly(
            not editable
        )

        self.diagnosis_save_button.setEnabled(
            editable and has_permission(self.user, "services.diagnosis.edit")
        )

        if editable:
            self.diagnosis_hint.setText(
                "Captura y actualiza el diagnóstico técnico del servicio."
            )
        else:
            self.diagnosis_hint.setText(
                "El diagnóstico queda en solo lectura en este estado."
            )

    @staticmethod
    def _format_warranty_date(value):
        try:
            from datetime import datetime
            return datetime.fromisoformat(value).strftime("%d/%m/%Y")
        except (TypeError, ValueError):
            return "—"

    def create_edit_container(self, label_text, widget):
        container = QWidget()

        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        label = QLabel(label_text)
        label.setObjectName("fieldLabel")

        layout.addWidget(label)
        layout.addWidget(widget)

        return container

    def create_edit_field(self, grid, row, column, label_text):
        editor = GlassInput()
        editor.setPlaceholderText(label_text)
        container = self.create_edit_container(
            label_text,
            editor,
        )
        grid.addWidget(
            container,
            row,
            column,
        )
        return editor

    def populate_edit_fields(self, order):
        self.edit_service.setText(
            order.failure_description or ""
        )
        self.edit_technician.setText(
            order.technician or ""
        )
        self.edit_delivery.setText(
            order.estimated_delivery_at or ""
        )
        self.edit_warranty.setText(
            str(int(order.warranty_days or 0))
        )
        self.edit_price.setText(
            str(float(order.price or 0))
        )
        self.edit_advance.setText(
            str(float(order.advance or 0))
        )
        self.edit_payment.setText(
            order.payment_method or ""
        )

        currency = (order.currency_code or "MXN").upper()
        self.edit_currency.setCurrentIndex(
            0 if currency == "MXN" else 1
        )

        self.edit_notes.setText(
            self.clean_notes(order.notes)
            if order.notes
            else ""
        )

        client = get_client(order.client_id) if order.client_id is not None else None
        self.edit_phone.setText(client.phone if client is not None else "")
        self.edit_whatsapp.setText(client.whatsapp if client is not None else "")
        self.edit_email.setText(client.email if client is not None else "")

    def toggle_edit_mode(self):
        if not has_permission(self.user, "services.edit"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para editar expedientes.")
            return

        self.set_edit_mode(
            not self.edit_mode
        )

    def set_edit_mode(self, enabled):
        self.edit_mode = bool(enabled)

        self.edit_card.setVisible(
            self.edit_mode
        )

        self.edit_button.setText(
            "Editar" if not self.edit_mode else "Editando..."
        )

        order = get_service_order(self.order_id)

        if order is not None:
            status = order.status or STATUS_REGISTRADO
            can_change_status = (
                self.edit_mode
                and status != STATUS_CANCELADO
                and bool(self.get_status_options(status))
            )
            self.change_status_button.setEnabled(
                can_change_status and has_permission(self.user, "services.status.change")
            )

        if not self.edit_mode:
            self.status_actions_frame.setVisible(False)
            self.load_data()

    def toggle_status_actions(self):
        if not self.edit_mode:
            return

        if not self.change_status_button.isEnabled():
            return

        if not self.status_actions_frame.isVisible():
            order = get_service_order(self.order_id)

            if order is None:
                return

            self.rebuild_status_actions(
                order.status or STATUS_REGISTRADO
            )

            self.status_actions_frame.setVisible(True)
        else:
            self.status_actions_frame.setVisible(False)

    def rebuild_status_actions(self, status):
        while self.status_actions_layout.count():
            item = self.status_actions_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        if status == STATUS_LISTO:
            deliver_button = GlassButton(
                "💳 Entregar / cobrar",
                variant=GlassButton.PRIMARY,
            )
            deliver_button.setMinimumHeight(36)
            deliver_button.setEnabled(has_permission(self.user, "services.payment.collect"))
            deliver_button.clicked.connect(self.open_repair_pos)
            self.status_actions_layout.addWidget(deliver_button)

        for action in self.get_status_options(status):
            if status == STATUS_LISTO and action == "INICIAR REPARACIÓN":
                button = GlassButton(
                    "📲 Avisar por WhatsApp",
                    variant=GlassButton.SUCCESS,
                )
                button.setToolTip(
                    "Enviar al cliente un mensaje avisando que su equipo está listo"
                )
                button.clicked.connect(self.notify_ready_by_whatsapp)
                button.setMinimumHeight(36)
                self.status_actions_layout.addWidget(button)
                continue

            button = GlassButton(
                self.get_action_button_text(action),
                variant=self.get_action_button_variant(action),
            )
            button.setMinimumHeight(36)
            required_permission = "services.mark_ready" if "LISTO" in str(action).upper() else "services.status.change"
            button.setEnabled(has_permission(self.user, required_permission))
            if not button.isEnabled():
                button.setToolTip("Tu rol no tiene permiso para realizar esta acción.")
            button.clicked.connect(
                lambda checked=False, value=action:
                    self.execute_status_action(value)
            )
            self.status_actions_layout.addWidget(button)

        self.status_actions_layout.addStretch()

    def get_status_options(self, status):
        # Durante las pruebas se permite regresar manualmente un expediente
        # ENTREGADO a LISTO desde el control de estado.
        if status == STATUS_ENTREGADO:
            return [ACTION_REOPEN_DELIVERED]

        return [
            action
            for action in get_available_actions(status)
            if action != "CANCELAR"
        ]

    def get_action_button_variant(self, action):
        if action == "CANCELAR":
            return GlassButton.DANGER
        return GlassButton.SECONDARY

    def get_action_button_text(self, action):
        return {
            "INICIAR DIAGNÓSTICO": "🔎 Diagnóstico",
            "SOLICITAR AUTORIZACIÓN": "⏳ Autorización",
            "INICIAR REPARACIÓN": "🔧 Reparación",
            "MARCAR LISTO": "✓ Listo",
            "CANCELAR": "✕ Cancelar",
            STATUS_REGISTRADO: "↩ Registrado",
            STATUS_DIAGNOSTICO: "↩ Diagnóstico",
            STATUS_ESPERANDO_AUTORIZACION: "↩ Autorización",
            STATUS_EN_REPARACION: "↩ Reparación",
            STATUS_LISTO: "↩ Listo",
            ACTION_REOPEN_DELIVERED: "↩ Listo",
        }.get(action, action)

    def notify_ready_by_whatsapp(self):
        order = get_service_order(self.order_id)

        if order is None:
            return

        client = None
        phone = ""

        if order.client_id is not None:
            client = get_client(order.client_id)
            if client is not None:
                phone = client.whatsapp or ""

        phone = "".join(
            character for character in phone
            if character.isdigit()
        )

        if not phone:
            GlassMessageBox.warning(
                self,
                "WhatsApp",
                "Este cliente no tiene un número de WhatsApp registrado.",
            )
            return

        if len(phone) == 10:
            phone = "52" + phone

        client_name = (
            client.name.strip()
            if client is not None and client.name
            else "cliente"
        )

        device = self.device_label.text().strip()

        message = (
            f"Hola {client_name}, te avisamos de eShokFix que tu equipo "
            f"{device} ya está listo para entrega. "
            f"Tu expediente es {format_order_code(order.folio)}. ¡Gracias!"
        )

        url = QUrl(
            f"https://wa.me/{phone}?text={quote(message)}"
        )

        if not QDesktopServices.openUrl(url):
            GlassMessageBox.warning(
                self,
                "WhatsApp",
                "No se pudo abrir WhatsApp en este equipo.",
            )

    def get_action_target_label(self, action):
        return {
            "INICIAR DIAGNÓSTICO": STATUS_DIAGNOSTICO,
            "SOLICITAR AUTORIZACIÓN": STATUS_ESPERANDO_AUTORIZACION,
            "INICIAR REPARACIÓN": STATUS_EN_REPARACION,
            "MARCAR LISTO": STATUS_LISTO,
            "CANCELAR": STATUS_CANCELADO,
            STATUS_REGISTRADO: STATUS_REGISTRADO,
            STATUS_DIAGNOSTICO: STATUS_DIAGNOSTICO,
            STATUS_ESPERANDO_AUTORIZACION: STATUS_ESPERANDO_AUTORIZACION,
            STATUS_EN_REPARACION: STATUS_EN_REPARACION,
            STATUS_LISTO: STATUS_LISTO,
            ACTION_REOPEN_DELIVERED: STATUS_LISTO,
        }.get(action, action)

    def open_repair_pos(self):
        if not has_permission(self.user, "services.payment.collect"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para cobrar reparaciones.")
            return

        if self.current_order is None or self.current_order.status != STATUS_LISTO:
            return

        try:
            from app.views.repair_pos_view import RepairPOSDialog
            cobro = RepairPOSDialog(self.order_id, self)
            cobro_result = cobro.exec()

            # POS Reparación ya cerró la venta y entregó el equipo.
            # Solo "Continuar" abre inmediatamente el cierre técnico.
            if not cobro_result or not cobro.checkout_result:
                self.load_data()
                return

            if not cobro.checkout_result.get("continue_to_technical", False):
                self.edit_mode = False
                self.load_data()
                return

            from app.views.repair_technical_pos_view import RepairTechnicalPOSDialog
            tecnico = RepairTechnicalPOSDialog(
                self.order_id,
                cobro.checkout_result,
                self,
                user=getattr(self, "user", None),
            )
            tecnico_result = tecnico.exec()

        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "POS Reparación",
                f"No se pudo continuar con el proceso.\n\n{exc}",
            )
            return

        if tecnico_result:
            self.edit_mode = False
            self.load_data()
            self.evidence_requested.emit()

    def execute_status_action(self, action):
        if not has_permission(self.user, "services.status.change"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para cambiar estados de expedientes.")
            return
        if "LISTO" in str(action).upper() and not has_permission(self.user, "services.mark_ready"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para marcar reparaciones como listas para entrega.")
            return
        if "CANCEL" in str(action).upper() and not has_permission(self.user, "services.cancel"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para cancelar expedientes.")
            return

        order = get_service_order(self.order_id)

        if order is None:
            return

        visual = get_status_visual(order.status)
        target = self.get_action_target_label(action)

        confirmation = GlassMessageBox.question(
            self,
            "Confirmar cambio de estado",
            (
                f"¿Deseas cambiar {format_order_code(order.folio)} "
                f"de {visual['label']} a {target}?"
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )

        if confirmation != QMessageBox.Yes:
            return

        try:
            apply_service_order_action(
                self.order_id,
                action,
            )
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "Estado",
                f"No se pudo cambiar el estado.\n\n{exc}",
            )
            return

        self.status_actions_frame.setVisible(False)
        self.load_data()

        GlassMessageBox.information(
            self,
            "Estado actualizado",
            f"El expediente ahora está en {self.get_action_target_label(action)}.",
        )

    def save_expediente_changes(self):
        if not has_permission(self.user, "services.edit"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para editar expedientes.")
            return

        order = get_service_order(self.order_id)

        if order is None:
            GlassMessageBox.critical(
                self,
                "Editar expediente",
                "No se encontró el expediente.",
            )
            return

        current_price = float(getattr(order, "price", 0) or 0)
        current_advance = float(getattr(order, "advance", 0) or 0)
        try:
            requested_price = float(self.edit_price.text().replace(",", "").strip() or "0")
            requested_advance = float(self.edit_advance.text().replace(",", "").strip() or "0")
        except ValueError:
            requested_price = requested_advance = None

        if requested_price is not None:
            quote_changed = (
                abs(requested_price - current_price) > 0.005
                or abs(requested_advance - current_advance) > 0.005
            )
            if quote_changed:
                can_set_initial_quote = (
                    current_price <= 0.005
                    and has_permission(self.user, "services.price.quote")
                )
                can_override_quote = has_permission(self.user, "services.price.override")
                if not (can_set_initial_quote or can_override_quote):
                    GlassMessageBox.warning(
                        self, "Autorización requerida",
                        "Solo un técnico autorizado puede establecer una cotización inicial; cambiar una cotización existente requiere autorización de administrador.",
                    )
                    return

        if not has_permission(self.user, "services.technician.assign"):
            current_technician = str(getattr(order, "technician", "") or "").strip()
            if self.edit_technician.text().strip() != current_technician:
                GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para cambiar al técnico responsable.")
                return

        if not has_permission(self.user, "services.warranty.override"):
            try:
                requested_warranty = int(self.edit_warranty.text().strip() or "0")
            except ValueError:
                requested_warranty = None
            current_warranty = int(getattr(order, "warranty_days", 0) or 0)
            if requested_warranty is not None and requested_warranty != current_warranty:
                GlassMessageBox.warning(self, "Autorización requerida", "Solo un usuario autorizado puede modificar la garantía del expediente.")
                return

        try:
            warranty_days = int(
                self.edit_warranty.text().strip() or "0"
            )

            if warranty_days < 0:
                raise ValueError(
                    "La garantía no puede ser negativa."
                )

            price = float(
                self.edit_price.text().replace(",", "").strip() or "0"
            )
            advance = float(
                self.edit_advance.text().replace(",", "").strip() or "0"
            )

            if price < 0 or advance < 0:
                raise ValueError(
                    "La cotización y el anticipo no pueden ser negativos."
                )

            order.failure_description = (
                self.edit_service.text().strip()
            )
            order.technician = (
                self.edit_technician.text().strip()
            )
            order.estimated_delivery_at = (
                self.edit_delivery.text().strip()
            )
            order.warranty_days = warranty_days
            order.price = price
            order.advance = advance
            order.balance = max(price - advance, 0.0)
            order.payment_method = (
                self.edit_payment.text().strip()
            )
            order.currency_code = (
                self.edit_currency.currentData()
                or "MXN"
            )
            edited_notes = self.edit_notes.text().strip()

            if edited_notes == "Sin notas registradas.":
                edited_notes = ""

            security_value = self.extract_note_value(
                order.notes,
                "Seguridad",
            )

            if security_value != "-":
                order.notes = (
                    f"Seguridad: {security_value}"
                    + (f"\n{edited_notes}" if edited_notes else "")
                )
            else:
                order.notes = edited_notes

            update_service_order(order)

            client = (
                get_client(order.client_id)
                if order.client_id is not None
                else None
            )

            if client is not None:
                client.phone = self.edit_phone.text().strip()
                client.whatsapp = self.edit_whatsapp.text().strip()
                client.email = self.edit_email.text().strip()

                if not update_client(client):
                    raise ValueError(
                        "No se pudieron actualizar los datos de contacto del cliente."
                    )

        except ValueError as exc:
            GlassMessageBox.warning(
                self,
                "Editar expediente",
                str(exc),
            )
            return
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "Editar expediente",
                f"No se pudieron guardar los cambios.\n\n{exc}",
            )
            return

        self.edit_mode = False
        self.edit_card.setVisible(False)
        self.status_actions_frame.setVisible(False)
        self.edit_button.setText("Editar")
        self.load_data()

        GlassMessageBox.information(
            self,
            "Expediente actualizado",
            "Los cambios del expediente se guardaron correctamente.",
        )

    def save_diagnosis(self):
        if not has_permission(self.user, "services.diagnosis.edit"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar el diagnóstico.")
            return

        try:
            save_service_diagnosis(
                self.order_id,
                self.diagnosis_editor.toPlainText(),
            )

            self.diagnosis_hint.setText(
                "Diagnóstico guardado correctamente."
            )

        except ValueError as exc:
            GlassMessageBox.warning(
                self,
                "Diagnóstico",
                str(exc),
            )

        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "Diagnóstico",
                f"No se pudo guardar el diagnóstico.\n\n{exc}",
            )

    def extract_service_name(self, text):
        if not text:
            return "Sin servicio especificado"

        return (
            text.split("\n", 1)[0].strip()
            or "Sin servicio especificado"
        )

    def extract_note_value(self, notes, key):
        if not notes:
            return "-"

        prefix = f"{key}:"

        for line in notes.splitlines():
            line = line.strip()

            if line.startswith(prefix):
                return (
                    line[len(prefix):].strip()
                    or "-"
                )

        return "-"

    def clean_notes(self, notes):
        if not notes:
            return "Sin notas registradas."

        lines = []

        for line in notes.splitlines():
            if line.strip().startswith("Seguridad:"):
                continue

            if line.strip():
                lines.append(line.strip())

        return (
            "\n".join(lines)
            if lines
            else "Sin notas registradas."
        )

    def money(self, value):
        try:
            return f"${float(value or 0):,.2f}"
        except (TypeError, ValueError):
            return "$0.00"