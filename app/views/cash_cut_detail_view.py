from PySide6.QtCore import Qt
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from app.services.cash_cut_service import get_cash_cut, get_cut_technical_summary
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
        self.resize(900, 720)
        self.setMinimumSize(760, 620)
        self.technical_summary = get_cut_technical_summary(cut_id)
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
            f"{self.cut['cut_type']} · {self.cut['ended_at'] or 'Sin fecha'}"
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
        scroll.setStyleSheet(
            "QScrollArea { background:transparent; border:none; }"
        )

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(2, 2, 2, 8)
        content_layout.setSpacing(12)

        info_card = GlassCard(radius=18, shadow=True, tint="soft")
        info = QVBoxLayout(info_card)
        info.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(info, "DATOS DEL CORTE")

        self._add_line(info, "Inicio", self.cut["started_at"] or "Inicio del sistema")
        self._add_line(info, "Cierre", self.cut["ended_at"] or "Sin fecha")
        self._add_line(info, "Registrado", self.cut["created_at"] or "Sin fecha")
        content_layout.addWidget(info_card)

        summary_card = GlassCard(radius=18, shadow=True, tint="purple")
        summary = QVBoxLayout(summary_card)
        summary.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(summary, "MOVIMIENTOS INCLUIDOS")

        rows = self.cut.get("summary") or []
        if not rows:
            empty = QLabel("No hubo movimientos monetarios en este corte.")
            empty.setStyleSheet(
                "color:#77707E;font-size:12px;background:transparent;"
            )
            summary.addWidget(empty)
        else:
            for row in rows:
                movement = row["movement_type"] or "Movimiento"
                method = row["payment_method"] or "Sin método"
                currency = row["currency_code"] or "MXN"
                amount = row["amount"]
                self._add_line(
                    summary,
                    f"{movement} · {method}",
                    f"{amount:,.2f} {currency}",
                    bold_value=True,
                )
        content_layout.addWidget(summary_card)

        technical_card = GlassCard(radius=18, shadow=True, tint="soft")
        technical = QVBoxLayout(technical_card)
        technical.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(technical, "RESULTADO DE REPARACIONES")

        if not self.technical_summary:
            empty = QLabel("No hay cierres técnicos incluidos en este corte.")
            empty.setStyleSheet("color:#77707E;font-size:12px;background:transparent;")
            technical.addWidget(empty)
        else:
            for item in self.technical_summary:
                self._add_line(
                    technical,
                    item["folio"],
                    f"Venta {item['sale']:,.2f} {item['currency_code']} · "
                    f"Mano de obra {item['labor']:,.2f} · "
                    f"Piezas {item['parts_cost']:,.2f} · "
                    f"Otros costos {item['other_costs']:,.2f} · "
                    f"Resultado {item['result']:,.2f}",
                    bold_value=True,
                )
        content_layout.addWidget(technical_card)

        pending_card = GlassCard(radius=18, shadow=True, tint="soft")
        pending = QVBoxLayout(pending_card)
        pending.setContentsMargins(18, 14, 18, 14)
        self._add_section_title(pending, "POS TÉCNICO PENDIENTE")

        pending_rows = self.cut.get("pending_technical") or []
        if not pending_rows:
            label = QLabel("No quedaron POS Técnico pendientes en este corte.")
            label.setStyleSheet(
                "color:#39734A;font-size:12px;font-weight:700;background:transparent;"
            )
            pending.addWidget(label)
        else:
            for item in pending_rows:
                self._add_line(
                    pending,
                    item["folio"],
                    f"{item['price']:,.2f} {item['currency_code']}",
                    bold_value=True,
                )
        content_layout.addWidget(pending_card)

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
        label.setStyleSheet(
            "color:#77707E;font-size:11px;background:transparent;"
        )

        value = QLabel(str(value_text))
        weight = "750" if bold_value else "650"
        value.setStyleSheet(
            f"color:#332B3B;font-size:12px;font-weight:{weight};"
            "background:transparent;"
        )
        value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        row.addWidget(label, 1)
        row.addWidget(value)
        layout.addLayout(row)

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
        lines = [
            f"<h1>Corte #{self.cut['id']}</h1>",
            f"<p><b>Tipo:</b> {self.cut['cut_type']}</p>",
            f"<p><b>Inicio:</b> {self.cut['started_at'] or 'Inicio del sistema'}</p>",
            f"<p><b>Cierre:</b> {self.cut['ended_at'] or 'Sin fecha'}</p>",
            "<h2>Movimientos incluidos</h2>",
        ]

        rows = self.cut.get("summary") or []
        if rows:
            lines.append("<table width='100%' cellspacing='0' cellpadding='5'>")
            for row in rows:
                movement = row["movement_type"] or "Movimiento"
                method = row["payment_method"] or "Sin método"
                currency = row["currency_code"] or "MXN"
                amount = row["amount"]
                lines.append(
                    f"<tr><td>{movement} · {method}</td>"
                    f"<td align='right'><b>{amount:,.2f} {currency}</b></td></tr>"
                )
            lines.append("</table>")
        else:
            lines.append("<p>No hubo movimientos monetarios.</p>")

        lines.append("<h2>Resultado de reparaciones</h2>")
        if self.technical_summary:
            lines.append("<table width='100%' cellspacing='0' cellpadding='5'>")
            for item in self.technical_summary:
                lines.append(
                    f"<tr><td><b>{item['folio']}</b></td>"
                    f"<td>Venta {item['sale']:,.2f} {item['currency_code']}</td>"
                    f"<td>Mano de obra {item['labor']:,.2f}</td>"
                    f"<td>Piezas {item['parts_cost']:,.2f}</td>"
                    f"<td>Otros {item['other_costs']:,.2f}</td>"
                    f"<td><b>Resultado {item['result']:,.2f}</b></td></tr>"
                )
            lines.append("</table>")
        else:
            lines.append("<p>No hay cierres técnicos incluidos.</p>")

        lines.append("<h2>POS Técnico pendiente</h2>")
        pending = self.cut.get("pending_technical") or []
        if pending:
            lines.append("<ul>")
            for item in pending:
                lines.append(
                    f"<li>{item['folio']} · "
                    f"{item['price']:,.2f} {item['currency_code']}</li>"
                )
            lines.append("</ul>")
        else:
            lines.append("<p>No quedaron POS Técnico pendientes.</p>")

        return "".join(lines)
