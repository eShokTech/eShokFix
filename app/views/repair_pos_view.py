from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QDoubleSpinBox, QLineEdit, QWidget, QSizePolicy, QApplication,
    QSpinBox, QGraphicsOpacityEffect, QMessageBox, QComboBox, QCheckBox,
    QTabWidget,
)
from PySide6.QtCore import QTimer, Qt, QPropertyAnimation, QEasingCurve, QEvent, Signal
from PySide6.QtGui import QGuiApplication

from app.models.repair_pos import RepairPaymentLine
from app.services.repair_finalization_service import finalize_repair
from app.services.auth_service import authenticate_admin_password
from app.services.repair_pos_service import (

    get_enabled_payment_methods,
    get_usd_exchange_rate,
    get_enabled_currencies,
    get_exchange_rate,
    prepare_repair_pos,
)
from app.services.service_order_service import get_service_order
from app.services.inventory_service import PART_EXTERNAL, PART_INVENTORY, PART_NONE, get_inventory_items
from app.services.repair_type_service import get_repair_type
from app.views.inventory_manager_dialog import InventoryManagerDialog
from app.services.device_service import get_device
from app.services.evidence_service import get_service_order_evidence_count
from app.services.warranty_rule_service import resolve_warranty_for_service
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_message_box import GlassMessageBox
from app.ui.components.glass_dialog import GlassDialog


