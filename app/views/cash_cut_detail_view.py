from PySide6.QtCore import Qt
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from app.services.cash_cut_service import get_cash_cut
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_message_box import GlassMessageBox


class CashCutDetailDialog(QDialog):
    def __init__(self, cut_id, parent=None):
        super().__init__(parent)
        self.cut_id = cut_id
        self.cut = get_cash_cut(cut_id)
        if self.cut is None:
            raise ValueError("No se encontró el corte solicitado.")

        self.setWindowTitle(f"Corte #{cut_id}")
        self.setModal(True)
        self.resize(1040, 780)
        self.setMinimumSize(820, 650)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title = QLabel(f"Corte #{self.cut['id']}")
        title.setStyleSheet(
            "color:#292631;font-size:27px;font-weight:800;background:transparent;"
        )
        subtitle = QLabel(
            f"{self.cut['cut_type']} · "
            f"{self.cut['started_at'] or 'Inicio del sistema'} → "
            f"{self.cut['ended_at'] or 'Sin fecha'}"
        )
        subtitle.setStyleSheet(
            "color:#898391;font-size:12px;background:transparent;"
        )
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        status = QLabel("CORTE GUARDADO")
        status.setStyleSheet(
            "color:#39734A;background:#EAF5ED;border:1px solid #B9DEC3;"
            "border-radius:10px;padding:6px 10px;font-size:10px;font-weight:800;"
        )
        header.addWidget(status, 0, Qt.AlignmentFlag.AlignTop)
        root.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background:transparent; border:none; }")

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(2, 2, 2, 8)
        content_layout.setSpacing(12)

        self._add_kpis(content_layout)
        self._add_cash_section(content_layout)
        self._add_sales_section(content_layout)
        self._add_repair_section(content_layout)
        self._add_returns_section(content_layout)
        self._add_movements_section(content_layout)
        self._add_pending_section(content_layout)

        content_layout.addStretch(1)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        footer = QHBoxLayout()
        footer.setSpacing(10)

        close_button = GlassButton("Cerrar", variant=GlassButton.OUTLINE)
        close_button.setMinimumWidth(120)
        close_button.clicked.connect(self.accept)

        print_button = GlassButton("Imprimir corte", variant=GlassButton.PRIMARY)
        print_button.setMinimumWidth(145)
        print_button.clicked.connect(self._print_cut)

        footer.addWidget(close_button)
        footer.addStretch(1)
        footer.addWidget(print_button)
        root.addLayout(footer)

    def _add_kpis(self, parent_layout):
        sales = self.cut.get("sales_totals") or {}
        repair = self.cut.get("repair_totals") or {}
        normal = self.cut.get("normal_pos_totals") or {}

        result = round(
            float(repair.get("result", 0) or 0)
            + float(normal.get("result", 0) or 0),
            2,
        )
        cash = self.cut.get("cash") or {}
        difference = cash.get("difference")

        card = GlassCard(radius=18, shadow=True, tint="purple")
        layout = QHBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        sales_value = self._money_text(sales.get("sales_total", 0), "MXN")
        self._add_kpi(layout, "VENTAS", sales_value)
        self._add_kpi(
            layout,
            "RESULTADO",
            self._money_text(result, "MXN"),
        )
        self._add_kpi(
            layout,
            "EFECTIVO ESPERADO",
            self._money_text(
                cash.get("expected_cash", 0),
                cash.get("currency_code", "MXN"),
            ),
        )

        difference_text = (
            "SIN CONTEO"
            if difference is None
            else self._money_text(
                difference,
                cash.get("currency_code", "MXN"),
                signed=True,
            )
        )
        self._add_kpi(layout, "DIFERENCIA", difference_text)

        parent_layout.addWidget(card)

    def _add_cash_section(self, parent_layout):
        cash = self.cut.get("cash") or {}

        card = GlassCard(radius=18, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(layout, "DINERO EN CAJA")

        currency = cash.get("currency_code", "MXN")
        self._add_line(layout, "Fondo inicial", self._money_text(cash.get("opening_cash", 0), currency))
        self._add_line(layout, "Ventas en efectivo", self._money_text(cash.get("sales_cash_in", 0), currency))
        self._add_line(layout, "Entradas de efectivo", self._money_text(
            max(0, cash.get("cash_in", 0) - cash.get("sales_cash_in", 0)), currency
        ))
        self._add_line(layout, "Salidas de efectivo", "-" + self._money_text(
            max(0, cash.get("cash_out", 0) - cash.get("sales_cash_out", 0)), currency
        ))
        self._add_line(layout, "Cambios / salidas de ventas", "-" + self._money_text(
            cash.get("sales_cash_out", 0), currency
        ))

        separator = QLabel(" ")
        separator.setFixedHeight(2)
        layout.addWidget(separator)

        self._add_line(
            layout,
            "EFECTIVO ESPERADO",
            self._money_text(cash.get("expected_cash", 0), currency),
            bold_value=True,
        )
        self._add_line(
            layout,
            "EFECTIVO CONTADO",
            self._money_text(cash.get("counted_cash", 0), currency),
            bold_value=True,
        )

        difference = cash.get("difference")
        if difference is not None:
            label = "SOBRANTE" if difference > 0 else "FALTANTE" if difference < 0 else "CAJA CUADRADA"
            self._add_line(
                layout,
                label,
                self._money_text(difference, currency, signed=True),
                bold_value=True,
            )

        parent_layout.addWidget(card)

    def _add_sales_section(self, parent_layout):
        card = GlassCard(radius=18, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(layout, "VENTAS Y FORMAS DE PAGO")

        sales = self.cut.get("sales_totals") or {}
        self._add_line(
            layout,
            "Ventas de reparación",
            self._money_text(sales.get("repair_sales", 0), "MXN"),
        )
        self._add_line(
            layout,
            "Ventas POS Normal",
            self._money_text(sales.get("normal_sales", 0), "MXN"),
        )
        self._add_line(
            layout,
            "Ventas totales netas",
            self._money_text(sales.get("sales_total", 0), "MXN"),
            bold_value=True,
        )

        payment_rows = self.cut.get("sales_by_payment") or []
        if payment_rows:
            spacer = QLabel("POR FORMA DE PAGO")
            spacer.setStyleSheet(
                "color:#82778F;font-size:9px;font-weight:800;background:transparent;"
            )
            spacer.setContentsMargins(0, 8, 0, 2)
            layout.addWidget(spacer)
            for row in payment_rows:
                self._add_line(
                    layout,
                    row["payment_method"],
                    self._money_text(row["amount"], row["currency_code"]),
                    bold_value=True,
                )

        normal = self.cut.get("normal_pos_totals") or {}
        self._add_line(
            layout,
            "Costo de productos POS Normal",
            self._money_text(normal.get("cost", 0), "MXN"),
        )

        parent_layout.addWidget(card)

    def _add_repair_section(self, parent_layout):
        card = GlassCard(radius=18, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(layout, "REPARACIONES")

        totals = self.cut.get("repair_totals") or {}
        self._add_line(layout, "Venta de reparaciones", self._money_text(totals.get("sale", 0), "MXN"))
        self._add_line(layout, "Total mano de obra", self._money_text(totals.get("labor", 0), "MXN"))
        self._add_line(layout, "Piezas", self._money_text(totals.get("parts_cost", 0), "MXN"))
        self._add_line(layout, "Otros costos directos", self._money_text(totals.get("other_costs", 0), "MXN"))
        self._add_line(layout, "Costos directos", self._money_text(totals.get("direct_cost", 0), "MXN"))
        self._add_line(layout, "Resultado de reparaciones", self._money_text(totals.get("result", 0), "MXN"), bold_value=True)

        technical = self.cut.get("technical_summary") or []
        if not technical:
            empty = QLabel("No hay cierres técnicos incluidos en este corte.")
            empty.setStyleSheet(
                "color:#77707E;font-size:11px;background:transparent;"
            )
            layout.addWidget(empty)
        else:
            label = QLabel("DETALLE POR FOLIO")
            label.setStyleSheet(
                "color:#82778F;font-size:9px;font-weight:800;background:transparent;"
            )
            layout.addWidget(label)

            for item in technical:
                row = QHBoxLayout()
                folio = QLabel(item["folio"])
                folio.setStyleSheet(
                    "color:#332B3B;font-size:12px;font-weight:800;background:transparent;"
                )
                detail = QLabel(
                    "Venta {:,.2f} {} · Mano de obra {:,.2f} · "
                    "Piezas {:,.2f} · Otros {:,.2f} · Resultado {:,.2f}"
                    .format(
                        item["sale"],
                        item["currency_code"],
                        item["labor"],
                        item["parts_cost"],
                        item["other_costs"],
                        item["result"],
                    )
                )
                detail.setWordWrap(True)
                detail.setStyleSheet(
                    "color:#77707E;font-size:10px;background:transparent;"
                )
                row.addWidget(folio, 0)
                row.addWidget(detail, 1)
                layout.addLayout(row)

        parent_layout.addWidget(card)

    def _add_returns_section(self, parent_layout):
        rows = [
            item
            for item in (self.cut.get("movements") or [])
            if item["operation_type"].upper() in {"REVERSAL", "DEVOLUCION"}
        ]

        card = GlassCard(radius=18, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(layout, "DEVOLUCIONES Y REVERSOS")

        if not rows:
            label = QLabel("No hubo devoluciones ni reversos en este corte.")
            label.setStyleSheet(
                "color:#77707E;font-size:11px;background:transparent;"
            )
            layout.addWidget(label)
        else:
            for item in rows:
                signed = (
                    item["amount"]
                    if item["movement_type"].upper() == "INGRESO"
                    else -item["amount"]
                )
                reference = (
                    item["reference"]
                    or item["operation_number"]
                    or item["operation_type"]
                    or "Movimiento"
                )
                self._add_line(
                    layout,
                    "{} · {}".format(item["created_at"], reference),
                    self._money_text(
                        signed,
                        item["currency_code"],
                        signed=True,
                    ),
                    bold_value=True,
                )

        parent_layout.addWidget(card)


    def _add_movements_section(self, parent_layout):
        card = GlassCard(radius=18, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(layout, "MOVIMIENTOS DEL CORTE")

        movements = self.cut.get("movements") or []
        if not movements:
            empty = QLabel("No hubo movimientos monetarios.")
            empty.setStyleSheet(
                "color:#77707E;font-size:11px;background:transparent;"
            )
            layout.addWidget(empty)
        else:
            for item in movements:
                signed = item["amount"] if item["movement_type"].upper() == "INGRESO" else -item["amount"]
                method = item["payment_method"] or "Caja"
                reference = item["reference"] or item["operation_number"] or item["operation_type"] or "Movimiento"
                text = "{} · {} · {}".format(
                    item["created_at"],
                    item["movement_type"],
                    reference,
                )
                self._add_line(
                    layout,
                    text,
                    self._money_text(
                        signed,
                        item["currency_code"],
                        signed=True,
                    ) + " · " + method,
                )

        parent_layout.addWidget(card)

    def _add_pending_section(self, parent_layout):
        card = GlassCard(radius=18, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(layout, "POS TÉCNICO PENDIENTE")

        pending = self.cut.get("pending_technical") or []
        if not pending:
            label = QLabel("No quedaron POS Técnico pendientes en este corte.")
            label.setStyleSheet(
                "color:#39734A;font-size:11px;font-weight:700;background:transparent;"
            )
            layout.addWidget(label)
        else:
            for item in pending:
                self._add_line(
                    layout,
                    item["folio"],
                    self._money_text(item["price"], item["currency_code"]),
                    bold_value=True,
                )

        parent_layout.addWidget(card)

    @staticmethod
    def _add_kpi(layout, caption, value):
        box = QVBoxLayout()
        box.setSpacing(2)
        caption_label = QLabel(caption)
        caption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caption_label.setStyleSheet(
            "color:#81758C;font-size:9px;font-weight:700;background:transparent;"
        )
        value_label = QLabel(value)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        value_label.setStyleSheet(
            "color:#2A2233;font-size:19px;font-weight:850;background:transparent;"
        )
        box.addWidget(caption_label)
        box.addWidget(value_label)
        layout.addLayout(box, 1)

    @staticmethod
    def _add_section_title(layout, text):
        label = QLabel(text)
        label.setStyleSheet(
            "color:#82778F;font-size:10px;font-weight:800;background:transparent;"
        )
        layout.addWidget(label)

    @staticmethod
    def _add_line(layout, label_text, value_text, bold_value=False):
        row = QHBoxLayout()
        row.setContentsMargins(0, 3, 0, 3)

        label = QLabel(str(label_text))
        label.setWordWrap(True)
        label.setStyleSheet(
            "color:#77707E;font-size:11px;background:transparent;"
        )

        value = QLabel(str(value_text))
        value.setWordWrap(True)
        weight = "750" if bold_value else "650"
        value.setStyleSheet(
            f"color:#332B3B;font-size:12px;font-weight:{weight};"
            "background:transparent;"
        )
        value.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        row.addWidget(label, 1)
        row.addWidget(value, 1)
        layout.addLayout(row)

    @staticmethod
    def _money_text(amount, currency="MXN", signed=False):
        amount = float(amount or 0)
        if signed:
            return "{:+,.2f} {}".format(amount, currency)
        return "{:,.2f} {}".format(amount, currency)

    def _print_cut(self):
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setDocName(f"eShokFix - Corte #{self.cut['id']}")

        dialog = QPrintDialog(printer, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        document = QTextDocument()
        document.setHtml(self._build_print_html())
        document.print(printer)

        GlassMessageBox.information(
            self,
            "Corte impreso",
            f"El corte #{self.cut['id']} fue enviado a la impresora.",
        )

    def _build_print_html(self):
        sales = self.cut.get("sales_totals") or {}
        cash = self.cut.get("cash") or {}
        repair = self.cut.get("repair_totals") or {}
        normal = self.cut.get("normal_pos_totals") or {}

        result = float(repair.get("result", 0) or 0) + float(normal.get("result", 0) or 0)

        lines = [
            f"<h1>eShokFix · Corte #{self.cut['id']}</h1>",
            f"<p><b>Tipo:</b> {self.cut['cut_type']}</p>",
            f"<p><b>Inicio:</b> {self.cut['started_at'] or 'Inicio del sistema'}</p>",
            f"<p><b>Cierre:</b> {self.cut['ended_at'] or 'Sin fecha'}</p>",
            "<h2>Resumen</h2>",
            f"<p><b>Ventas totales:</b> {sales.get('sales_total', 0):,.2f} MXN</p>",
            f"<p><b>Resultado:</b> {result:,.2f} MXN</p>",
            "<h2>Dinero en caja</h2>",
            f"<p>Fondo inicial: {cash.get('opening_cash', 0):,.2f} {cash.get('currency_code', 'MXN')}</p>",
            f"<p>Ventas en efectivo: {cash.get('sales_cash_in', 0):,.2f} {cash.get('currency_code', 'MXN')}</p>",
            f"<p>Entradas: {cash.get('cash_in', 0) - cash.get('sales_cash_in', 0):,.2f} {cash.get('currency_code', 'MXN')}</p>",
            f"<p>Salidas: {cash.get('cash_out', 0) - cash.get('sales_cash_out', 0):,.2f} {cash.get('currency_code', 'MXN')}</p>",
            f"<p><b>Efectivo esperado: {cash.get('expected_cash', 0):,.2f} {cash.get('currency_code', 'MXN')}</b></p>",
            f"<p><b>Efectivo contado: {cash.get('counted_cash', 0):,.2f} {cash.get('currency_code', 'MXN')}</b></p>",
            f"<p><b>Diferencia: {cash.get('difference', 0):+,.2f} {cash.get('currency_code', 'MXN')}</b></p>",
            "<h2>Ventas por forma de pago</h2>",
        ]

        payment_rows = self.cut.get("sales_by_payment") or []
        if payment_rows:
            lines.append("<table width='100%' cellspacing='0' cellpadding='4'>")
            for row in payment_rows:
                lines.append(
                    f"<tr><td>{row['payment_method']}</td>"
                    f"<td align='right'>{row['amount']:,.2f} {row['currency_code']}</td></tr>"
                )
            lines.append("</table>")
        else:
            lines.append("<p>No hay ventas registradas.</p>")

        lines.extend([
            "<h2>Reparaciones</h2>",
            f"<p>Venta: {repair.get('sale', 0):,.2f} MXN</p>",
            f"<p>Mano de obra: {repair.get('labor', 0):,.2f} MXN</p>",
            f"<p>Piezas: {repair.get('parts_cost', 0):,.2f} MXN</p>",
            f"<p>Otros costos directos: {repair.get('other_costs', 0):,.2f} MXN</p>",
            f"<p>Resultado de reparaciones: {repair.get('result', 0):,.2f} MXN</p>",
            "<h2>POS Normal</h2>",
            f"<p>Ventas: {normal.get('sales', 0):,.2f} MXN</p>",
            f"<p>Costo de productos: {normal.get('cost', 0):,.2f} MXN</p>",
            f"<p>Resultado POS Normal: {normal.get('result', 0):,.2f} MXN</p>",
            "<h2>Devoluciones y reversos</h2>",
        ])
        
        returns = [
            item
            for item in (self.cut.get("movements") or [])
            if item["operation_type"].upper() in {"REVERSAL", "DEVOLUCION"}
        ]
        if returns:
            for item in returns:
                signed = item["amount"] if item["movement_type"].upper() == "INGRESO" else -item["amount"]
                reference = item["reference"] or item["operation_number"] or item["operation_type"] or "Movimiento"
                lines.append(
                    f"<p>{item['created_at']} · {reference} · "
                    f"{signed:+,.2f} {item['currency_code']}</p>"
                )
        else:
            lines.append("<p>No hubo devoluciones ni reversos.</p>")

        lines.append("<h2>Movimientos</h2>")
        ])

        for item in self.cut.get("movements") or []:
            signed = item["amount"] if item["movement_type"].upper() == "INGRESO" else -item["amount"]
            reference = item["reference"] or item["operation_number"] or item["operation_type"] or "Movimiento"
            lines.append(
                f"<p>{item['created_at']} · {item['movement_type']} · "
                f"{reference} · {signed:+,.2f} {item['currency_code']}</p>"
            )

        lines.append("<h2>POS Técnico pendiente</h2>")
        pending = self.cut.get("pending_technical") or []
        if pending:
            for item in pending:
                lines.append(
                    f"<p>{item['folio']} · {item['price']:,.2f} {item['currency_code']}</p>"
                )
        else:
            lines.append("<p>No quedaron POS Técnico pendientes.</p>")

        return "".join(lines)
