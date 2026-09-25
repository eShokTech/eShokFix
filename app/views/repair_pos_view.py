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
        self.resize(900, 650)
        self.setMinimumSize(820, 600)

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

            QLabel#FooterHint {
                color: #887C94;
                font-size: 11px;
            }
            """
        )

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)
        outer.setSpacing(0)

        surface = GlassCard(
            radius=28,
            shadow=True,
            tint="soft",
        )

        outer.addWidget(surface)

        root = QVBoxLayout(surface)
        root.setContentsMargins(30, 26, 30, 24)
        root.setSpacing(16)

        # ---------------------------------------------------------
        # Header
        # ---------------------------------------------------------

        header = QHBoxLayout()
        header.setSpacing(12)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title = QLabel("Cobro de reparación")
        title.setObjectName("Title")

        subtitle = QLabel(
            "Confirma el pago para cerrar y entregar el expediente."
        )
        subtitle.setObjectName("Subtitle")

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        header.addLayout(title_box)
        header.addStretch()

        folio_box = QVBoxLayout()
        folio_box.setSpacing(2)

        folio_caption = QLabel("EXPEDIENTE")
        folio_caption.setObjectName("SummaryCaption")
        folio_caption.setAlignment(Qt.AlignmentFlag.AlignRight)

        folio = QLabel(self.order.folio)
        folio.setObjectName("Folio")
        folio.setAlignment(Qt.AlignmentFlag.AlignRight)

        folio_box.addWidget(folio_caption)
        folio_box.addWidget(folio)

        header.addLayout(folio_box)
        root.addLayout(header)

        # ---------------------------------------------------------
        # Financial summary
        # ---------------------------------------------------------

        summary = QHBoxLayout()
        summary.setSpacing(12)

        self.total_card = self._make_summary_card(
            "TOTAL",
            "SummaryValue",
        )
        self.advance_card = self._make_summary_card(
            "ANTICIPO",
            "SummaryValue",
        )
        self.balance_card = self._make_summary_card(
            "SALDO PENDIENTE",
            "SummaryValuePurple",
        )

        summary.addWidget(self.total_card, 1)
        summary.addWidget(self.advance_card, 1)
        summary.addWidget(self.balance_card, 1)

        root.addLayout(summary)

        # ---------------------------------------------------------
        # Payments
        # ---------------------------------------------------------

        payments_card = GlassCard(radius=22, shadow=True, tint="soft")

        payments_layout = QVBoxLayout(payments_card)
        payments_layout.setContentsMargins(22, 20, 22, 20)
        payments_layout.setSpacing(12)

        payments_header = QHBoxLayout()
        payments_header.setSpacing(8)

        heading_box = QVBoxLayout()
        heading_box.setSpacing(2)

        heading = QLabel("Forma de pago")
        heading.setObjectName("SectionTitle")

        hint = QLabel(
            "Puedes dividir el saldo entre uno o varios métodos."
        )
        hint.setObjectName("SectionHint")

        heading_box.addWidget(heading)
        heading_box.addWidget(hint)

        payments_header.addLayout(heading_box)
        payments_header.addStretch()

        add = GlassButton(
            "+ Agregar pago",
            variant=GlassButton.SECONDARY,
        )
        add.setMinimumWidth(145)
        add.clicked.connect(self.add_payment_row)

        payments_header.addWidget(add)
        payments_layout.addLayout(payments_header)

        column_headers = QWidget()
        header_layout = QHBoxLayout(column_headers)
        header_layout.setContentsMargins(10, 0, 10, 0)
        header_layout.setSpacing(10)

        for text, stretch in (
            ("MÉTODO", 2),
            ("MONEDA", 1),
            ("IMPORTE", 1),
            ("TIPO DE CAMBIO", 1),
            ("REFERENCIA", 2),
            ("", 0),
        ):
            label = QLabel(text)
            label.setObjectName("PaymentHeader")
            header_layout.addWidget(label, stretch)

        payments_layout.addWidget(column_headers)

        self.rows_host = QVBoxLayout()
        self.rows_host.setSpacing(8)
        payments_layout.addLayout(self.rows_host)

        payment_totals = QHBoxLayout()
        payment_totals.setContentsMargins(10, 8, 10, 0)
        payment_totals.setSpacing(18)

        self.received_label = self._make_payment_total(
            "RECIBIDO",
        )
        self.applied_label = self._make_payment_total(
            "APLICADO",
        )
        self.change_label = self._make_payment_total(
            "CAMBIO",
            accent=True,
        )

        payment_totals.addWidget(self.received_label, 1)
        payment_totals.addWidget(self.applied_label, 1)
        payment_totals.addWidget(self.change_label, 1)

        payments_layout.addLayout(payment_totals)

        root.addWidget(payments_card, 1)

        # ---------------------------------------------------------
        # Footer
        # ---------------------------------------------------------

        footer = QHBoxLayout()
        footer.setSpacing(10)

        footer_hint = QLabel(
            "Al cobrar, el expediente pasará a ENTREGADO."
        )
        footer_hint.setObjectName("FooterHint")

        footer.addWidget(footer_hint)
        footer.addStretch()

        cancel = GlassButton(
            "Cancelar",
            variant=GlassButton.SECONDARY,
        )
        cancel.setMinimumWidth(105)
        cancel.clicked.connect(self.reject)

        no_ticket = GlassButton(
            "Cobrar sin ticket",
            variant=GlassButton.SECONDARY,
        )
        no_ticket.setMinimumWidth(145)
        no_ticket.clicked.connect(lambda: self.submit(False))

        charge = GlassButton(
            "Cobrar e imprimir",
            variant=GlassButton.PRIMARY,
        )
        charge.setMinimumWidth(155)
        charge.clicked.connect(lambda: self.submit(True))

        footer.addWidget(cancel)
        footer.addWidget(no_ticket)
        footer.addWidget(charge)

        root.addLayout(footer)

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

    def refresh_payment_totals(self):
        try:
            draft = prepare_repair_pos(
                self.order_id,
                self.collect_lines(),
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
                print_ticket=print_ticket,
            )

            if not draft.is_fully_paid:
                raise ValueError(
                    "La reparación no está completamente pagada."
                )

            result = finalize_repair(
                self.order_id,
                payment_lines=lines,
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
