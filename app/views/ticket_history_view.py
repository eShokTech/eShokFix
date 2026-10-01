from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from app.services.ticket_history_service import search_ticket_history
from app.services.ticket_service import print_ticket
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


class TicketHistoryDialog(GlassDialog):
    """Historial de tickets comerciales cerrados y reimpresión bajo configuración vigente."""

    def __init__(self, parent=None):
        super().__init__(parent, "Historial de tickets")
        self.resize(980, 650)
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(10)

        title = QLabel("Historial de tickets")
        title.setStyleSheet("color:#292532;font-size:24px;font-weight:800;")
        root.addWidget(title)

        subtitle = QLabel(
            "Consulta operaciones cerradas. La reimpresión usa el formato e impresora configurados actualmente."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#82778F;font-size:12px;")
        root.addWidget(subtitle)

        filters = GlassCard(radius=18, shadow=False, tint="clear")
        fl = QHBoxLayout(filters)
        fl.setContentsMargins(12, 10, 12, 10)
        fl.setSpacing(8)

        self.type_combo = QComboBox()
        self.type_combo.addItem("Todos", "")
        self.type_combo.addItem("Reparaciones", "REPARACION")
        self.type_combo.addItem("Ventas", "VENTA")
        self.type_combo.currentIndexChanged.connect(self.refresh)
        fl.addWidget(self.type_combo, 1)

        self.date = QDateEdit()
        self.date.setCalendarPopup(True)
        self.date.setDisplayFormat("dd/MM/yyyy")
        self.date.setSpecialValueText("Sin fecha exacta")
        self.date.setDate(self.date.minimumDate())
        fl.addWidget(self.date, 1)

        date_btn = GlassButton("Aplicar fecha", variant=GlassButton.SECONDARY)
        date_btn.clicked.connect(self.refresh)
        fl.addWidget(date_btn)

        self.month = QComboBox()
        self.month.addItem("Cualquier mes", 0)
        for number, name in enumerate(
            ("Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
             "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"),
            1,
        ):
            self.month.addItem(name, number)
        self.month.currentIndexChanged.connect(self.refresh)
        fl.addWidget(self.month, 1)

        self.year = QComboBox()
        self.year.addItem("Cualquier año", 0)
        for value in range(2020, 2037):
            self.year.addItem(str(value), value)
        self.year.currentIndexChanged.connect(self.refresh)
        fl.addWidget(self.year, 1)

        self.folio = QLineEdit()
        self.folio.setPlaceholderText("Folio")
        self.folio.returnPressed.connect(self.refresh)
        fl.addWidget(self.folio, 1)

        self.client = QLineEdit()
        self.client.setPlaceholderText("Cliente / teléfono")
        self.client.returnPressed.connect(self.refresh)
        fl.addWidget(self.client, 1)

        root.addWidget(filters)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ("Fecha", "Tipo", "Folio", "Cliente", "Moneda", "Total", "ID")
        )
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(lambda _index: self.reprint_selected())
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(0, self.table.horizontalHeader().ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, self.table.horizontalHeader().ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, self.table.horizontalHeader().ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, self.table.horizontalHeader().ResizeMode.Stretch)
        root.addWidget(self.table, 1)

        footer = QHBoxLayout()
        hint = QLabel("Doble clic sobre una operación para reimprimir.")
        hint.setStyleSheet("color:#887C94;font-size:11px;")
        footer.addWidget(hint)
        footer.addStretch()

        refresh = GlassButton("Actualizar", variant=GlassButton.SECONDARY)
        refresh.clicked.connect(self.refresh)
        footer.addWidget(refresh)

        reprint = GlassButton("Reimprimir", variant=GlassButton.PRIMARY)
        reprint.clicked.connect(self.reprint_selected)
        footer.addWidget(reprint)

        close = GlassButton("Cerrar", variant=GlassButton.GHOST)
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        root.addLayout(footer)

    def _exact_date(self):
        if self.date.date() == self.date.minimumDate():
            return ""
        return self.date.date().toString("yyyy-MM-dd")

    def refresh(self):
        try:
            rows = search_ticket_history(
                operation_type=self.type_combo.currentData() or "",
                exact_date=self._exact_date(),
                month=self.month.currentData() or None,
                year=self.year.currentData() or None,
                folio=self.folio.text(),
                client=self.client.text(),
            )
        except Exception as exc:
            GlassMessageBox.critical(self, "No se pudo consultar el historial", str(exc))
            return

        self.table.setRowCount(0)
        for data in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            folio = data["service_folio"] if data["operation_type"] == "REPARACION" and data["service_folio"] else data["operation_number"]
            values = (
                (data["closed_at"] or data["created_at"]).replace("T", " "),
                "Reparación" if data["operation_type"] == "REPARACION" else "Venta",
                folio,
                data["client_name"] or "Cliente ocasional",
                data["currency_code"],
                f"$ {data['total']:,.2f}",
                str(data["id"]),
            )
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col == 6:
                    item.setData(Qt.ItemDataRole.UserRole, data["id"])
                self.table.setItem(row, col, item)

    def reprint_selected(self):
        row = self.table.currentRow()
        if row < 0:
            GlassMessageBox.warning(self, "Selecciona un ticket", "Selecciona una operación cerrada para reimprimir.")
            return
        operation_id = self.table.item(row, 6).data(Qt.ItemDataRole.UserRole)
        try:
            print_ticket(int(operation_id))
        except Exception as exc:
            GlassMessageBox.critical(self, "No se pudo imprimir", str(exc))
