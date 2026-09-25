from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QDoubleSpinBox, QLineEdit, QWidget, QSizePolicy,
)
from PySide6.QtCore import Qt

from app.models.repair_pos import RepairPaymentLine
from app.services.repair_finalization_service import finalize_repair
from app.services.repair_pos_service import (
    SUPPORTED_CURRENCIES,
    get_enabled_payment_methods,
    prepare_repair_pos,
)
from app.services.service_order_service import get_service_order
from app.services.device_service import get_device
from app.services.warranty_rule_service import resolve_warranty_for_service
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_message_box import GlassMessageBox


class RepairPOSDialog(QDialog):
    """Checkout de reparación con el sistema visual de eShokFix."""

    def __init__(self, order_id: int, parent=None):
        super().__init__(parent)

        self.order_id = order_id
        self.payment_rows = []
        self.order = get_service_order(order_id)

        if self.order is None or self.order.status != "LISTO":
            raise ValueError(
                "POS Reparación solo puede abrirse cuando el expediente está LISTO."
            )

        self.setWindowTitle("Cobro de reparación")
        self.setModal(True)
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )
        self.resize(980, 720)
        self.setMinimumSize(900, 680)

        self._apply_style()
        self._build_ui()

        self.refresh_summary()

        if self.balance_due > 0:
            self.add_payment_row()

    # =============================================================
    # Visual system
    # =============================================================

    def _apply_style(self):
        self.setStyleSheet(
            """
            QDialog {
                background: transparent;
                border: none;
            }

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
                font-size: 20px;
                font-weight: 700;
            }

            QLabel#SummaryValuePurple {
                color: #6C4AB6;
                font-size: 22px;
                font-weight: 700;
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

            QLabel#PaymentTotalCaption {
                color: #81758C;
                font-size: 10px;
                font-weight: 700;
            }

            QLabel#PaymentTotalValue {
                color: #2A2233;
                font-size: 15px;
                font-weight: 700;
            }

            QLabel#PaymentTotalValuePurple {
                color: #6C4AB6;
                font-size: 15px;
                font-weight: 700;
            }

            QLabel#ContextValue { color: #5E437F; font-size: 13px; font-weight: 700; }
            QLabel#WarrantyValue { color: #5E437F; font-size: 17px; font-weight: 700; }
            QLabel#FooterHint { color: #887C94; font-size: 11px; }
            """
        )

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)
        surface = GlassCard(radius=28, shadow=True, tint="soft")
        surface.setProperty("dark_border", True)
        outer.addWidget(surface)
        root = QVBoxLayout(surface)
        root.setContentsMargins(30, 26, 30, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel("Cobro de reparación"); title.setObjectName("Title")
        subtitle = QLabel("Revisa el resumen, confirma el pago y entrega el equipo."); subtitle.setObjectName("Subtitle")
        title_box.addWidget(title); title_box.addWidget(subtitle)
        header.addLayout(title_box); header.addStretch()
        folio_box = QVBoxLayout(); folio_box.setSpacing(2)
        fc = QLabel("EXPEDIENTE"); fc.setObjectName("SummaryCaption"); fc.setAlignment(Qt.AlignmentFlag.AlignRight)
        folio = QLabel(self.order.folio); folio.setObjectName("Folio"); folio.setAlignment(Qt.AlignmentFlag.AlignRight)
        folio_box.addWidget(fc); folio_box.addWidget(folio); header.addLayout(folio_box)
        root.addLayout(header)

        context = GlassCard(radius=18, shadow=False, tint="clear")
        cl = QHBoxLayout(context); cl.setContentsMargins(18, 12, 18, 12); cl.setSpacing(24)
        def context_item(caption, value, stretch=1):
            box=QVBoxLayout(); box.setSpacing(2)
            x=QLabel(caption); x.setObjectName("SummaryCaption")
            y=QLabel(value); y.setObjectName("ContextValue"); y.setWordWrap(True)
            box.addWidget(x); box.addWidget(y); cl.addLayout(box, stretch)
        device=get_device(self.order.device_id) if self.order.device_id else None
        device_text=" ".join(p for p in ((device.brand if device else ""), (device.model if device else "")) if p).strip() or "Equipo no especificado"
        context_item("CLIENTE", self.order.customer_name or "Cliente sin nombre")
        context_item("EQUIPO", device_text)
        context_item("SERVICIO", self.order.failure_description or "Reparación", 2)
        root.addWidget(context)

        body=QHBoxLayout(); body.setSpacing(14)

        left=QVBoxLayout(); left.setSpacing(12)
        financial=GlassCard(radius=20, shadow=True, tint="soft")
        fl=QVBoxLayout(financial); fl.setContentsMargins(20,18,20,18); fl.setSpacing(9)
        ft=QLabel("Resumen de reparación"); ft.setObjectName("SectionTitle"); fl.addWidget(ft)
        self.total_card=self._make_summary_card("TOTAL","SummaryValue")
        self.advance_card=self._make_summary_card("ANTICIPO","SummaryValue")
        self.balance_card=self._make_summary_card("SALDO PENDIENTE","SummaryValuePurple")
        fl.addWidget(self.total_card); fl.addWidget(self.advance_card); fl.addWidget(self.balance_card)
        dr=QHBoxLayout(); dc=QLabel("Descuento"); dc.setObjectName("SummaryCaption"); dr.addWidget(dc); dr.addStretch()
        self.discount_input=QDoubleSpinBox(); self.discount_input.setDecimals(2); self.discount_input.setMinimum(0); self.discount_input.setMaximum(999999999)
        self.discount_input.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons); self.discount_input.setMinimumWidth(120); self.discount_input.setKeyboardTracking(False)
        self.discount_input.valueChanged.connect(self._discount_changed)
        dr.addWidget(self.discount_input); fl.addLayout(dr); left.addWidget(financial)

        warranty=GlassCard(radius=20,shadow=True,tint="purple")
        wl=QVBoxLayout(warranty); wl.setContentsMargins(20,18,20,18); wl.setSpacing(5)
        wt=QLabel("Garantía de la reparación"); wt.setObjectName("SectionTitle"); wl.addWidget(wt)
        self.warranty_status=QLabel("Calculando garantía..."); self.warranty_status.setObjectName("WarrantyValue"); wl.addWidget(self.warranty_status)
        self.warranty_detail=QLabel(""); self.warranty_detail.setObjectName("SectionHint"); self.warranty_detail.setWordWrap(True); wl.addWidget(self.warranty_detail)
        left.addWidget(warranty); left.addStretch()
        body.addLayout(left,2)

        payments=GlassCard(radius=20,shadow=True,tint="soft")
        pl=QVBoxLayout(payments); pl.setContentsMargins(20,18,20,18); pl.setSpacing(10)
        ph=QHBoxLayout(); hb=QVBoxLayout(); hb.setSpacing(2)
        h=QLabel("Cobro"); h.setObjectName("SectionTitle")
        hint=QLabel("Puedes dividir el saldo entre uno o varios métodos."); hint.setObjectName("SectionHint")
        hb.addWidget(h); hb.addWidget(hint); ph.addLayout(hb); ph.addStretch()
        add=GlassButton("+ Agregar pago",variant=GlassButton.SECONDARY); add.setMinimumWidth(135); add.clicked.connect(self.add_payment_row); ph.addWidget(add); pl.addLayout(ph)
        ch=QWidget(); chl=QHBoxLayout(ch); chl.setContentsMargins(8,0,8,0); chl.setSpacing(8)
        for text,stretch in (("MÉTODO",2),("MONEDA",1),("IMPORTE",1),("CAMBIO",1),("REFERENCIA",2),("",0)):
            lab=QLabel(text); lab.setObjectName("PaymentHeader"); chl.addWidget(lab,stretch)
        pl.addWidget(ch); self.rows_host=QVBoxLayout(); self.rows_host.setSpacing(7); pl.addLayout(self.rows_host)
        pt=QHBoxLayout(); pt.setContentsMargins(8,8,8,0); pt.setSpacing(16)
        self.received_label=self._make_payment_total("RECIBIDO"); self.applied_label=self._make_payment_total("APLICADO"); self.change_label=self._make_payment_total("CAMBIO",accent=True)
        pt.addWidget(self.received_label,1); pt.addWidget(self.applied_label,1); pt.addWidget(self.change_label,1); pl.addLayout(pt); pl.addStretch()
        body.addWidget(payments,5); root.addLayout(body,1)

        footer=QHBoxLayout()
        fh=QLabel("Al cobrar, el expediente pasará a ENTREGADO y se aplicará la garantía correspondiente."); fh.setObjectName("FooterHint")
        footer.addWidget(fh); footer.addStretch()
        cancel=GlassButton("Cancelar",variant=GlassButton.SECONDARY); cancel.setMinimumWidth(100); cancel.clicked.connect(self.reject)
        no_ticket=GlassButton("Cobrar sin ticket",variant=GlassButton.SECONDARY); no_ticket.setMinimumWidth(140); no_ticket.clicked.connect(lambda:self.submit(False))
        charge=GlassButton("Cobrar e imprimir",variant=GlassButton.PRIMARY); charge.setMinimumWidth(150); charge.clicked.connect(lambda:self.submit(True))
        footer.addWidget(cancel); footer.addWidget(no_ticket); footer.addWidget(charge); root.addLayout(footer)
        self._refresh_warranty_preview()
    def _make_payment_total(self, caption, accent=False):
        box = QVBoxLayout()
        box.setSpacing(2)

        caption_label = QLabel(caption)
        caption_label.setObjectName("PaymentTotalCaption")

        value_label = QLabel("$ 0.00 MXN")
        value_label.setObjectName(
            "PaymentTotalValuePurple"
            if accent
            else "PaymentTotalValue"
        )

        box.addWidget(caption_label)
        box.addWidget(value_label)

        container = QWidget()
        container.setLayout(box)
        container.value_label = value_label
        return container

    def _make_summary_card(self, caption, value_object_name):
        card = GlassCard(radius=18, shadow=True, tint="clear")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(4)

        caption_label = QLabel(caption)
        caption_label.setObjectName("SummaryCaption")

        value_label = QLabel("$ 0.00 MXN")
        value_label.setObjectName(value_object_name)

        layout.addWidget(caption_label)
        layout.addWidget(value_label)

        card.value_label = value_label
        return card

    # =============================================================
    # Payment rows
    # =============================================================

    def add_payment_row(self):
        row = QFrame()
        row.setObjectName("PaymentRow")

        layout = QHBoxLayout(row)
        layout.setContentsMargins(10, 6, 8, 6)
        layout.setSpacing(10)

        method = GlassComboBox()
        enabled_methods = get_enabled_payment_methods()
        method.addItems(enabled_methods)
        if enabled_methods:
            method.setCurrentIndex(0)

        currency = GlassComboBox()
        currency.addItems(sorted(SUPPORTED_CURRENCIES))
        for index in range(currency.count()):
            if currency.itemText(index) == self.order.currency_code:
                currency.setCurrentIndex(index)
                break

        amount = QDoubleSpinBox()
        amount.setReadOnly(False)
        amount.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        amount.setKeyboardTracking(False)
        amount.setDecimals(2)
        amount.setMaximum(999999999)
        amount.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        initial_amount = self.balance_due if not self.payment_rows else 0.0
        amount.setValue(max(initial_amount, 0))

        rate = QDoubleSpinBox()
        rate.setReadOnly(False)
        rate.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        rate.setKeyboardTracking(False)
        rate.setDecimals(4)
        rate.setMaximum(999999)
        rate.setMinimum(0.0001)
        rate.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        rate.setValue(1.0)
        rate.setToolTip("Tipo de cambio aplicado a esta línea")
        amount.lineEdit().setPlaceholderText("0.00")
        rate.lineEdit().setPlaceholderText("1.0000")

        reference = QLineEdit()
        reference.setReadOnly(False)
        reference.setEnabled(True)
        reference.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        reference.setPlaceholderText("Referencia opcional")

        remove = GlassButton(
            "Eliminar",
            variant=GlassButton.GHOST,
        )
        remove.setObjectName("RemovePayment")
        remove.setMinimumHeight(34)
        remove.setSizePolicy(
            QSizePolicy.Policy.Minimum,
            QSizePolicy.Policy.Fixed,
        )

        for widget, stretch in (
            (method, 2),
            (currency, 1),
            (amount, 1),
            (rate, 1),
            (reference, 2),
            (remove, 0),
        ):
            layout.addWidget(widget, stretch)

        self.rows_host.addWidget(row)

        item = (
            row,
            method,
            currency,
            amount,
            rate,
            reference,
        )

        self.payment_rows.append(item)

        method.currentTextChanged.connect(
            lambda _text: self.refresh_payment_totals()
        )
        currency.currentTextChanged.connect(
            lambda _text: self.refresh_payment_totals()
        )
        amount.valueChanged.connect(
            lambda _value: self.refresh_payment_totals()
        )
        rate.valueChanged.connect(
            lambda _value: self.refresh_payment_totals()
        )
        reference.textChanged.connect(
            lambda _text: self.refresh_payment_totals()
        )

        remove.clicked.connect(
            lambda: self.remove_payment_row(row)
        )

        self.refresh_payment_totals()

    def remove_payment_row(self, row):
        for item in list(self.payment_rows):
            if item[0] is row:
                self.payment_rows.remove(item)
                item[0].deleteLater()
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
        self.discount_input.blockSignals(True)
        self.discount_input.setValue(draft.discount)
        self.discount_input.blockSignals(False)
        code = self.order.currency_code

        self.total_card.value_label.setText(
            "$ {:,.2f} {}".format(
                draft.total,
                code,
            )
        )

        self.advance_card.value_label.setText(
            "$ {:,.2f} {}".format(
                draft.advance_recognized,
                code,
            )
        )

        self.balance_card.value_label.setText(
            "$ {:,.2f} {}".format(
                draft.balance_due,
                code,
            )
        )

    def _refresh_warranty_preview(self):
        try:
            rule, days, applies = resolve_warranty_for_service(
                self.order.failure_description or "",
                fallback_days=self.order.warranty_days or 0,
            )
            if applies and days > 0:
                from datetime import date, timedelta
                deadline = date.today() + timedelta(days=days)
                self.warranty_status.setText("GARANTÍA: {} días".format(days))
                source = "Regla: {}".format(rule.name) if rule else "Garantía configurada para el servicio"
                self.warranty_detail.setText("{} · Vigente hasta {}".format(source, deadline.strftime("%d/%m/%Y")))
            else:
                self.warranty_status.setText("GARANTÍA: NO APLICA")
                self.warranty_detail.setText("Este servicio no generará una garantía al entregarse.")
        except Exception:
            self.warranty_status.setText("GARANTÍA: POR CONFIRMAR")
            self.warranty_detail.setText("La garantía definitiva se resolverá al cerrar el expediente.")

    def _discount_changed(self, _value):
        self.refresh_summary()
        self.refresh_payment_totals()

    def refresh_payment_totals(self):
        try:
            draft = prepare_repair_pos(
                self.order_id,
                self.collect_lines(),
                discount=self.discount_input.value(),
            )
            received = draft.total_received_base
            applied = draft.total_applied
            change = draft.total_change_base
            code = draft.currency_code

            self.received_label.value_label.setText(
                "$ {:,.2f} {}".format(received, code)
            )
            self.applied_label.value_label.setText(
                "$ {:,.2f} {}".format(applied, code)
            )
            self.change_label.value_label.setText(
                "$ {:,.2f} {}".format(change, code)
            )
        except Exception:
            self.received_label.value_label.setText(
                "$ 0.00 {}".format(self.order.currency_code)
            )
            self.applied_label.value_label.setText(
                "$ 0.00 {}".format(self.order.currency_code)
            )
            self.change_label.value_label.setText(
                "$ 0.00 {}".format(self.order.currency_code)
            )

    def collect_lines(self):
        lines = []

        for (
            row,
            method,
            currency,
            amount,
            rate,
            reference,
        ) in self.payment_rows:
            if amount.value() > 0:
                lines.append(
                    RepairPaymentLine(
                        payment_method=method.currentText(),
                        received_amount=amount.value(),
                        currency_code=currency.currentText(),
                        exchange_rate=rate.value(),
                        reference=reference.text().strip(),
                    )
                )

        return lines

    def submit(self, print_ticket):
        lines = self.collect_lines()

        try:
            draft = prepare_repair_pos(
                self.order_id,
                lines,
                discount=self.discount_input.value(),
                print_ticket=print_ticket,
            )

            if not draft.is_fully_paid:
                raise ValueError(
                    "La reparación no está completamente pagada."
                )

            result = finalize_repair(
                self.order_id,
                payment_lines=lines,
                discount=self.discount_input.value(),
                print_ticket=print_ticket,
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
