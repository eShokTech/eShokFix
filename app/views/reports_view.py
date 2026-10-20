import csv

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from app.services.permission_service import has_permission
from app.services.report_service import get_report_data, get_cash_movement_report
from app.services.inventory_service import get_inventory_items, get_inventory_movements
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_message_box import GlassMessageBox


class ReportsView(QWidget):
    back_requested = Signal()

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or {}
        self.data = {}
        self.inventory_items = []
        self.inventory_movements = []
        self.cash_movements = []
        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(12)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("Reportes")
        title.setStyleSheet("color:#292631;font-size:27px;font-weight:750;background:transparent;")
        subtitle = QLabel("Consulta el comportamiento registrado por eShokFix sin alterar las operaciones históricas.")
        subtitle.setStyleSheet("color:#898391;font-size:12px;background:transparent;")
        subtitle.setWordWrap(True)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        back_button = GlassButton("← Atrás", variant=GlassButton.SECONDARY)
        back_button.setMinimumHeight(38)
        back_button.setMinimumWidth(94)
        back_button.clicked.connect(self._back_to_pos)
        header.addWidget(back_button, 0, Qt.AlignmentFlag.AlignVCenter)
        header.addLayout(title_box, 1)

        self.type_combo = QComboBox()
        self.type_combo.addItem("Todas las operaciones", "")
        self.type_combo.addItem("Ventas de productos", "VENTA")
        self.type_combo.addItem("Reparaciones", "REPARACION")
        self.type_combo.setMinimumWidth(180)

        self.from_combo = QComboBox()
        self.to_combo = QComboBox()
        self._fill_dates()

        refresh = GlassButton("Actualizar", variant=GlassButton.SECONDARY)
        refresh.clicked.connect(self.refresh_data)
        export = GlassButton("Exportar CSV", variant=GlassButton.SECONDARY)
        export.clicked.connect(self.export_current_csv)
        export.setEnabled(has_permission(self.user, "reports.export"))
        header.addWidget(self.type_combo)
        header.addWidget(self.from_combo)
        header.addWidget(self.to_combo)
        header.addWidget(refresh)
        header.addWidget(export)
        root.addLayout(header)

        self.metrics_card = GlassCard(radius=20, shadow=True, tint="soft")
        self.metrics_layout = QHBoxLayout(self.metrics_card)
        self.metrics_layout.setContentsMargins(18, 14, 18, 14)
        self.metrics_layout.setSpacing(22)
        root.addWidget(self.metrics_card)

        self.tabs = QTabWidget()
        self.tables = {}
        for key, title, headers in (
            ("sales_by_type", "Ventas", ["Tipo", "Operaciones", "Total"]),
            ("payments", "Pagos", ["Método", "Moneda", "Pagos", "Recibido", "Aplicado"]),
            ("repairs", "Reparaciones", ["Folio", "Fecha", "Cliente", "Técnico", "Venta", "Costo", "Resultado"]),
            ("technicians", "Técnicos", ["Técnico", "Reparaciones", "Costo directo", "Resultado"]),
            ("clients", "Clientes", ["Cliente", "Operaciones", "Ventas", "Última operación"]),
            ("products", "Productos", ["SKU", "Producto", "Cantidad", "Ventas"]),
            ("cuts", "Cortes", ["ID", "Tipo", "Fecha", "Usuario", "Movimientos"]),
            ("inventory", "Inventario", ["SKU", "Producto", "Categoría", "Existencia", "Mínimo", "Costo unitario", "Valor en stock", "Estado"]),
            ("inventory_movements", "Movimientos", ["Fecha", "SKU", "Producto", "Movimiento", "Cantidad", "Antes", "Después", "Referencia", "Folio reparación"]),
            ("cash_movements", "Caja", ["Fecha", "Tipo", "Método", "Moneda", "Monto", "Referencia", "Folio", "Operación"]),
        ):
            table = QTableWidget(0, len(headers))
            table.setHorizontalHeaderLabels(headers)
            table.verticalHeader().setVisible(False)
            table.setAlternatingRowColors(True)
            table.setStyleSheet("""
                QTableWidget {
                    background:rgba(255,255,255,170);
                    alternate-background-color:rgba(246,241,251,180);
                    color:#342B3D;
                    border:1px solid rgba(218,205,233,190);
                    border-radius:12px;
                    gridline-color:rgba(221,211,235,150);
                    selection-background-color:#E5D5F6;
                    selection-color:#30263A;
                }
                QHeaderView::section {
                    background:rgba(237,228,247,230);
                    color:#6C4AB6;
                    border:none;
                    border-bottom:1px solid rgba(208,190,229,220);
                    padding:9px 7px;
                    font-size:11px;
                    font-weight:800;
                }
                QTableWidget::item { padding:5px; border:none; }
                QTableWidget::item:selected { background:#E5D5F6; color:#30263A; border:1px solid #C6A8E8; }
                QTableWidget::item:focus { outline:none; border:none; }
            """)
            table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
            table.horizontalHeader().setStretchLastSection(True)
            self.tables[key] = table
            self.tabs.addTab(table, title)

        self.tabs.currentChanged.connect(self._refresh_metrics)
        root.addWidget(self.tabs, 1)

    def _back_to_pos(self):
        """Regresa al POS desde los reportes abiertos dentro de POS."""
        window = self.window()
        if hasattr(window, "change_page"):
            window.change_page(4)

    def _fill_dates(self):
        self.from_combo.addItem("Desde: todo", "")
        self.to_combo.addItem("Hasta: todo", "")
        self.from_combo.setMinimumWidth(130)
        self.to_combo.setMinimumWidth(130)
        self.from_combo.setEditable(True)
        self.to_combo.setEditable(True)
        self.from_combo.setPlaceholderText("AAAA-MM-DD")
        self.to_combo.setPlaceholderText("AAAA-MM-DD")

    def _date_value(self, combo):
        value = combo.currentText().strip()
        if value.startswith("Desde: "):
            return ""
        if value.startswith("Hasta: "):
            return ""
        return value

    def refresh_data(self):
        try:
            self.data = get_report_data(
                self._date_value(self.from_combo),
                self._date_value(self.to_combo),
                self.type_combo.currentData() or None,
            )
            self.inventory_items = get_inventory_items(active_only=False)
            self.inventory_movements = get_inventory_movements(limit=1000)
            self.cash_movements = get_cash_movement_report(self._date_value(self.from_combo), self._date_value(self.to_combo), limit=1000)
        except Exception as exc:
            GlassMessageBox.critical(self, "No se pudieron cargar los reportes", str(exc))
            return

        self._refresh_metrics()
        self._fill_tables()

    def _refresh_metrics(self):
        while self.metrics_layout.count():
            item = self.metrics_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        active_tab = self.tabs.tabText(self.tabs.currentIndex()) if hasattr(self, "tabs") else ""
        if active_tab == "Inventario":
            total_value = sum(item.stock * item.unit_cost for item in self.inventory_items)
            low_count = sum(1 for item in self.inventory_items if item.active and item.minimum_stock > 0 and item.stock <= item.minimum_stock)
            metrics = (
                ("ARTÍCULOS", len(self.inventory_items)),
                ("STOCK BAJO", low_count),
                ("UNIDADES", "{:,.3f}".format(sum(item.stock for item in self.inventory_items)).rstrip("0").rstrip(".")),
                ("VALOR EN STOCK", "$ {:,.2f}".format(total_value)),
            )
        elif active_tab == "Caja":
            cash_in = sum(m["amount"] for m in self.cash_movements if m["movement_type"].upper() == "INGRESO")
            cash_out = sum(m["amount"] for m in self.cash_movements if m["movement_type"].upper() == "SALIDA")
            other_count = sum(1 for m in self.cash_movements if m["movement_type"].upper() not in {"INGRESO", "SALIDA"})
            metrics = (
                ("MOVIMIENTOS", len(self.cash_movements)),
                ("INGRESOS MANUALES", "$ {:,.2f}".format(cash_in)),
                ("SALIDAS MANUALES", "$ {:,.2f}".format(cash_out)),
                ("PAGOS / OTROS", other_count),
            )
        elif active_tab == "Movimientos":
            metrics = (
                ("MOVIMIENTOS", len(self.inventory_movements)),
                ("ENTRADAS", sum(1 for m in self.inventory_movements if m["movement_type"] == "ENTRADA")),
                ("SALIDAS", sum(1 for m in self.inventory_movements if m["movement_type"] == "SALIDA")),
                ("AJUSTES / OTROS", sum(1 for m in self.inventory_movements if m["movement_type"] not in {"ENTRADA", "SALIDA"})),
            )
        else:
            summary = self.data.get("summary", {})
            metrics = (
                ("OPERACIONES", summary.get("operations", 0)),
                ("VENTAS", "$ {:,.2f}".format(summary.get("sales", 0))),
                ("DESCUENTOS", "$ {:,.2f}".format(summary.get("discount", 0))),
                ("CLIENTES", summary.get("clients", 0)),
            )
        for caption, value in metrics:
            box = QVBoxLayout()
            label = QLabel(caption)
            label.setStyleSheet("color:#82778F;font-size:10px;font-weight:800;background:transparent;")
            number = QLabel(str(value))
            number.setStyleSheet("color:#5E437F;font-size:22px;font-weight:900;background:transparent;")
            box.addWidget(label)
            box.addWidget(number)
            self.metrics_layout.addLayout(box, 1)

    def _fill_tables(self):
        rows = {
            "sales_by_type": [
                (x["operation_type"], x["operations"], "$ {:,.2f}".format(x["sales"]))
                for x in self.data["sales_by_type"]
            ],
            "payments": [
                (x["payment_method"], x["currency_code"], x["payments"],
                 "$ {:,.2f}".format(x["received"]), "$ {:,.2f}".format(x["applied"]))
                for x in self.data["payments"]
            ],
            "repairs": [
                (x["operation_number"], x["closed_at"], x["client_name"], x["technician"],
                 "$ {:,.2f}".format(x["sale"]), "$ {:,.2f}".format(x["direct_cost"]),
                 "$ {:,.2f}".format(x["result"]))
                for x in self.data["repairs"]
            ],
            "technicians": [
                (x["technician"], x["repairs"], "$ {:,.2f}".format(x["direct_cost"]),
                 "$ {:,.2f}".format(x["result"]))
                for x in self.data["technicians"]
            ],
            "clients": [
                (x["client_name"], x["operations"], "$ {:,.2f}".format(x["sales"]), x["last_operation"])
                for x in self.data["clients"]
            ],
            "products": [
                (x["sku"], x["product_name"], "{:g}".format(x["quantity"]),
                 "$ {:,.2f}".format(x["sales"]))
                for x in self.data["products"]
            ],
            "cuts": [
                (x["id"], x["cut_type"], x["ended_at"], x["created_by"] or "Sistema", x["movements"])
                for x in self.data["cuts"]
            ],
            "inventory": [
                (item.sku or "—", item.name, item.category or "GENERAL",
                 "{:g}".format(item.stock), "{:g}".format(item.minimum_stock),
                 "$ {:,.2f}".format(item.unit_cost),
                 "$ {:,.2f}".format(item.stock * item.unit_cost),
                 "Activo" if item.active else "Inactivo")
                for item in self.inventory_items
            ],
            "inventory_movements": [
                (m["created_at"].replace("T", " "), m["sku"] or "—", m["name"],
                 m["movement_type"], "{:g}".format(m["quantity"]),
                 "{:g}".format(m["stock_before"]), "{:g}".format(m["stock_after"]),
                 m["reference"] or "—", m["service_order_id"] or "—")
                for m in self.inventory_movements
            ],
            "cash_movements": [
                (m["created_at"].replace("T", " "), m["movement_type"], m["payment_method"],
                 m["currency_code"], "$ {:,.2f}".format(m["amount"]), m["reference"] or "—",
                 m["operation_number"] or "—", m["operation_type"] or "Manual")
                for m in self.cash_movements
            ],
        }

        for key, table in self.tables.items():
            values = rows[key]
            table.setRowCount(len(values))
            for r, values_row in enumerate(values):
                for c, value in enumerate(values_row):
                    table.setItem(r, c, QTableWidgetItem(str(value)))

    def export_current_csv(self):
        if not has_permission(self.user, "reports.export"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para exportar reportes.")
            return

        table = self.tabs.currentWidget()
        if table is None:
            GlassMessageBox.information(self, "Reportes", "No hay una tabla seleccionada para exportar.")
            return
        tab_name = self.tabs.tabText(self.tabs.currentIndex()).strip().lower().replace(" ", "_")
        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar reporte", f"eshokfix_{tab_name}.csv", "CSV (*.csv)"
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle)
                writer.writerow([
                    table.horizontalHeaderItem(column).text()
                    if table.horizontalHeaderItem(column) else f"Columna {column + 1}"
                    for column in range(table.columnCount())
                ])
                for row in range(table.rowCount()):
                    writer.writerow([
                        table.item(row, column).text()
                        if table.item(row, column) else ""
                        for column in range(table.columnCount())
                    ])
        except OSError as exc:
            GlassMessageBox.critical(self, "Reportes", str(exc))
            return
        GlassMessageBox.information(
            self, "Reportes", f"Se exportó el reporte «{self.tabs.tabText(self.tabs.currentIndex())}» correctamente."
        )

    def export_summary_csv(self):
        if not has_permission(self.user, "reports.export"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para exportar reportes.")
            return

        summary = self.data.get("summary")
        if not summary:
            GlassMessageBox.information(self, "Reportes", "No hay información para exportar.")
            return

        path, _ = QFileDialog.getSaveFileName(
            self, "Exportar resumen", "eshokfix_reporte.csv", "CSV (*.csv)"
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle)
                writer.writerow(["Indicador", "Valor"])
                writer.writerow(["Operaciones", summary["operations"]])
                writer.writerow(["Subtotal", summary["subtotal"]])
                writer.writerow(["Descuentos", summary["discount"]])
                writer.writerow(["Ventas", summary["sales"]])
                writer.writerow(["Clientes", summary["clients"]])
                writer.writerow([])
                writer.writerow(["Tipo", "Operaciones", "Ventas"])
                for row in self.data["sales_by_type"]:
                    writer.writerow([row["operation_type"], row["operations"], row["sales"]])
        except OSError as exc:
            GlassMessageBox.critical(self, "Reportes", str(exc))
            return

        GlassMessageBox.information(self, "Reportes", "El reporte se exportó correctamente.")