class PaymentRowFrame(QFrame):
    clicked = Signal()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class RepairPOSDialog(GlassDialog):
    """Checkout de reparación con el sistema visual de eShokFix."""

    def __init__(self, order_id: int, parent=None, user=None):
        super().__init__(parent, "Cobro de reparación")

        self.order_id = order_id
        self.user = user or getattr(parent, "user", None)
        self.payment_rows = []
        self.warranty_days_override = None
        self.warranty_applies_override = None
        self.discount_value = 0.0
        self.order = get_service_order(order_id)

        if self.order is None or self.order.status != "LISTO":
            raise ValueError(
                "POS Reparación solo puede abrirse cuando el expediente está LISTO."
            )

        self.setWindowTitle("Cobro de reparación")
        self.setModal(True)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(
            Qt.WidgetAttribute.WA_InputMethodEnabled,
            True,
        )
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)
        self._fit_to_available_screen()

        self._apply_style()
        self._build_ui()

        self._discount_animation = None
        self.refresh_summary()

        if self.balance_due > 0:
            self.add_payment_row()

    # =============================================================
    # Visual system
    # =============================================================

    def _apply_style(self):
        self.setStyleSheet(
            """
            QLabel#Title {
                color: #211A2A;
                font-size: 25px;
                font-weight: 700;
            }

            QLabel#Subtitle {
                color: #756A85;
                font-size: 12px;
            }

            QLabel#Folio {
                color: #8066A4;
                font-size: 12px;
                font-weight: 600;
            }

            QLabel#SectionTitle {
                color: #2A2233;
                font-size: 15px;
                font-weight: 700;
            }

            QLabel#SectionHint {
                color: #82778F;
                font-size: 11px;
            }

            QLabel#SummaryCaption {
                color: #81758C;
                font-size: 11px;
                font-weight: 600;
            }

            QLabel#SummaryValue {
                color: #2A2233;
                font-size: 22px;
                font-weight: 800;
                font-style: italic;
            }

            QLabel#SummaryValueBurgundy {
                color: #2A2233;
                font-size: 22px;
                font-weight: 800;
                font-style: italic;
            }

            QLabel#SummaryValueBourbon {
                color: #7A3E52;
                font-size: 22px;
                font-weight: 800;
                font-style: italic;
            }

            QLabel#SummaryValuePurple {
                color: #6C4AB6;
                font-size: 27px;
                font-weight: 800;
            }

            QLabel#TotalValuePurple {
                color: #6C4AB6;
                font-size: 31px;
                font-weight: 900;
            }

            QLabel#PaymentHeader {
                color: #746981;
                font-size: 10px;
                font-weight: 700;
            }

            QFrame#PaymentRow {
                background: rgba(255, 255, 255, 185);
                border: 1px solid rgba(220, 207, 234, 210);
                border-radius: 14px;
            }

            QFrame#PaymentRow:hover {
                background: rgba(250, 247, 253, 225);
                border: 1px solid rgba(189, 159, 220, 220);
            }

            QFrame#PaymentRow[selected="true"] {
                background: #E9DDF6;
                border: 1px solid #B99BDD;
            }

            QWidget#PaymentSelector {
                background: transparent;
                color: #342A3E;
            }

            QDoubleSpinBox,
            QLineEdit {
                background: rgba(255, 255, 255, 205);
                color: #27202F;
                border: 1px solid rgba(220, 207, 234, 225);
                border-radius: 11px;
                padding: 7px 10px;
                min-height: 36px;
                font-size: 12px;
                selection-background-color: #E7D8F6;
                selection-color: #27202F;
            }

            QDoubleSpinBox:focus,
            QLineEdit:focus {
                background: rgba(255, 255, 255, 238);
                border: 1px solid #9568C9;
            }

            QDoubleSpinBox:disabled,
            QLineEdit:disabled {
                color: #9A90A2;
                background: rgba(245, 242, 248, 150);
            }
            QPushButton#RemovePayment {
                background: transparent;
                border: none;
                color: #A35C70;
                font-size: 11px;
                font-weight: 600;
                padding: 6px 8px;
            }

            QPushButton#RemovePayment:hover {
                color: #7D3E52;
                background: #FAEFF3;
                border-radius: 8px;
            }

            QPushButton#DiscountNotice {
                color: #6C4AB6;
                background: rgba(238, 229, 249, 210);
                border: 1px solid rgba(208, 190, 233, 220);
                border-radius: 12px;
                padding: 9px 12px;
                font-size: 11px;
                font-weight: 800;
                text-align: left;
            }

            QPushButton#DiscountNotice:hover {
                background: rgba(231, 216, 246, 235);
                border: 1px solid rgba(156, 117, 204, 230);
            }

            QLineEdit#CobroInput {
                background: rgba(255, 255, 255, 238);
                color: #2A2233;
                border: 2px solid #B99BDD;
                border-radius: 14px;
                padding: 6px 14px;
                min-height: 54px;
                font-size: 32px;
                font-weight: 800;
                selection-background-color: #E7D8F6;
                selection-color: #2A2233;
            }

            QLineEdit#CobroInput:focus {
                border: 2px solid #7F55B7;
                background: #FFFFFF;
            }

            QLabel#PaymentInfo {
                color: #6F637B;
                font-size: 11px;
                font-weight: 600;
            }

            QLabel#CobroConversion {
                color: #6C4AB6;
                font-size: 17px;
                font-weight: 800;
                padding-top: 2px;
            }

            QLabel#SummarySecondary {
                color: #7A6A86;
                font-size: 11px;
                font-weight: 600;
            }

            QLabel#CobroProgress {
                color: #6F637B;
                font-size: 11px;
                font-weight: 700;
            }

            QLabel#CobroStatus {
                color: #6C4AB6;
                font-size: 14px;
                font-weight: 900;
            }

            QLabel#ContextValue { color: #5E437F; font-size: 13px; font-weight: 700; }
            QLabel#WarrantyValue { color: #5E437F; font-size: 17px; font-weight: 700; }
            QLabel#FooterHint { color: #887C94; font-size: 11px; }

            QTabWidget#RepairPOSTabs::pane {
                border: 1px solid rgba(220, 207, 234, 180);
                border-radius: 18px;
                background: transparent;
                top: -1px;
            }
            QTabBar::tab {
                background: rgba(255,255,255,145);
                color: #756A85;
                border: 1px solid rgba(220,207,234,170);
                border-bottom: none;
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
                padding: 9px 18px;
                margin-right: 5px;
                min-width: 150px;
                font-size: 12px;
                font-weight: 700;
            }
            QTabBar::tab:selected {
                background: rgba(238,229,249,235);
                color: #6C4AB6;
                border-color: #B99BDD;
            }
            QTabBar::tab:hover {
                background: rgba(248,244,252,225);
            }
            """
        )

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title = QLabel("Cobro de reparación")
        title.setObjectName("Title")

        subtitle = QLabel(
            "Revisa el servicio, selecciona la forma de pago y registra el cobro."
        )
        subtitle.setObjectName("Subtitle")
        subtitle.setWordWrap(True)

        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        folio_box = QVBoxLayout()
        folio_box.setSpacing(2)

        fc = QLabel("EXPEDIENTE")
        fc.setObjectName("SummaryCaption")
        fc.setAlignment(Qt.AlignmentFlag.AlignRight)

        folio = QLabel(self.order.folio)
        folio.setObjectName("Folio")
        folio.setAlignment(Qt.AlignmentFlag.AlignRight)

        folio_box.addWidget(fc)
        folio_box.addWidget(folio)
        header.addLayout(folio_box)
        root.addLayout(header)

        context = GlassCard(radius=18, shadow=False, tint="clear")
        cl = QHBoxLayout(context)
        cl.setContentsMargins(14, 8, 14, 8)
        cl.setSpacing(18)

        def context_item(caption, value, stretch=1):
            box = QVBoxLayout()
            box.setSpacing(1)

            x = QLabel(caption)
            x.setObjectName("SummaryCaption")

            y = QLabel(value)
            y.setObjectName("ContextValue")
            y.setWordWrap(True)

            box.addWidget(x)
            box.addWidget(y)
            cl.addLayout(box, stretch)

        device = get_device(self.order.device_id) if self.order.device_id else None
        device_text = " ".join(
            p for p in (
                device.brand if device else "",
                device.model if device else "",
            ) if p
        ).strip() or "Equipo no especificado"

        context_item("CLIENTE", self.order.customer_name or "Cliente sin nombre")
        context_item("EQUIPO", device_text)
        context_item(
            "SERVICIO",
            self.order.failure_description or "Reparación",
            2,
        )
        root.addWidget(context)

        body = QHBoxLayout()
        body.setSpacing(12)
        self.body_layout = body

        # =====================================================
        # IZQUIERDA: FORMA DE PAGO
        # =====================================================

        payments = GlassCard(radius=20, shadow=True, tint="soft")
        pl = QVBoxLayout(payments)
        pl.setContentsMargins(16, 14, 16, 14)
        pl.setSpacing(8)

        ph = QHBoxLayout()
        hb = QVBoxLayout()
        hb.setSpacing(2)

        h = QLabel("Forma de pago")
        h.setObjectName("SectionTitle")

        hint = QLabel(
            "Selecciona cómo se realizará el cobro. Agrega otra forma solo cuando sea necesario."
        )
        hint.setObjectName("SectionHint")
        hint.setWordWrap(True)

        hb.addWidget(h)
        hb.addWidget(hint)
        ph.addLayout(hb)
        ph.addStretch()

        add = GlassButton(
            "+ Agregar pago",
            variant=GlassButton.SECONDARY,
        )
        add.setMinimumWidth(145)
        add.setAutoDefault(False)
        add.setDefault(False)
        add.clicked.connect(self.add_payment_row)
        ph.addWidget(add)

        pl.addLayout(ph)

        ch = QWidget()
        chl = QHBoxLayout(ch)
        chl.setContentsMargins(8, 0, 8, 0)
        chl.setSpacing(8)

        for text, stretch in (
            ("FORMA DE PAGO", 2),
            ("MONEDA", 1),
            ("REFERENCIA", 2),
            ("INFORMACIÓN", 2),
            ("", 0),
        ):
            lab = QLabel(text)
            lab.setObjectName("PaymentHeader")
            chl.addWidget(lab, stretch)

        pl.addWidget(ch)

        self.rows_host = QVBoxLayout()
        self.rows_host.setSpacing(7)
        pl.addLayout(self.rows_host)

        # =====================================================
        # PIEZA DE REPARACIÓN
        # =====================================================
        piece_card = GlassCard(radius=18, shadow=True, tint="clear")
        piece_layout = QVBoxLayout(piece_card)
        piece_layout.setContentsMargins(12, 10, 12, 10)
        piece_layout.setSpacing(7)

        piece_header = QHBoxLayout()
        piece_titles = QVBoxLayout()
        piece_titles.setSpacing(1)
        piece_title = QLabel("Pieza de reparación")
        piece_title.setObjectName("SectionTitle")
        piece_hint = QLabel("Se descuenta del inventario únicamente al cobrar.")
        piece_hint.setObjectName("SectionHint")
        piece_titles.addWidget(piece_title)
        piece_titles.addWidget(piece_hint)
        piece_header.addLayout(piece_titles)
        piece_header.addStretch()

        manage_inventory = GlassButton("Gestionar", variant=GlassButton.SECONDARY)
        manage_inventory.setMinimumWidth(92)
        manage_inventory.setMinimumHeight(34)
        manage_inventory.setAutoDefault(False)
        manage_inventory.setDefault(False)
        manage_inventory.clicked.connect(self._manage_inventory)
        piece_header.addWidget(manage_inventory)
        piece_layout.addLayout(piece_header)

        piece_controls = QHBoxLayout()
        piece_controls.setSpacing(8)

        self.piece_external = QCheckBox("Pieza externa")
        self.piece_external.setStyleSheet("""
            QCheckBox { color:#5E5367; font-size:12px; font-weight:700; spacing:7px; }
            QCheckBox::indicator { width:18px; height:18px; border-radius:6px; border:1px solid #B99BDD; background:rgba(255,255,255,180); }
            QCheckBox::indicator:hover { border:1px solid #9568C9; }
            QCheckBox::indicator:checked { background:#8B58C7; border:1px solid #7F55B7; }
        """)
        self.piece_external.setToolTip("La pieza la proporciona el cliente. No se descuenta inventario ni se genera garantía de pieza.")
        self.piece_external.toggled.connect(self._piece_external_changed)
        piece_controls.addWidget(self.piece_external)

        self.piece_selector = GlassComboBox()
        self.piece_selector.setPlaceholderText("Seleccionar pieza de inventario")
        self.piece_selector.setMinimumWidth(260)
        self.piece_selector.currentIndexChanged.connect(lambda _index: self._piece_selection_changed())
        piece_controls.addWidget(self.piece_selector, 1)
        piece_layout.addLayout(piece_controls)

        self.piece_info = QLabel("Sin pieza registrada para esta reparación.")
        self.piece_info.setObjectName("SectionHint")
        self.piece_info.setWordWrap(True)
        piece_layout.addWidget(self.piece_info)

        pl.addStretch()

        self._refresh_piece_selector()
        body.addWidget(payments, 4)

        # =====================================================
        # DERECHA: RESUMEN Y COBRO
        # =====================================================

        right = QVBoxLayout()
        right.setSpacing(10)

        financial = GlassCard(radius=20, shadow=True, tint="soft")
        fl = QVBoxLayout(financial)
        fl.setContentsMargins(14, 10, 14, 10)
        fl.setSpacing(6)

        ft = QLabel("Resumen y cobro")
        ft.setObjectName("SectionTitle")
        ft.setStyleSheet(
            "font-size: 18px; font-weight: 800; color: #5E437F;"
        )
        fl.addWidget(ft)

        self.total_card = self._make_summary_card("TOTAL", "SummaryValuePurple")
        self.total_card.value_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        total_caption = self.total_card.findChild(
            QLabel,
            "SummaryCaption",
        )
        if total_caption is not None:
            total_caption.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

        self.advance_card = self._make_summary_card("ANTICIPO", "SummaryValue")
        self.balance_card = self._make_summary_card(
            "SALDO PENDIENTE",
            "SummaryValueBurgundy",
        )

        # Primero lo que ya se pagó y lo que falta.
        top_financial = QHBoxLayout()
        top_financial.setSpacing(8)
        top_financial.addWidget(self.advance_card, 1)
        top_financial.addWidget(self.balance_card, 1)
        fl.addLayout(top_financial)

        self.discount_notice = GlassButton("", variant=GlassButton.SECONDARY)
        self.discount_notice.setObjectName("DiscountNotice")
        self.discount_notice.setMinimumHeight(38)
        self.discount_notice.setAutoDefault(False)
        self.discount_notice.setDefault(False)
        self.discount_notice.hide()
        self.discount_notice.clicked.connect(self._handle_discount_notice)
        fl.addWidget(self.discount_notice)

        cobro_box = GlassCard(radius=18, shadow=True, tint="clear")
        cb = QVBoxLayout(cobro_box)
        cb.setContentsMargins(14, 8, 14, 8)
        cb.setSpacing(3)

        cobro_caption = QLabel("COBRO · MXN")
        self.cobro_caption = cobro_caption
        cobro_caption.setObjectName("SummaryCaption")
        cobro_caption.setStyleSheet(
            "color: #6C4AB6; font-weight: 800;"
        )

        cobro_hint = QLabel(
            "Captura el importe. El teclado numérico funciona directamente aquí."
        )
        self.cobro_hint = cobro_hint
        cobro_hint.setObjectName("SectionHint")
        cobro_hint.setWordWrap(True)

        self.cobro_input = QLineEdit()
        self.cobro_input.setObjectName("CobroInput")
        self.cobro_input.setStyleSheet(
            "color: #6C4AB6; font-weight: 800;"
        )
        self.cobro_input.setAlignment(
            Qt.AlignmentFlag.AlignRight
        )
        self.cobro_input.setPlaceholderText("0.00")
        self.cobro_input.setClearButtonEnabled(False)
        self.cobro_input.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.cobro_input.setAttribute(
            Qt.WidgetAttribute.WA_InputMethodEnabled,
            True,
        )

        from PySide6.QtGui import QDoubleValidator
        self.cobro_input.setValidator(
            QDoubleValidator(0.0, 999999999.0, 2, self)
        )

        cb.addWidget(cobro_caption)
        cb.addWidget(cobro_hint)
        cb.addWidget(self.cobro_input)

        self.cobro_conversion = QLabel("")
        self.cobro_conversion.setObjectName("CobroConversion")
        self.cobro_conversion.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.cobro_conversion.setWordWrap(True)
        cb.addWidget(self.cobro_conversion)

        progress = QHBoxLayout()
        progress.setContentsMargins(0, 3, 0, 0)
        progress.setSpacing(12)

        self.cobro_accumulated = QLabel("COBRADO: $ 0.00 MXN")
        self.cobro_accumulated.setObjectName("CobroProgress")

        self.cobro_remaining = QLabel("FALTA: $ 0.00 MXN")
        self.cobro_remaining.setObjectName("CobroProgress")
        self.cobro_remaining.setAlignment(Qt.AlignmentFlag.AlignRight)

        progress.addWidget(self.cobro_accumulated, 1)
        progress.addWidget(self.cobro_remaining, 1)
        cb.addLayout(progress)

        self.cobro_status = QLabel("PENDIENTE DE COBRO")
        self.cobro_status.setObjectName("CobroStatus")
        self.cobro_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cb.addWidget(self.cobro_status)

        fl.addWidget(cobro_box)

        # CAMBIO y TOTAL comparten la misma fila visual.
        summary_bottom = QHBoxLayout()
        summary_bottom.setSpacing(8)

        self.change_card = self._make_summary_card(
            "CAMBIO",
            "SummaryValueBourbon",
        )
        self.change_card.value_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        summary_bottom.addWidget(self.change_card, 1)
        summary_bottom.addWidget(self.total_card, 1)
        fl.addLayout(summary_bottom)

        right.addWidget(financial, 1)

        warranty = GlassCard(radius=20, shadow=True, tint="purple")
        wl = QVBoxLayout(warranty)
        wl.setContentsMargins(16, 12, 16, 12)
        wl.setSpacing(3)

        warranty_header = QHBoxLayout()
        wt = QLabel("Garantía de la reparación")
        wt.setObjectName("SectionTitle")
        warranty_header.addWidget(wt)
        warranty_header.addStretch()

        self.edit_warranty_button = GlassButton(
            "Editar",
            variant=GlassButton.SECONDARY,
        )
        self.edit_warranty_button.setMinimumWidth(82)
        self.edit_warranty_button.setMinimumHeight(34)
        self.edit_warranty_button.setAutoDefault(False)
        self.edit_warranty_button.setDefault(False)
        self.edit_warranty_button.clicked.connect(self._edit_warranty)
        warranty_header.addWidget(self.edit_warranty_button)
        wl.addLayout(warranty_header)

        self.warranty_status = QLabel("Calculando garantía...")
        self.warranty_status.setObjectName("WarrantyValue")

        self.warranty_detail = QLabel("")
        self.warranty_detail.setObjectName("SectionHint")
        self.warranty_detail.setWordWrap(True)

        wl.addWidget(self.warranty_status)
        wl.addWidget(self.warranty_detail)

        right.addWidget(warranty, 0)

        body.addLayout(right, 6)

        # El checkout financiero y la operación técnica viven en pestañas
        # separadas. El cobro no debe cargar con el inventario de reparación.
        self.pos_tabs = QTabWidget()
        self.pos_tabs.setObjectName("RepairPOSTabs")
        self.pos_tabs.setDocumentMode(True)

        cobro_page = QWidget()
        cobro_layout = QVBoxLayout(cobro_page)
        cobro_layout.setContentsMargins(0, 0, 0, 0)
        cobro_layout.addLayout(body)

        tecnico_page = QWidget()
        tecnico_layout = QVBoxLayout(tecnico_page)
        tecnico_layout.setContentsMargins(0, 0, 0, 0)
        tecnico_layout.setSpacing(10)

        tecnico_header = QVBoxLayout()
        tecnico_header.setSpacing(2)
        tecnico_title = QLabel("POS Técnico")
        tecnico_title.setObjectName("SectionTitle")
        tecnico_title.setStyleSheet("font-size:18px;font-weight:800;color:#5E437F;")
        tecnico_context = QLabel("")
        tecnico_context.setObjectName("SectionHint")
        tecnico_context.setWordWrap(True)
        self.technical_context_label = tecnico_context
        tecnico_header.addWidget(tecnico_title)
        tecnico_header.addWidget(tecnico_context)
        tecnico_layout.addLayout(tecnico_header)
        tecnico_layout.addWidget(piece_card)
        tecnico_layout.addStretch()

        self.pos_tabs.addTab(cobro_page, "Cobro de reparación")
        self.pos_tabs.addTab(tecnico_page, "POS Técnico")
        root.addWidget(self.pos_tabs, 1)

        footer = QHBoxLayout()
        footer.setSpacing(8)

        fh = QLabel(
            "Al cobrar, el expediente pasará a ENTREGADO y se aplicará la garantía correspondiente."
        )
        fh.setObjectName("FooterHint")
        fh.setWordWrap(True)
        footer.addWidget(fh, 1)

        cancel = GlassButton(
            "Cancelar",
            variant=GlassButton.SECONDARY,
        )
        cancel.setMinimumWidth(105)
        cancel.setAutoDefault(False)
        cancel.setDefault(False)
        cancel.clicked.connect(self.reject)

        no_ticket = GlassButton(
            "Cobrar sin ticket",
            variant=GlassButton.SECONDARY,
        )
        no_ticket.setMinimumWidth(145)
        no_ticket.setAutoDefault(False)
        no_ticket.setDefault(False)
        no_ticket.clicked.connect(
            lambda: self.submit(False)
        )

        charge = GlassButton(
            "Cobrar e imprimir",
            variant=GlassButton.PRIMARY,
        )
        charge.setMinimumWidth(155)
        charge.setAutoDefault(False)
        charge.setDefault(False)
        charge.clicked.connect(
            lambda: self.submit(True)
        )

        self.cancel_button = cancel
        self.no_ticket_button = no_ticket
        self.charge_button = charge

        footer.addWidget(cancel)
        footer.addWidget(no_ticket)
        footer.addWidget(charge)
        root.addLayout(footer)

        self.cobro_input.textChanged.connect(
            self._cobro_text_changed
        )
        self.cobro_input.returnPressed.connect(
            self._confirm_cobro_entry
        )

        app = QApplication.instance()
        if app is not None:
            app.focusChanged.connect(self._on_focus_changed)

        self._refresh_warranty_preview()

    def _handle_discount_notice(self):
        if self.discount_value <= 0:
            return
        result = GlassMessageBox.question(
            self,
            "Descuento disponible",
            "Este cliente cumple con las condiciones del descuento.\n\n"
            "Si lo aplicas, el total y el cobro se actualizarán automáticamente "
            "y la operación quedará identificada como venta con descuento.\n\n"
            "¿Deseas aplicar el descuento?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if result == QMessageBox.Yes:
            self._refresh_discount_state()

    def _refresh_discount_state(self):
        if self.discount_value > 0:
            self.discount_notice.setText(
                "DESCUENTO APLICADO  ·  $ {:,.2f} {}".format(
                    self.discount_value,
                    self.order.currency_code,
                )
            )
            self.discount_notice.show()
            self._start_discount_blink()
        else:
            self.discount_notice.hide()

    def _start_discount_blink(self):
        effect = self.discount_notice.graphicsEffect()
        if effect is None:
            effect = QGraphicsOpacityEffect(self.discount_notice)
            self.discount_notice.setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b"opacity", self.discount_notice)
        animation.setDuration(1800)
        animation.setStartValue(0.68)
        animation.setKeyValueAt(0.5, 1.0)
        animation.setEndValue(0.68)
        animation.setEasingCurve(QEasingCurve.Type.InOutSine)
        animation.setLoopCount(-1)
        animation.start()
        self._discount_animation = animation

    def _edit_warranty(self):
        current_user = self.user or {}
        is_admin = str(current_user.get("role", "")).upper() == "ADMIN"

        if not is_admin:
            dialog = GlassDialog(parent=self, title="Autorización de administrador")
            dialog.setMinimumSize(460, 250)
            dialog.resize(520, 290)
            layout = QVBoxLayout(dialog)
            layout.setContentsMargins(34, 30, 34, 30)
            layout.setSpacing(14)

            title = QLabel("Autorización de administrador")
            title.setStyleSheet("color:#292631;font-size:20px;font-weight:800;")
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)

            message = QLabel(
                "Ingresa la contraseña de un administrador para modificar "
                "la garantía de esta venta."
            )
            message.setWordWrap(True)
            message.setAlignment(Qt.AlignmentFlag.AlignCenter)
            message.setStyleSheet("color:#66606F;font-size:13px;")

            password = QLineEdit()
            password.setEchoMode(QLineEdit.EchoMode.Password)
            password.setPlaceholderText("Contraseña del administrador")

            buttons = QHBoxLayout()
            cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
            accept = GlassButton("Continuar", variant=GlassButton.PRIMARY)
            cancel.clicked.connect(dialog.reject)
            accept.clicked.connect(dialog.accept)
            buttons.addWidget(cancel)
            buttons.addStretch(1)
            buttons.addWidget(accept)

            layout.addWidget(title)
            layout.addWidget(message)
            layout.addWidget(password)
            layout.addLayout(buttons)

            dialog.show()
            password.setFocus()
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            admin = authenticate_admin_password(password.text())
            if admin is None:
                GlassMessageBox.warning(
                    self,
                    "Acceso denegado",
                    "La contraseña del administrador no es válida.",
                )
                return

        if self.warranty_days_override is not None:
            current_days = max(int(self.warranty_days_override), 0)
        else:
            _, resolved_days, resolved_applies = resolve_warranty_for_service(
                self.order.failure_description or "",
                fallback_days=max(int(self.order.warranty_days or 0), 0),
                repair_type_id=self.order.repair_type_id,
                repair_variant_id=self.order.repair_variant_id,
            )
            current_days = int(resolved_days) if resolved_applies else 0

        dialog = GlassDialog(parent=self, title="Editar garantía")
        dialog.setMinimumSize(460, 250)
        dialog.resize(520, 290)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(14)

        title = QLabel("Editar garantía para esta venta")
        title.setStyleSheet("color:#292631;font-size:20px;font-weight:800;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        message = QLabel(
            "Define los días de garantía. Usa 0 para indicar que esta venta "
            "no tendrá garantía."
        )
        message.setWordWrap(True)
        message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        message.setStyleSheet("color:#66606F;font-size:13px;")

        days = QSpinBox()
        days.setRange(0, 3650)
        days.setValue(int(current_days))
        days.setSuffix(" días")

        buttons = QHBoxLayout()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        accept = GlassButton("Guardar", variant=GlassButton.PRIMARY)
        cancel.clicked.connect(dialog.reject)
        accept.clicked.connect(dialog.accept)
        buttons.addWidget(cancel)
        buttons.addStretch(1)
        buttons.addWidget(accept)

        layout.addWidget(title)
        layout.addWidget(message)
        layout.addWidget(days)
        layout.addLayout(buttons)

        dialog.show()
        days.setFocus()
        days.selectAll()

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        self.warranty_days_override = int(days.value())
        self.warranty_applies_override = bool(days.value() > 0)
        self._refresh_warranty_preview()

    def _fit_to_available_screen(self):
        screen = self.screen() or QGuiApplication.primaryScreen()

        if screen is None:
            self.setMinimumSize(760, 560)
            self.resize(1040, 700)
            return

        available = screen.availableGeometry()

        margin = 18
        minimum_width = max(
            760,
            min(1120, available.width() - 2 * margin),
        )
        minimum_height = max(
            500,
            min(700, available.height() - 2 * margin),
        )

        target_width = min(
            1400,
            max(minimum_width, available.width() - 2 * margin),
        )
        target_height = min(
            840,
            max(minimum_height, available.height() - 2 * margin),
        )

        self.setMinimumSize(minimum_width, minimum_height)

        # En pantallas bajas priorizamos que COBRO y CAMBIO queden
        # completamente visibles dentro del bloque financiero.
        if hasattr(self, "cobro_hint"):
            self.cobro_hint.setVisible(available.height() >= 720)

        self.resize(
            min(target_width, available.width() - 2),
            min(target_height, available.height() - 2),
        )

        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())

    def showEvent(self, event):
        super().showEvent(event)
        self._fit_to_available_screen()
        self.raise_()
        self.activateWindow()
        QTimer.singleShot(0, self._focus_cobro)

    def _focus_cobro(self):
        if not self.payment_rows:
            return

        self._sync_cobro_from_active()
        self.cobro_input.setFocus(Qt.FocusReason.OtherFocusReason)
        self.cobro_input.selectAll()

    def eventFilter(self, obj, event):
        # Cualquier clic dentro de una fila selecciona esa fila. No
        # consumimos el evento, así que sus controles conservan su clic.
        if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            widget = obj if isinstance(obj, QWidget) else None
            while isinstance(widget, QWidget):
                if isinstance(widget, PaymentRowFrame):
                    for index, item in enumerate(self.payment_rows):
                        if item[0] is widget:
                            self._set_active_payment_index(index)
                            break
                    break
                widget = widget.parentWidget()

        if not self.isVisible() or not self.isActiveWindow():
            return super().eventFilter(obj, event)

        if event.type() != QEvent.Type.KeyPress:
            return super().eventFilter(obj, event)

        widget = obj if isinstance(obj, QWidget) else None
        inside = False
        while isinstance(widget, QWidget):
            if widget is self:
                inside = True
                break
            widget = widget.parentWidget()
        if not inside or isinstance(obj, (QLineEdit, GlassComboBox)):
            return super().eventFilter(obj, event)

        digits = {
            Qt.Key.Key_0: "0", Qt.Key.Key_1: "1", Qt.Key.Key_2: "2",
            Qt.Key.Key_3: "3", Qt.Key.Key_4: "4", Qt.Key.Key_5: "5",
            Qt.Key.Key_6: "6", Qt.Key.Key_7: "7", Qt.Key.Key_8: "8",
            Qt.Key.Key_9: "9",
        }
        key = event.key()
        if key in digits:
            self.cobro_input.setFocus(Qt.FocusReason.OtherFocusReason)
            if self.cobro_input.text() in ("", "0.00"):
                self.cobro_input.clear()
            self.cobro_input.insert(digits[key])
            event.accept()
            return True
        if key in (Qt.Key.Key_Period, Qt.Key.Key_Comma):
            self.cobro_input.setFocus(Qt.FocusReason.OtherFocusReason)
            self.cobro_input.insert(".")
            event.accept()
            return True
        return super().eventFilter(obj, event)

    def keyPressEvent(self, event):
        key = event.key()
        digits = {
            Qt.Key.Key_0: "0", Qt.Key.Key_1: "1", Qt.Key.Key_2: "2",
            Qt.Key.Key_3: "3", Qt.Key.Key_4: "4", Qt.Key.Key_5: "5",
            Qt.Key.Key_6: "6", Qt.Key.Key_7: "7", Qt.Key.Key_8: "8",
            Qt.Key.Key_9: "9",
        }
        focus = self.focusWidget()
        if key in digits and not isinstance(focus, (QLineEdit, QComboBox)):
            self.cobro_input.setFocus(Qt.FocusReason.OtherFocusReason)
            if self.cobro_input.text() in ("", "0.00"):
                self.cobro_input.clear()
            self.cobro_input.insert(digits[key])
            event.accept()
            return
        if key in (Qt.Key.Key_Period, Qt.Key.Key_Comma) and not isinstance(focus, (QLineEdit, QComboBox)):
            self.cobro_input.setFocus(Qt.FocusReason.OtherFocusReason)
            self.cobro_input.insert(".")
            event.accept()
            return
        super().keyPressEvent(event)

    def _on_focus_changed(self, _old, new):
        if new is None:
            return

        for index, item in enumerate(self.payment_rows):
            row = item[0]
            widget = new
            while widget is not None:
                if widget is row:
                    self._set_active_payment_index(index)
                    return
                widget = widget.parentWidget()

    def _set_active_payment_index(self, index, refresh=True):
        if not self.payment_rows:
            return

        index = min(max(int(index), 0), len(self.payment_rows) - 1)
        self.active_payment_index = index

        for row_index, item in enumerate(self.payment_rows):
            row = item[0]
            row.setProperty("selected", row_index == index)
            row.style().unpolish(row)
            row.style().polish(row)
            row.update()

        self._sync_cobro_from_active()

        if refresh:
            self._update_cobro_conversion()
            self.refresh_summary()
            self.refresh_payment_totals()

    def _sync_cobro_from_active(self):
        if not self.payment_rows:
            return

        index = min(
            max(getattr(self, "active_payment_index", 0), 0),
            len(self.payment_rows) - 1,
        )
        self.active_payment_index = index

        amount = self.payment_rows[index][4].value()
        text = "" if amount <= 0 else "{:.2f}".format(amount)

        self.cobro_input.blockSignals(True)
        self.cobro_input.setText(text)
        self.cobro_input.blockSignals(False)
        self._update_cobro_conversion()

    def _parse_cobro(self):
        text = self.cobro_input.text().strip()

        if not text:
            return 0.0

        if "," in text and "." not in text:
            text = text.replace(",", ".")
        else:
            text = text.replace(",", "")

        try:
            return max(0.0, float(text))
        except ValueError:
            return 0.0

    def _cobro_text_changed(self, _text):
        if not self.payment_rows:
            return

        index = min(
            max(getattr(self, "active_payment_index", 0), 0),
            len(self.payment_rows) - 1,
        )
        self.active_payment_index = index

        amount = self.payment_rows[index][4]
        amount.setValue(self._parse_cobro())
        self._update_cobro_conversion()
        self.refresh_summary()
        self.refresh_payment_totals()

    def _update_cobro_conversion(self):
        if not self.payment_rows:
            self.cobro_caption.setText("COBRO · MXN")
            self.cobro_conversion.setText("")
            return

        index = min(
            max(getattr(self, "active_payment_index", 0), 0),
            len(self.payment_rows) - 1,
        )
        currency = self.payment_rows[index][2].currentText().strip().upper()

        # El importe que captura el cajero siempre está expresado en la
        # moneda seleccionada para ese pago. No mostramos una conversión
        # debajo de COBRO: la moneda debe quedar clara en el encabezado.
        self.cobro_caption.setText(
            "COBRO · {}".format(currency or "MXN")
        )
        self.cobro_conversion.setText("")

    def _confirm_cobro_entry(self):
        self._cobro_text_changed(self.cobro_input.text())

        if self.charge_button.isEnabled():
            self.charge_button.setFocus(Qt.FocusReason.TabFocusReason)

    def done(self, result):
        app = QApplication.instance()
        if app is not None:
            try:
                app.removeEventFilter(self)
            except (RuntimeError, TypeError):
                pass
            try:
                app.focusChanged.disconnect(self._on_focus_changed)
            except (RuntimeError, TypeError):
                pass

        super().done(result)

        parent = self.parentWidget()
        if parent is not None:
            parent_window = parent.window()
            if parent_window is not None:
                def restore_parent():
                    parent_window.setEnabled(True)
                    parent_window.raise_()
                    parent_window.activateWindow()
                    parent_window.setFocus(Qt.FocusReason.ActiveWindowFocusReason)

                QTimer.singleShot(0, restore_parent)

    def _make_summary_card(self, caption, value_object_name):
        card = GlassCard(radius=18, shadow=True, tint="clear")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(11, 6, 11, 6)
        layout.setSpacing(1)

        caption_label = QLabel(caption)
        caption_label.setObjectName("SummaryCaption")
        caption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        value_label = QLabel("$ 0.00 MXN")
        value_label.setObjectName(value_object_name)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(caption_label)
        layout.addWidget(value_label)

        secondary_label = QLabel("")
        secondary_label.setObjectName("SummarySecondary")
        secondary_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        secondary_label.setWordWrap(True)
        layout.addWidget(secondary_label)

        card.value_label = value_label
        card.secondary_label = secondary_label
        return card

    # =============================================================
    # Payment rows
    # =============================================================

    # =============================================================
    # Repair part / inventory
    # =============================================================

    def _technical_inventory_keywords(self):
        repair = get_repair_type(
            self.order.repair_type_id,
        ) if self.order.repair_type_id else None
        if repair is None:
            return "Inventario técnico", []

        code = (repair.code or "").upper()
        name = (repair.name or "").upper()
        text = f"{code} {name}"

        groups = [
            (("PANTALL", "DISPLAY", "LCD", "OLED"), "Pantallas", ("PANTALL", "DISPLAY", "LCD", "OLED")),
            (("CENTRO_CARGA", "CENTRO DE CARGA", "CARGA"), "Centro de carga", ("CARGA", "USB", "TYPE C", "TIPO C", "V8", "PIN")),
            (("BATER",), "Baterías", ("BATER",)),
            (("SOFTWARE", "SOFT"), "Software", ("SOFTWARE", "SOFT")),
            (("DIAGN",), "Diagnóstico", ("DIAGN",)),
        ]
        for needles, label, keywords in groups:
            if any(needle in text for needle in needles):
                return label, keywords
        return repair.name or "Inventario técnico", ()

    def _refresh_piece_selector(self):
        current_id = self.piece_selector.currentData() if hasattr(self.piece_selector, "currentData") else None
        items = get_inventory_items()
        context_label, keywords = self._technical_inventory_keywords()

        if hasattr(self, "technical_context_label"):
            if keywords:
                self.technical_context_label.setText(
                    f"Reparación seleccionada: {context_label}. "
                    "Aquí solo se muestran piezas relacionadas con esta operación."
                )
            else:
                self.technical_context_label.setText(
                    "Esta reparación no tiene una familia de inventario técnico definida todavía."
                )

        self.piece_selector.clear()
        self.piece_selector.addItem("Sin pieza de inventario", None)

        filtered = []
        for item in items:
            haystack = " ".join(
                str(value or "") for value in (item.category, item.name, item.sku)
            ).upper()
            if keywords and not any(keyword in haystack for keyword in keywords):
                continue
            filtered.append(item)

        for item in filtered:
            label = "{}{} · {} pzas".format(
                f"[{item.sku}] " if item.sku else "",
                item.name,
                int(item.stock) if item.stock.is_integer() else item.stock,
            )
            self.piece_selector.addItem(label, item.id)

        self.piece_info.setText(
            f"{context_label}: selecciona la pieza que se instalará."
            if keywords
            else "Sin pieza de inventario registrada para esta reparación."
        )
        if current_id is not None:
            for index in range(self.piece_selector.count()):
                if self.piece_selector.itemData(index) == current_id:
                    self.piece_selector.setCurrentIndex(index)
                    break
        self._piece_external_changed(self.piece_external.isChecked())
        self._piece_selection_changed()

    def _piece_external_changed(self, checked):
        self.piece_selector.setEnabled(not checked)
        if checked:
            self.piece_selector.setCurrentIndex(0)
            self.piece_info.setText("Pieza externa: no se descuenta inventario y no genera garantía de pieza.")
        else:
            self._piece_selection_changed()
        if hasattr(self, "no_ticket_button"):
            self.refresh_payment_totals()

    def _piece_selection_changed(self):
        if self.piece_external.isChecked():
            self.piece_info.setText("Pieza externa: no se descuenta inventario y no genera garantía de pieza.")
            return
        item_id = self.piece_selector.currentData()
        if item_id is None:
            self.piece_info.setText("Sin pieza de inventario registrada para esta reparación.")
            return
        items = get_inventory_items()
        item = next((value for value in items if value.id == item_id), None)
        if item is None:
            self.piece_info.setText("La pieza seleccionada ya no está disponible.")
            return
        self.piece_info.setText(
            "{} · Existencia: {} · Se descontará 1 pieza al cobrar.".format(
                item.name,
                int(item.stock) if item.stock.is_integer() else item.stock,
            )
        )
        if hasattr(self, "no_ticket_button"):
            self.refresh_payment_totals()

    def _piece_selection_payload(self):
        if self.piece_external.isChecked():
            return PART_EXTERNAL, None
        item_id = self.piece_selector.currentData()
        if item_id is None:
            return PART_NONE, None
        return PART_INVENTORY, int(item_id)

    def _manage_inventory(self):
        dialog = InventoryManagerDialog(self)
        dialog.exec()
        self._refresh_piece_selector()

    def add_payment_row(self):
        row = PaymentRowFrame()
        row.setObjectName("PaymentRow")

        layout = QHBoxLayout(row)
        layout.setContentsMargins(9, 6, 8, 6)
        layout.setSpacing(8)

        method = GlassComboBox()
        method.setObjectName("PaymentSelector")
        enabled_methods = get_enabled_payment_methods()
        method.addItems(enabled_methods)
        if enabled_methods:
            method.setCurrentIndex(0)

        currency = GlassComboBox()
        currency.setObjectName("PaymentSelector")
        enabled_currencies = get_enabled_currencies()
        if self.order.currency_code not in enabled_currencies:
            enabled_currencies.insert(0, self.order.currency_code)
        currency.addItems(enabled_currencies)
        currency.setCurrentText(self.order.currency_code)
        currency.setMinimumWidth(88)
        currency.hide()

        amount = QDoubleSpinBox()
        amount.setDecimals(2)
        amount.setMaximum(999999999)
        amount.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        amount.setValue(0.0)
        amount.hide()

        reference = QLineEdit()
        reference.setReadOnly(False)
        reference.setEnabled(True)
        reference.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        reference.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled, True)
        reference.setPlaceholderText("Referencia")
        reference.hide()

        info = QLabel("")
        info.setObjectName("PaymentInfo")
        info.setWordWrap(True)

        remove = GlassButton("Eliminar", variant=GlassButton.GHOST)
        remove.setObjectName("RemovePayment")
        remove.setMinimumHeight(38)
        remove.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed)

        layout.addWidget(method, 2)
        layout.addWidget(currency, 1)
        layout.addWidget(reference, 2)
        layout.addWidget(info, 2)
        layout.addWidget(remove, 0)

        self.rows_host.addWidget(row)

        item = (row, method, currency, reference, amount, info)
        self.payment_rows.append(item)

        method.currentTextChanged.connect(lambda _text: self._payment_method_changed(item))
        currency.currentTextChanged.connect(lambda _text: self._payment_currency_changed(item))
        reference.textChanged.connect(lambda _text: self.refresh_payment_totals())
        remove.clicked.connect(lambda: self.remove_payment_row(row))
        row.clicked.connect(
            lambda: self._set_active_payment_index(
                self.payment_rows.index(item)
            )
        )

        # La fila completa funciona como selector, incluso al hacer clic
        # sobre etiquetas y zonas ocupadas por widgets. Los controles
        # siguen recibiendo normalmente su propio clic.
        self._install_payment_row_click_filter(row)

        self._set_active_payment_index(len(self.payment_rows) - 1, refresh=False)
        self._payment_method_changed(item)
        self.refresh_payment_totals()

        if self.isVisible():
            self._sync_cobro_from_active()
            QTimer.singleShot(0, self._focus_cobro)

    def _install_payment_row_click_filter(self, row):
        for child in row.findChildren(QWidget):
            child.installEventFilter(self)

    def _payment_method_changed(self, item):
        row, method, currency, reference, amount, info = item
        selected = method.currentText().strip().upper()
        is_transfer = selected == "TRANSFERENCIA"
        is_card = selected == "TARJETA"
        is_cash = selected == "EFECTIVO"

        reference_visible = is_transfer or is_card
        reference.setVisible(reference_visible)
        if reference_visible:
            reference.setPlaceholderText("Referencia de transferencia" if is_transfer else "Referencia de tarjeta")
        else:
            reference.clear()

        currency.setVisible(is_cash)
        if not is_cash:
            currency.setCurrentText("MXN")

        if is_cash:
            info.setText("")
        elif is_transfer:
            info.setText("MXN · Requiere referencia")
        elif is_card:
            info.setText("MXN · Requiere referencia")
        else:
            info.setText("MXN")

        self._set_active_payment_index(
            self.payment_rows.index(item),
            refresh=False,
        )
        self._sync_cobro_from_active()
        self._update_cobro_conversion()
        self.refresh_payment_totals()

    def _payment_currency_changed(self, item):
        row, method, currency, reference, amount, info = item
        if method.currentText().strip().upper() == "EFECTIVO":
            selected_currency = currency.currentText().strip().upper()
            if selected_currency == self.order.currency_code:
                info.setText("")
            else:
                try:
                    rate = get_exchange_rate(selected_currency, self.order.currency_code)
                    info.setText(
                        "Tipo de cambio configurado: 1 {} = {:,.4f} {}".format(
                            selected_currency,
                            rate,
                            self.order.currency_code,
                        )
                    )
                except Exception as exc:
                    info.setText(str(exc))
        else:
            info.setText("")
        self._set_active_payment_index(
            self.payment_rows.index(item),
            refresh=False,
        )
        self._sync_cobro_from_active()
        self._update_cobro_conversion()
        self.refresh_summary()
        self.refresh_payment_totals()

        # El popup del combo es una ventana Qt independiente. Al elegir
        # MXN/USD debemos devolver explícitamente la activación al POS y el
        # foco al campo COBRO. El pequeño retardo evita que el cierre del
        # popup vuelva a robar el foco después de esta llamada.
        def restore_cobro_focus():
            if not self.isVisible():
                return
            self.raise_()
            self.activateWindow()
            self._focus_cobro()

        QTimer.singleShot(40, restore_cobro_focus)

    def remove_payment_row(self, row):
        # Siempre debe existir una forma de pago disponible para cobrar.
        if len(self.payment_rows) <= 1:
            self.payment_rows[0][4].setValue(0.0)
            self._sync_cobro_from_active()
            self.refresh_payment_totals()
            return

        for item in list(self.payment_rows):
            if item[0] is row:
                removed_index = self.payment_rows.index(item)
                self.payment_rows.remove(item)
                item[0].deleteLater()

                self._set_active_payment_index(
                    min(removed_index, len(self.payment_rows) - 1),
                    refresh=False,
                )

                self._sync_cobro_from_active()
                self.refresh_summary()
                self.refresh_payment_totals()
                return

    # =============================================================
    # Financial logic
    # =============================================================

    def refresh_summary(self):
        draft = prepare_repair_pos(
            self.order_id,
            [],
        )

        self.balance_due = draft.balance_due
        self.discount_value = draft.discount
        code = self.order.currency_code

        self.total_card.value_label.setText(
            "$ {:,.2f} {}".format(draft.total, code)
        )

        self.advance_card.value_label.setText(
            "$ {:,.2f} {}".format(
                draft.advance_recognized,
                code,
            )
        )

        balance_currency = code
        balance_value = draft.balance_due

        if self.payment_rows:
            active_index = min(
                max(getattr(self, "active_payment_index", 0), 0),
                len(self.payment_rows) - 1,
            )
            selected_currency = self.payment_rows[active_index][2].currentText().strip().upper()
            if selected_currency != code:
                try:
                    rate = get_exchange_rate(selected_currency, code)
                    if rate:
                        balance_value = draft.balance_due / rate
                        balance_currency = selected_currency
                except Exception:
                    pass

        self.balance_card.value_label.setText(
            "$ {:,.2f} {}".format(
                balance_value,
                balance_currency,
            )
        )

        self._refresh_discount_state()

    def _refresh_warranty_preview(self):
        try:
            rule, days, applies = resolve_warranty_for_service(
                self.order.failure_description or "",
                fallback_days=self.order.warranty_days or 0,
                repair_type_id=self.order.repair_type_id,
                repair_variant_id=self.order.repair_variant_id,
            )
            if self.warranty_days_override is not None:
                days = self.warranty_days_override
                applies = bool(self.warranty_applies_override)
                rule = None

            if applies and days > 0:
                from datetime import date, timedelta
                deadline = date.today() + timedelta(days=days)
                self.warranty_status.setText(
                    "GARANTÍA: {} días{}".format(
                        days,
                        " · AJUSTADA PARA ESTA VENTA"
                        if self.warranty_days_override is not None
                        else "",
                    )
                )
                source = (
                    "Regla: {}".format(rule.name)
                    if rule
                    else "Garantía configurada para el servicio"
                )
                self.warranty_detail.setText(
                    "{} · Vigente hasta {}".format(
                        source,
                        deadline.strftime("%d/%m/%Y"),
                    )
                )
            else:
                self.warranty_status.setText(
                    "GARANTÍA: NO APLICA"
                )
                self.warranty_detail.setText(
                    "Este servicio no generará una garantía al entregarse."
                )
        except Exception:
            self.warranty_status.setText(
                "GARANTÍA: POR CONFIRMAR"
            )
            self.warranty_detail.setText(
                "La garantía definitiva se resolverá al cerrar el expediente."
            )

    def refresh_payment_totals(self):
        try:
            piece_source, inventory_item_id = self._piece_selection_payload()
            draft = prepare_repair_pos(
                self.order_id,
                self.collect_lines(),
                discount=self.discount_value,
                piece_source=piece_source,
                inventory_item_id=inventory_item_id,
            )
            code = draft.currency_code

            self.change_card.value_label.setText(
                "$ {:,.2f} {}".format(
                    draft.total_change_base,
                    code,
                )
            )

            if self.payment_rows:
                selected_currency = self.payment_rows[
                    min(
                        max(getattr(self, "active_payment_index", 0), 0),
                        len(self.payment_rows) - 1,
                    )
                ][2].currentText().strip().upper()
                if selected_currency != code:
                    try:
                        rate = get_exchange_rate(selected_currency, code)
                        change_value = draft.total_change_base / rate if rate else 0.0
                        self.change_card.secondary_label.setText(
                            "Equivalente: $ {:,.2f} {}".format(change_value, selected_currency)
                        )
                    except Exception:
                        self.change_card.secondary_label.setText("")
                else:
                    self.change_card.secondary_label.setText("")
            else:
                self.change_card.secondary_label.setText("")

            self._refresh_cobro_status(draft)

        except Exception:
            self.change_card.value_label.setText(
                "$ 0.00 {}".format(
                    self.order.currency_code
                )
            )
            self.change_card.secondary_label.setText("")
            self._refresh_cobro_status(None)

    def _refresh_cobro_status(self, draft):
        """Muestra al cajero si el cobro está incompleto, exacto o genera cambio."""
        code = self.order.currency_code

        if draft is None:
            self.cobro_accumulated.setText("COBRADO: $ 0.00 {}".format(code))
            self.cobro_remaining.setText("FALTA: revisar cobro")
            self.cobro_status.setText("PENDIENTE DE COBRO")
            self.cobro_status.setStyleSheet("color: #806A8E; font-weight: 900;")
            self.no_ticket_button.setEnabled(False)
            self.charge_button.setEnabled(False)
            return

        accumulated = draft.total_applied
        remaining = max(draft.balance_due - draft.total_applied, 0.0)
        change = draft.total_change_base

        self.cobro_accumulated.setText(
            "COBRADO: $ {:,.2f} {}".format(accumulated, code)
        )

        if remaining > 0.005:
            self.cobro_remaining.setText(
                "FALTA: $ {:,.2f} {}".format(remaining, code)
            )
            self.cobro_status.setText("FALTA COBRAR")
            self.cobro_status.setStyleSheet(
                "color: #A35C70; font-weight: 900;"
            )
            self.no_ticket_button.setEnabled(False)
            self.charge_button.setEnabled(False)
            return

        self.cobro_remaining.setText("FALTA: $ 0.00 {}".format(code))

        if change > 0.005:
            self.cobro_status.setText(
                "CAMBIO: $ {:,.2f} {}".format(change, code)
            )
            self.cobro_status.setStyleSheet(
                "color: #7A3E52; font-weight: 900;"
            )
        else:
            self.cobro_status.setText("✓ PAGO COMPLETO")
            self.cobro_status.setStyleSheet(
                "color: #6C4AB6; font-weight: 900;"
            )

        self.no_ticket_button.setEnabled(True)
        self.charge_button.setEnabled(True)

    def collect_lines(self):
        lines = []

        for (row, method, currency, reference, amount, info) in self.payment_rows:
            if amount.value() > 0:
                selected_currency = currency.currentText().strip().upper()
                rate = (
                    get_exchange_rate(selected_currency, self.order.currency_code)
                    if selected_currency != self.order.currency_code
                    else 1.0
                )
                # El importe capturado está expresado en la moneda elegida.
                # Para el cálculo interno del taller debemos convertirlo a MXN:
                # 60 USD × 18.50 = 1,110.00 MXN.
                received = amount.value()
                lines.append(
                    RepairPaymentLine(
                        payment_method=method.currentText(),
                        received_amount=received,
                        currency_code=selected_currency,
                        exchange_rate=rate,
                        reference=reference.text().strip(),
                    )
                )

        return lines

    def submit(self, print_ticket):
        lines = self.collect_lines()

        try:
            piece_source, inventory_item_id = self._piece_selection_payload()
            draft = prepare_repair_pos(
                self.order_id,
                lines,
                discount=self.discount_value,
                print_ticket=print_ticket,
                piece_source=piece_source,
                inventory_item_id=inventory_item_id,
            )

            if not draft.is_fully_paid:
                raise ValueError(
                    "La reparación no está completamente pagada."
                )

            # C3: antes del cierre definitivo se advierte si todavía no
            # existe evidencia. No bloqueamos la entrega.
            evidence_count = get_service_order_evidence_count(self.order_id)
            if evidence_count == 0:
                warning = QMessageBox(self)
                warning.setIcon(QMessageBox.Icon.Warning)
                warning.setWindowTitle("Falta evidencia final")
                warning.setText(
                    "Falta evidencia final. Se recomienda agregarla antes de cerrar."
                )
                warning.setInformativeText(
                    "Puedes agregar evidencia ahora o continuar con la entrega. "
                    "Si continúas sin evidencia, el expediente conservará "
                    "permanentemente una advertencia de que fue entregado sin evidencia final."
                )

                add_button = warning.addButton(
                    "Agregar evidencia",
                    QMessageBox.ButtonRole.AcceptRole,
                )
                continue_button = warning.addButton(
                    "Continuar sin evidencia",
                    QMessageBox.ButtonRole.DestructiveRole,
                )

                warning.exec()

                if warning.clickedButton() is add_button:
                    self.done(2)
                    return

                if warning.clickedButton() is not continue_button:
                    return

            result = finalize_repair(
                self.order_id,
                payment_lines=lines,
                discount=self.discount_value,
                changed_by=(self.user or {}).get("id"),
                print_ticket=print_ticket,
                warranty_days_override=self.warranty_days_override,
                warranty_applies_override=self.warranty_applies_override,
                piece_source=piece_source,
                inventory_item_id=inventory_item_id,
            )

        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo cobrar",
                str(exc),
            )
            return

        warranty = (
            "Garantía: {} días.".format(
                result.warranty_days
            )
            if result.warranty_applies
            else "Garantía: NO APLICA."
        )

        ticket = (
            "Cierre marcado para emitir ticket."
            if result.print_ticket
            else "Cierre realizado sin ticket."
        )

        total = "$ {:,.2f} {}".format(
            result.total,
            self.order.currency_code,
        )

        GlassMessageBox.information(
            self,
            "Reparación entregada",
            "{} fue cerrada correctamente.\n"
            "Operación: {}\n"
            "Total: {}\n"
            "{}\n\n"
            "{}".format(
                self.order.folio,
                result.operation_number,
                total,
                warranty,
                ticket,
            ),
        )

        self.accept()
