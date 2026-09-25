from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QComboBox,
    QDoubleSpinBox, QLineEdit, QPushButton, QCheckBox,
)
from app.models.repair_pos import RepairPaymentLine
from app.services.repair_finalization_service import finalize_repair
from app.services.repair_pos_service import SUPPORTED_CURRENCIES, get_enabled_payment_methods, prepare_repair_pos
from app.services.service_order_service import get_service_order
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_message_box import GlassMessageBox


class RepairPOSDialog(QDialog):
    """Checkout de reparación. Cancelar no modifica el expediente."""

    def __init__(self, order_id: int, parent=None):
        super().__init__(parent)
        self.order_id = order_id
        self.payment_rows = []
        self.order = get_service_order(order_id)
        if self.order is None or self.order.status != "LISTO":
            raise ValueError("POS Reparación solo puede abrirse cuando el expediente está LISTO.")
        self.setWindowTitle("POS Reparación")
        self.setModal(True)
        self.resize(760, 560)
        self.setStyleSheet("""
            QDialog { background:#F7F5FB; }
            QFrame#card { background:white; border:1px solid #E5DDF0; border-radius:12px; }
            QLabel#title { font-size:24px; font-weight:800; color:#292631; }
            QLabel#money { color:#6C4AB6; font-size:20px; font-weight:800; }
            QLabel#muted { color:#81798D; font-size:12px; }
            QComboBox,QDoubleSpinBox,QLineEdit { background:white; border:1px solid #DCCFEA; border-radius:8px; padding:7px; min-height:32px; }
            QPushButton#remove { border:none; color:#B44A5A; font-weight:700; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(24,20,24,20)
        root.setSpacing(12)
        head = QHBoxLayout()
        title = QLabel("POS Reparación")
        title.setObjectName("title")
        head.addWidget(title)
        head.addStretch()
        folio = QLabel("Folio {}".format(self.order.folio))
        folio.setObjectName("muted")
        head.addWidget(folio)
        root.addLayout(head)

        card = QFrame()
        card.setObjectName("card")
        summary = QHBoxLayout(card)
        self.total_label = QLabel()
        self.total_label.setObjectName("money")
        self.advance_label = QLabel()
        self.advance_label.setObjectName("muted")
        self.balance_label = QLabel()
        self.balance_label.setObjectName("money")
        summary.addWidget(self.total_label)
        summary.addStretch()
        summary.addWidget(self.advance_label)
        summary.addSpacing(20)
        summary.addWidget(self.balance_label)
        root.addWidget(card)

        payments = QFrame()
        payments.setObjectName("card")
        pl = QVBoxLayout(payments)
        ph = QHBoxLayout()
        label = QLabel("Pagos")
        label.setStyleSheet("font-weight:700; color:#292631;")
        ph.addWidget(label)
        ph.addStretch()
        add = GlassButton("+ Agregar pago", variant=GlassButton.SECONDARY)
        add.clicked.connect(self.add_payment_row)
        ph.addWidget(add)
        pl.addLayout(ph)
        self.rows_host = QVBoxLayout()
        self.rows_host.setSpacing(6)
        pl.addLayout(self.rows_host)
        root.addWidget(payments, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        charge = GlassButton("COBRAR E IMPRIMIR", variant=GlassButton.PRIMARY)
        charge.clicked.connect(lambda: self.submit(True))
        footer.addWidget(charge)
        no_ticket = GlassButton("COBRAR SIN TICKET", variant=GlassButton.SECONDARY)
        no_ticket.clicked.connect(lambda: self.submit(False))
        footer.addWidget(no_ticket)
        root.addLayout(footer)
        self.refresh_summary()
        if self.balance_due > 0:
            self.add_payment_row()

    def refresh_summary(self):
        draft = prepare_repair_pos(self.order_id, [])
        self.balance_due = draft.balance_due
        code = self.order.currency_code
        self.total_label.setText("Total: $" + "{:,.2f} {}".format(draft.total, code))
        self.advance_label.setText("Anticipo: $" + "{:,.2f} {}".format(draft.advance_recognized, code))
        self.balance_label.setText("Saldo: $" + "{:,.2f} {}".format(draft.balance_due, code))

    def add_payment_row(self):
        row = QFrame()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0,0,0,0)
        method = QComboBox()
        method.addItems(get_enabled_payment_methods())
        currency = QComboBox()
        currency.addItems(sorted(SUPPORTED_CURRENCIES))
        currency.setCurrentText(self.order.currency_code)
        amount = QDoubleSpinBox()
        amount.setDecimals(2)
        amount.setMaximum(999999999)
        amount.setValue(max(self.balance_due, 0))

        rate = QDoubleSpinBox()
        rate.setDecimals(4)
        rate.setMaximum(999999)
        rate.setMinimum(0.0001)
        rate.setValue(1.0)
        rate.setToolTip("Tipo de cambio aplicado a esta línea")

        reference = QLineEdit()
        reference.setPlaceholderText("Referencia (opcional)")
        remove = QPushButton("Eliminar")
        remove.setObjectName("remove")
        for widget, stretch in ((method,1),(currency,0),(amount,0),(rate,0),(reference,2),(remove,0)):
            layout.addWidget(widget, stretch)
        self.rows_host.addWidget(row)
        item = (row, method, currency, amount, rate, reference)
        self.payment_rows.append(item)
        remove.clicked.connect(lambda: self.remove_payment_row(row))

    def remove_payment_row(self, row):
        for item in list(self.payment_rows):
            if item[0] is row:
                self.payment_rows.remove(item)
                item[0].deleteLater()
                return

    def collect_lines(self):
        lines = []
        for row, method, currency, amount, rate, reference in self.payment_rows:
            if amount.value() > 0:
                lines.append(RepairPaymentLine(
                    payment_method=method.currentText(),
                    received_amount=amount.value(),
                    currency_code=currency.currentText(),
                    exchange_rate=rate.value(),
                    reference=reference.text().strip(),
                ))
        return lines

    def submit(self, print_ticket):
        lines = self.collect_lines()
        try:
            draft = prepare_repair_pos(self.order_id, lines, print_ticket=print_ticket)
            if not draft.is_fully_paid:
                raise ValueError("La reparación no está completamente pagada.")
            result = finalize_repair(self.order_id, payment_lines=lines, print_ticket=print_ticket)
        except Exception as exc:
            GlassMessageBox.critical(self, "No se pudo cobrar", str(exc))
            return

        warranty = (
            "Garantía: {} días.".format(result.warranty_days)
            if result.warranty_applies else "Garantía: NO APLICA."
        )
        ticket = "Cierre marcado para emitir ticket." if result.print_ticket else "Cierre realizado sin ticket."
        total = "$" + "{:,.2f} {}".format(result.total, self.order.currency_code)
        GlassMessageBox.information(
            self,
            "Reparación entregada",
            "{} fue cerrada correctamente.\nOperación: {}\nTotal: {}\n{}\n\n{}".format(
                self.order.folio, result.operation_number, total, warranty, ticket
            ),
        )
        self.accept()
