from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QTextBrowser,
    QWidget,
)

from app.services.permission_service import has_permission
from app.services.ticket_service import (
    TicketItem,
    DEFAULT_FOOTER,
    get_ticket_copies,
    get_ticket_footer,
    get_ticket_printer_name,
    get_ticket_width,
    list_printers,
    set_ticket_copies,
    set_ticket_footer,
    set_ticket_printer_name,
    set_ticket_width,
    TicketData,
    render_ticket_html,
    print_ticket_data,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.views.ticket_history_view import TicketHistoryDialog


class TicketConfigView(QWidget):
    back_requested = Signal()

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}
        self.setObjectName("ticketConfigView")
        self._build_ui()
        self._load()

    def _build_ui(self):
        self.setStyleSheet("""
            QWidget#ticketConfigView { background: transparent; }
            QLabel#ticketSectionTitle {
                color: #5f5869;
                font-size: 12px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            QLabel#ticketHint {
                color: #898391;
                font-size: 11px;
            }
            QPlainTextEdit#ticketFooter {
                border: 1px solid rgba(120, 100, 150, 45);
                border-radius: 14px;
                background: rgba(255,255,255,180);
                padding: 10px;
                color: #292631;
            }
            QTextBrowser#ticketPreview {
                border: 1px solid rgba(120, 100, 150, 45);
                border-radius: 18px;
                background: white;
                padding: 12px;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(12)

        header = QHBoxLayout()
        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)

        title_box = QVBoxLayout()
        title = QLabel("Tickets e impresión")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Configura el formato comercial, la impresora y el contenido que aparece al final del ticket."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        history = GlassButton("Historial de tickets", variant=GlassButton.SECONDARY)
        history.setMinimumWidth(145)
        history.clicked.connect(lambda: TicketHistoryDialog(self).exec())
        header.addWidget(history)

        root.addLayout(header)
        root.addSpacing(10)

        body = QHBoxLayout()
        body.setSpacing(18)

        left = QVBoxLayout()
        left.setSpacing(12)

        printer_card = GlassCard(radius=24, shadow=True, tint="soft")
        printer_layout = QVBoxLayout(printer_card)
        printer_layout.setContentsMargins(22, 20, 22, 20)
        printer_layout.setSpacing(10)

        label = QLabel("IMPRESORA")
        label.setObjectName("ticketSectionTitle")
        printer_layout.addWidget(label)

        form = QFormLayout()
        form.setSpacing(10)

        self.printer_combo = QComboBox()
        self.printer_combo.setMinimumWidth(280)
        form.addRow("Impresora", self.printer_combo)

        self.width_combo = QComboBox()
        self.width_combo.addItem("58 mm", "58")
        self.width_combo.addItem("80 mm", "80")
        form.addRow("Formato", self.width_combo)

        self.copies = QSpinBox()
        self.copies.setRange(1, 9)
        form.addRow("Copias", self.copies)

        printer_layout.addLayout(form)
        hint = QLabel("La configuración se aplica también a las reimpresiones.")
        hint.setObjectName("ticketHint")
        printer_layout.addWidget(hint)

        buttons = QHBoxLayout()
        refresh = GlassButton("Actualizar impresoras", variant=GlassButton.SECONDARY)
        refresh.clicked.connect(self._refresh_printers)
        save = GlassButton("Guardar configuración", variant=GlassButton.PRIMARY)
        save.clicked.connect(self._save)
        save.setEnabled(has_permission(self.user, "settings.tickets.edit"))
        test_print = GlassButton("Probar impresión", variant=GlassButton.SECONDARY)
        test_print.clicked.connect(self._test_print)
        buttons.addWidget(refresh)
        buttons.addWidget(test_print)
        buttons.addWidget(save)
        printer_layout.addLayout(buttons)

        left.addWidget(printer_card)

        footer_card = GlassCard(radius=24, shadow=True, tint="soft")
        footer_layout = QVBoxLayout(footer_card)
        footer_layout.setContentsMargins(22, 20, 22, 20)
        footer_layout.setSpacing(8)

        footer_title = QLabel("TEXTO FINAL DEL TICKET")
        footer_title.setObjectName("ticketSectionTitle")
        footer_layout.addWidget(footer_title)

        footer_hint = QLabel(
            "Texto libre y editable. Aquí puedes colocar las condiciones generales de garantía del local."
        )
        footer_hint.setObjectName("ticketHint")
        footer_hint.setWordWrap(True)
        footer_layout.addWidget(footer_hint)

        self.footer = QPlainTextEdit()
        self.footer.setObjectName("ticketFooter")
        self.footer.setMinimumHeight(180)
        self.footer.setPlaceholderText(DEFAULT_FOOTER)
        footer_layout.addWidget(self.footer)

        left.addWidget(footer_card, 1)

        preview_card = GlassCard(radius=24, shadow=True, tint="soft")
        preview_layout = QVBoxLayout(preview_card)
        preview_layout.setContentsMargins(22, 20, 22, 20)
        preview_layout.setSpacing(8)

        preview_title = QLabel("VISTA PREVIA")
        preview_title.setObjectName("ticketSectionTitle")
        preview_layout.addWidget(preview_title)

        preview_hint = QLabel("La vista utiliza el formato seleccionado.")
        preview_hint.setObjectName("ticketHint")
        preview_layout.addWidget(preview_hint)

        self.preview = QTextBrowser()
        self.preview.setObjectName("ticketPreview")
        self.preview.setOpenExternalLinks(False)
        preview_layout.addWidget(self.preview, 1)

        body.addLayout(left, 1)
        body.addWidget(preview_card, 1)
        root.addLayout(body, 1)

        for widget in (self.width_combo, self.copies, self.footer):
            if hasattr(widget, "currentIndexChanged"):
                widget.currentIndexChanged.connect(self._refresh_preview)
            else:
                widget.textChanged.connect(self._refresh_preview)

        self.footer.textChanged.connect(self._refresh_preview)

    def _refresh_printers(self):
        current = self.printer_combo.currentText()
        self.printer_combo.clear()
        self.printer_combo.addItem("Seleccionar impresora…", "")
        for name in list_printers():
            self.printer_combo.addItem(name, name)
        index = self.printer_combo.findData(current)
        if index >= 0:
            self.printer_combo.setCurrentIndex(index)
        self._refresh_preview()

    def _load(self):
        self._refresh_printers()
        width = get_ticket_width()
        index = self.width_combo.findData(width)
        self.width_combo.setCurrentIndex(index if index >= 0 else 0)
        self.copies.setValue(get_ticket_copies())
        self.footer.setPlainText(get_ticket_footer())

    def _save(self):
        if not has_permission(self.user, "settings.tickets.edit"):
            from app.ui.components.glass_message_box import GlassMessageBox
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar o probar la configuración de tickets.")
            return

        set_ticket_width(self.width_combo.currentData())
        set_ticket_printer_name(self.printer_combo.currentData() or "")
        set_ticket_copies(self.copies.value())
        set_ticket_footer(self.footer.toPlainText())
        self._refresh_preview()

    def _refresh_preview(self, *args):
        width = 58.0 if self.width_combo.currentData() == "58" else 80.0
        ticket = TicketData(
            operation_id=0,
            operation_number="VENTA-20261001-000123",
            operation_type="VENTA",
            created_at="2026-10-01 15:42:00",
            closed_at="2026-10-01 15:42:00",
            client_name="Cliente de ejemplo",
            client_phone="899 000 0000",
            currency_code="MXN",
            subtotal=850.0,
            discount=0.0,
            total=850.0,
            payments=[
                {
                    "method": "EFECTIVO",
                    "currency": "MXN",
                    "received": 900.0,
                    "applied": 850.0,
                    "reference": "",
                }
            ],
            items=[
                TicketItem(
                    name="Producto de ejemplo",
                    quantity=1,
                    unit_price=850.0,
                    line_total=850.0,
                    sku="SKU-001",
                )
            ],
        )
        html = render_ticket_html(ticket, width, self.footer.toPlainText())
        self.preview.setHtml(html)

    def _test_print(self):
        if not has_permission(self.user, "settings.tickets.edit"):
            from app.ui.components.glass_message_box import GlassMessageBox
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar o probar la configuración de tickets.")
            return

        try:
            test_ticket = TicketData(
                operation_id=0,
                operation_number="PRUEBA-001",
                operation_type="VENTA",
                created_at="2026-10-01 15:42:00",
                closed_at="2026-10-01 15:42:00",
                client_name="Cliente de prueba",
                client_phone="",
                currency_code="MXN",
                subtotal=100.0,
                discount=0.0,
                total=100.0,
                payments=[{
                    "method": "EFECTIVO",
                    "currency": "MXN",
                    "received": 100.0,
                    "applied": 100.0,
                    "reference": "",
                }],
                items=[TicketItem(
                    name="Prueba de impresión",
                    quantity=1,
                    unit_price=100.0,
                    line_total=100.0,
                )],
            )
            print_ticket_data(
                test_ticket,
                printer_name=self.printer_combo.currentData() or "",
                width=self.width_combo.currentData(),
                copies=1,
            )
        except Exception as exc:
            from app.ui.components.glass_message_box import GlassMessageBox
            GlassMessageBox.warning(self, "Impresión", str(exc))

