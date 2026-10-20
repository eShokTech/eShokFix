from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QDoubleSpinBox, QLineEdit, QWidget, QSizePolicy, QApplication,
    QSpinBox, QGraphicsOpacityEffect, QMessageBox, QComboBox, QCheckBox,
)
from PySide6.QtCore import QTimer, Qt, QPropertyAnimation, QEasingCurve, QEvent, Signal
from PySide6.QtGui import QGuiApplication

from app.models.repair_pos import RepairPaymentLine
from app.services.auth_service import authenticate_admin_password
from app.services.repair_pos_service import (

    get_enabled_payment_methods,
    get_usd_exchange_rate,
    get_enabled_currencies,
    get_exchange_rate,
    prepare_repair_pos,
)
from app.services.repair_finalization_service import finalize_repair
from app.services.inventory_service import PART_EXTERNAL
from app.services.service_order_service import get_service_order
from app.services.device_service import get_device
from app.services.evidence_service import get_service_order_evidence_count
from app.services.warranty_rule_service import resolve_warranty_for_service
from app.services import promotion_service
from app.services import commercial_rules_service
from app.services.permission_service import has_permission
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_message_box import GlassMessageBox
from app.ui.components.glass_dialog import GlassDialog
from app.views.closed_ticket_view import show_repair_close_success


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
        self.promotion_id = None
        self.available_promotions = []
        self.fidelity_applied = False
        self.fidelity_discount = 0.0
        self.fidelity_eligible = False
        self.checkout_result = None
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
        self._fit_to_available_screen()

        self._apply_style()
        self._build_ui()

        self._discount_animation = None
        self.refresh_summary()
        self._refresh_available_promotions()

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
        pl.addStretch()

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

        self.fidelity_notice = GlassButton("", variant=GlassButton.SECONDARY)
        self.fidelity_notice.setObjectName("DiscountNotice")
        self.fidelity_notice.setMinimumHeight(38)
        self.fidelity_notice.setAutoDefault(False)
        self.fidelity_notice.setDefault(False)
        self.fidelity_notice.hide()
        self.fidelity_notice.clicked.connect(self._handle_fidelity_notice)
        fl.addWidget(self.fidelity_notice)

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

        self.external_piece_checkbox = QCheckBox("Pieza proporcionada por el cliente")
        self.external_piece_checkbox.setEnabled(has_permission(self.user, "services.piece_source.customer"))
        self.external_piece_checkbox.toggled.connect(self._external_piece_toggled)
        wl.addWidget(self.external_piece_checkbox)

        right.addWidget(warranty, 0)

        body.addLayout(right, 6)
        root.addLayout(body, 1)

        footer = QHBoxLayout()
        footer.setSpacing(8)

        fh = QLabel(
            "El cobro registra el pago. Después se abrirá POS Técnico para completar la operación interna."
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
        no_ticket.setMinimumWidth(135)
        no_ticket.setAutoDefault(False)
        no_ticket.setDefault(False)
        no_ticket.clicked.connect(
            lambda: self.submit(False)
        )

        print_ticket = GlassButton(
            "Cobrar e imprimir",
            variant=GlassButton.PRIMARY,
        )
        print_ticket.setMinimumWidth(135)
        print_ticket.setAutoDefault(False)
        print_ticket.setDefault(False)
        print_ticket.clicked.connect(
            lambda: self.submit(True)
        )

        self.cancel_button = cancel
        self.no_ticket_button = no_ticket
        self.print_ticket_button = print_ticket
        # Compatibilidad con el control de foco existente.
        self.continue_button = print_ticket
        self.charge_button = print_ticket

        footer.addWidget(cancel)
        footer.addWidget(no_ticket)
        footer.addWidget(print_ticket)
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
        if not has_permission(self.user, 'services.promotion.apply'):
            GlassMessageBox.warning(self, 'Acción no permitida', 'No tienes permiso para aplicar promociones o descuentos en reparaciones.')
            return
        if self.fidelity_applied:
            GlassMessageBox.information(
                self, "Beneficios alternativos",
                "Este cobro ya tiene Fidelidad aplicada. No se puede combinar con una promoción."
            )
            return
        if not self.available_promotions:
            return
        promotion = self.available_promotions[0]
        discount = promotion_service.calculate_discount(
            promotion, float(self.order.price or 0)
        )
        if discount <= 0:
            return
        result = GlassMessageBox.question(
            self,
            "Beneficio disponible",
            "El cliente cumple las condiciones de esta promoción:\n\n"
            "{}\n{}\n\n"
            "Beneficio: $ {:,.2f} {}\n\n"
            "¿Deseas aplicar este beneficio al cobro?".format(
                promotion.name,
                promotion.description or "Promoción disponible para este cliente.",
                discount,
                self.order.currency_code,
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if result != QMessageBox.Yes:
            return
        self.promotion_id = promotion.id
        self.discount_value = discount
        self._refresh_discount_state()
        self.refresh_summary()
        self.refresh_payment_totals()

    def _handle_fidelity_notice(self):
        if not has_permission(self.user, 'services.fidelity.apply'):
            GlassMessageBox.warning(self, 'Acción no permitida', 'No tienes permiso para aplicar o retirar Fidelidad en reparaciones.')
            return
        if self.promotion_id is not None:
            GlassMessageBox.information(
                self, "Beneficios alternativos",
                "Este cobro ya tiene una promoción aplicada. No se puede combinar con Fidelidad."
            )
            return
        if self.fidelity_applied:
            self.fidelity_applied = False
            self.fidelity_discount = 0.0
            self._refresh_discount_state()
            self.refresh_summary()
            self.refresh_payment_totals()
            return
        if not self.fidelity_eligible or self.fidelity_discount <= 0:
            self._refresh_fidelity_state()
            if not self.fidelity_eligible:
                GlassMessageBox.information(
                    self, "Fidelidad no disponible",
                    "Este cliente o el importe de la reparación no cumple las condiciones configuradas."
                )
            return
        result = GlassMessageBox.question(
            self,
            "Aplicar Fidelidad",
            "El cliente cumple las condiciones de Fidelidad.\n\n"
            "Beneficio: $ {:,.2f} {}\n\n"
            "¿Deseas aplicar este beneficio al cobro?".format(
                self.fidelity_discount, self.order.currency_code
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if result != QMessageBox.Yes:
            return
        self.fidelity_applied = True
        self._refresh_discount_state()
        self.refresh_summary()
        self.refresh_payment_totals()

    def _active_discount_total(self):
        return round(
            float(self.discount_value or 0) +
            (float(self.fidelity_discount or 0) if self.fidelity_applied else 0.0),
            2,
        )

    def _refresh_fidelity_state(self):
        self.fidelity_eligible = False
        self.fidelity_discount = 0.0
        if self.order.client_id:
            try:
                self.fidelity_eligible = commercial_rules_service.get_fidelity_eligibility(
                    self.order.client_id,
                    purchase_amount=float(self.order.price or 0),
                )
                if self.fidelity_eligible:
                    self.fidelity_discount = commercial_rules_service.calculate_fidelity_benefit(
                        float(self.order.price or 0)
                    )
            except Exception:
                self.fidelity_eligible = False
                self.fidelity_discount = 0.0

        if self.fidelity_applied:
            self.fidelity_notice.setText(
                "FIDELIDAD APLICADA  ·  $ {:,.2f} {}  ·  RETIRAR".format(
                    self.fidelity_discount, self.order.currency_code
                )
            )
            self.fidelity_notice.setEnabled(has_permission(self.user, "services.fidelity.apply"))
            self.fidelity_notice.show()
        elif self.promotion_id is not None:
            self.fidelity_notice.setText("FIDELIDAD  ·  NO COMBINABLE CON PROMOCIÓN")
            self.fidelity_notice.setEnabled(False)
            self.fidelity_notice.show()
        elif self.fidelity_eligible and self.fidelity_discount > 0:
            self.fidelity_notice.setText(
                "FIDELIDAD DISPONIBLE  ·  AHORRO $ {:,.2f} {}".format(
                    self.fidelity_discount, self.order.currency_code
                )
            )
            self.fidelity_notice.setEnabled(True)
            self.fidelity_notice.show()
        else:
            self.fidelity_notice.hide()

    def _refresh_discount_state(self):
        if self.fidelity_applied:
            self.discount_notice.setText("PROMOCIÓN  ·  NO COMBINABLE CON FIDELIDAD")
            self.discount_notice.setEnabled(False)
            self.discount_notice.show()
            self._stop_discount_blink()
        elif self.promotion_id is not None and self.discount_value > 0:
            self.discount_notice.setEnabled(has_permission(self.user, "services.promotion.apply"))
            self.discount_notice.setText(
                "BENEFICIO APLICADO  ·  $ {:,.2f} {}".format(
                    self.discount_value, self.order.currency_code
                )
            )
            self.discount_notice.show()
            self._start_discount_blink()
        elif self.available_promotions:
            self.discount_notice.setEnabled(True)
            promotion = self.available_promotions[0]
            preview = promotion_service.calculate_discount(
                promotion, float(self.order.price or 0)
            )
            if preview > 0:
                self.discount_notice.setText(
                    "BENEFICIO DISPONIBLE  ·  {}".format(promotion.name)
                )
                self.discount_notice.show()
                self._stop_discount_blink()
            else:
                self.discount_notice.hide()
        else:
            self.discount_notice.hide()
        self._refresh_fidelity_state()

    def _stop_discount_blink(self):
        if self._discount_animation is not None:
            self._discount_animation.stop()
            self._discount_animation = None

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
        is_admin = has_permission(current_user, "services.warranty.override")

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
        currency.addItems(["MXN", "USD"])
        currency.setCurrentText("MXN")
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
        if method.currentText().strip().upper() == "EFECTIVO" and currency.currentText() == "USD":
            info.setText("Tipo de cambio configurado: 1 USD = $" + "{:,.2f}".format(get_usd_exchange_rate()) + " MXN")
        elif method.currentText().strip().upper() == "EFECTIVO":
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

    def _refresh_available_promotions(self):
        self.available_promotions = []
        if self.order.client_id:
            try:
                self.available_promotions = promotion_service.get_eligible_promotions(
                    self.order.client_id,
                    purchase_amount=float(self.order.price or 0),
                )
            except Exception:
                self.available_promotions = []
        self._refresh_discount_state()

    def refresh_summary(self):
        # Preserve the benefit already accepted by the cashier. Without passing
        # the current discount, the empty preview draft resets it to zero.
        draft = prepare_repair_pos(
            self.order_id,
            [],
            discount=self._active_discount_total(),
        )

        self.balance_due = draft.balance_due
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

    def _external_piece_toggled(self, checked):
        if checked and not has_permission(self.user, "services.piece_source.customer"):
            self.external_piece_checkbox.blockSignals(True)
            self.external_piece_checkbox.setChecked(False)
            self.external_piece_checkbox.blockSignals(False)
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para marcar una pieza como proporcionada por el cliente.")
            return
        # La pieza del cliente nunca genera garantía de pieza del taller.
        # La garantía de mano de obra se calcula de forma independiente.
        self._refresh_warranty_preview()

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
                    "Este servicio no generará una garantía de mano de obra."
                )
            if self.external_piece_checkbox.isChecked():
                self.warranty_detail.setText(
                    self.warranty_detail.text()
                    + "\nPieza proporcionada por el cliente. "
                    "El cliente asume la responsabilidad por defectos de fábrica de la pieza."
                )
        except Exception:
            self.warranty_status.setText(
                "GARANTÍA: POR CONFIRMAR"
            )
            self.warranty_detail.setText(
                "La garantía definitiva se resolverá al cerrar el expediente."
            )
            if self.external_piece_checkbox.isChecked():
                self.warranty_detail.setText(
                    self.warranty_detail.text()
                    + "\nPieza del cliente: la garantía, si aplica, cubre solo la mano de obra."
                )

    def refresh_payment_totals(self):
        try:
            draft = prepare_repair_pos(
                self.order_id,
                self.collect_lines(),
                discount=self._active_discount_total(),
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
            self.continue_button.setEnabled(False)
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
            self.continue_button.setEnabled(False)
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

        self.continue_button.setEnabled(True)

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
        if not has_permission(self.user, "services.payment.collect"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para cobrar reparaciones.")
            return
        lines = self.collect_lines()

        try:
            draft = prepare_repair_pos(
                self.order_id,
                lines,
                discount=self._active_discount_total(),
                print_ticket=print_ticket,
                piece_source=(
                    PART_EXTERNAL
                    if self.external_piece_checkbox.isChecked()
                    else "NONE"
                ),
            )
            if not draft.is_fully_paid:
                raise ValueError("La reparación no está completamente pagada.")

            result = finalize_repair(
                self.order_id,
                payment_lines=lines,
                discount=self.discount_value,
                promotion_id=self.promotion_id,
                fidelity_applied=self.fidelity_applied,
                changed_by=(self.user or {}).get("id"),
                print_ticket=print_ticket,
                warranty_days_override=self.warranty_days_override,
                warranty_applies_override=self.warranty_applies_override,
                piece_source=(
                    PART_EXTERNAL
                    if self.external_piece_checkbox.isChecked()
                    else "NONE"
                ),
            )

            printed = False
            if print_ticket:
                try:
                    from app.services.ticket_service import print_ticket as print_closed_ticket
                    print_closed_ticket(result.financial_operation_id)
                    printed = True
                except Exception as exc:
                    GlassMessageBox.warning(
                        self,
                        "Venta cerrada, impresión pendiente",
                        "La operación quedó cerrada correctamente, pero no se pudo imprimir el ticket.\n\n{}".format(exc),
                    )

            warranty_text = (
                "Garantía: {} días de mano de obra.".format(result.warranty_days)
                if result.warranty_applies
                else "Garantía de mano de obra: NO APLICA."
            )
            if self.external_piece_checkbox.isChecked():
                warranty_text += (
                    "\nPieza proporcionada por el cliente. "
                    "La garantía, si aplica, cubre únicamente la mano de obra. "
                    "El cliente asume la responsabilidad por defectos de fábrica de la pieza."
                )

            action = show_repair_close_success(
                self,
                result.financial_operation_id,
                "{} quedó entregada y la venta fue cerrada.\n"
                "Operación: {}\n"
                "Total: $ {:,.2f} {}\n"
                "{}\n\n"
                "POS Técnico queda pendiente y puede completarse ahora o después desde Corte.".format(
                    self.order.folio,
                    result.operation_number,
                    result.total,
                    self.order.currency_code,
                    warranty_text,
                ),
                printed=printed,
            )

            self.checkout_result = {
                "financial_operation_id": result.financial_operation_id,
                "operation_number": result.operation_number,
                "print_ticket": bool(print_ticket),
                "continue_to_technical": action == "Continuar",
                # Pasamos la selección explícitamente al POS Técnico; no debe
                # depender de que la columna opcional exista en la base local.
                "customer_provided_piece": self.external_piece_checkbox.isChecked(),
                "warranty_days": result.warranty_days,
                "warranty_applies": result.warranty_applies,
                "payment_lines": lines,
                "discount": self.discount_value,
                "promotion_id": self.promotion_id,
            }
            self.accept()
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo cerrar la venta",
                str(exc),
            )

