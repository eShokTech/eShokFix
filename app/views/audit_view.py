import csv
import json

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.services.permission_service import has_permission
from app.services.audit_service import get_events
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


class AuditDetailDialog(GlassDialog):
    def __init__(self, event, parent=None):
        super().__init__(parent, "Detalle de auditoría")
        self.setWindowTitle("Detalle de auditoría")
        self.resize(760, 620)
        self.setMinimumSize(650, 520)

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 18)
        root.setSpacing(10)

        title = QLabel("EVENTO DE AUDITORÍA")
        title.setStyleSheet("color:#2A2233;font-size:15px;font-weight:800;")
        root.addWidget(title)

        card = GlassCard(radius=20, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(7)

        values = [
            ("Fecha / hora", event["created_at"]),
            ("Usuario", str(event["user_id"] or "Sistema")),
            ("Módulo", event["module"]),
            ("Entidad", "{} {}".format(
                event["entity_type"],
                event["entity_id"] or "",
            ).strip()),
            ("Acción", event["action"]),
            ("Referencia", event["reference"] or "—"),
            ("Motivo", event["reason"] or "—"),
        ]
        for caption, value in values:
            row = QHBoxLayout()
            label = QLabel(caption)
            label.setStyleSheet("color:#82778F;font-size:11px;font-weight:700;")
            value_label = QLabel(value)
            value_label.setWordWrap(True)
            value_label.setStyleSheet("color:#2A2233;font-size:12px;font-weight:700;")
            row.addWidget(label, 1)
            row.addWidget(value_label, 3)
            layout.addLayout(row)

        root.addWidget(card)

        for title_text, payload in (
            ("VALOR ANTERIOR", event["old_value"]),
            ("VALOR NUEVO", event["new_value"]),
        ):
            section = GlassCard(radius=18, shadow=False, tint="clear")
            section_layout = QVBoxLayout(section)
            section_layout.setContentsMargins(14, 12, 14, 12)
            caption = QLabel(title_text)
            caption.setStyleSheet("color:#82778F;font-size:10px;font-weight:800;")
            text = QLabel(self._format_payload(payload))
            text.setWordWrap(True)
            text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            text.setStyleSheet("color:#40384A;font-size:11px;")
            section_layout.addWidget(caption)
            section_layout.addWidget(text)
            root.addWidget(section)

        close = GlassButton("Cerrar", variant=GlassButton.SECONDARY)
        close.clicked.connect(self.accept)
        root.addWidget(close, alignment=Qt.AlignmentFlag.AlignRight)

    @staticmethod
    def _format_payload(payload):
        if not payload:
            return "Sin datos."
        try:
            return json.dumps(
                json.loads(payload),
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
        except (TypeError, ValueError, json.JSONDecodeError):
            return str(payload)


class AuditView(QWidget):
    back_requested = Signal()

    def __init__(self, user=None, parent=None):
        super().__init__(parent)
        self.user = user or {}
        self.events = []
        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        self.setStyleSheet("""
            QLabel#pageTitle { color:#292631; font-size:26px; font-weight:700; }
            QLabel#pageSubtitle { color:#898391; font-size:13px; }
            QLabel#sectionTitle { color:#5F5869; font-size:12px; font-weight:800; }
            QLineEdit, QComboBox, QDateEdit {
                background:rgba(255,255,255,215);
                color:#2A2233;
                border:1px solid rgba(220,207,234,225);
                border-radius:10px;
                padding:6px 9px;
                min-height:34px;
            }
            QTableWidget {
                background:rgba(255,255,255,180);
                color:#2A2233;
                border:none;
                gridline-color:#ECE7F1;
                selection-background-color:#EAE0F7;
            }
            QHeaderView::section {
                background:#F5F0FA;
                color:#5F5869;
                border:none;
                padding:7px;
                font-size:11px;
                font-weight:800;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(10)

        header = QHBoxLayout()
        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)

        title_box = QVBoxLayout()
        title = QLabel("Auditoría")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Consulta administrativa de acciones que afectan dinero, inventario, garantías, configuración e historial."
        )
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)
        root.addLayout(header)

        if str(self.user.get("role") or "").upper() != "ADMIN":
            denied = GlassCard(radius=24, shadow=True, tint="soft")
            denied_layout = QVBoxLayout(denied)
            denied_layout.addWidget(QLabel(
                "Esta bitácora está disponible únicamente para administradores."
            ))
            root.addWidget(denied, 1)
            return

        filters = GlassCard(radius=20, shadow=True, tint="soft")
        fl = QHBoxLayout(filters)
        fl.setContentsMargins(14, 12, 14, 12)

        self.module_combo = QComboBox()
        self.module_combo.addItem("Todos los módulos", "")
        self.module_combo.addItems([
            "CAJA", "GARANTIAS", "INVENTARIO", "POS_TECNICO",
            "POS_NORMAL", "CONFIGURACION", "USUARIOS", "SERVICIOS",
        ])

        self.action_input = QLineEdit()
        self.action_input.setPlaceholderText("Acción")
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("ID usuario")
        self.reference_input = QLineEdit()
        self.reference_input.setPlaceholderText("Referencia")
        self.entity_input = QLineEdit()
        self.entity_input.setPlaceholderText("Entidad")
        self.date_from_input = QLineEdit()
        self.date_from_input.setPlaceholderText("Desde AAAA-MM-DD")
        self.date_to_input = QLineEdit()
        self.date_to_input.setPlaceholderText("Hasta AAAA-MM-DD")

        self.refresh_button = GlassButton("Actualizar", variant=GlassButton.SECONDARY)
        self.refresh_button.clicked.connect(self.refresh_data)
        self.export_button = GlassButton("Exportar CSV", variant=GlassButton.SECONDARY)
        self.export_button.clicked.connect(self.export_csv)

        for widget in (
            self.module_combo,
            self.action_input,
            self.user_input,
            self.reference_input,
            self.entity_input,
            self.date_from_input,
            self.date_to_input,
        ):
            fl.addWidget(widget, 1)
        fl.addWidget(self.refresh_button)
        fl.addWidget(self.export_button)
        root.addWidget(filters)

        card = GlassCard(radius=24, shadow=True, tint="clear")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 12, 12, 12)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "Fecha", "Módulo", "Acción", "Entidad", "Usuario", "Referencia", "Motivo",
        ])
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.cellDoubleClicked.connect(self.open_detail)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)

        root.addWidget(card, 1)

    def refresh_data(self):
        if not has_permission(self.user, "audit.view"):
            self.events = []
            if hasattr(self, "table"):
                self.table.setRowCount(0)
            return

        if not hasattr(self, "table"):
            return

        user_id = self.user_input.text().strip() if hasattr(self, "user_input") else ""
        try:
            user_id = int(user_id) if user_id else None
        except ValueError:
            user_id = None

        self.events = get_events(
            module=self.module_combo.currentData() or None,
            user_id=user_id,
            action=self.action_input.text().strip() or None,
            entity_type=self.entity_input.text().strip() or None,
            reference=self.reference_input.text().strip() or None,
            date_from=self.date_from_input.text().strip() or None,
            date_to=self.date_to_input.text().strip() or None,
        )

        self.table.setRowCount(len(self.events))
        for row_index, event in enumerate(self.events):
            values = [
                event["created_at"],
                event["module"],
                event["action"],
                "{} {}".format(event["entity_type"], event["entity_id"] or "").strip(),
                str(event["user_id"] or "Sistema"),
                event["reference"] or "—",
                event["reason"] or "—",
            ]
            for column, value in enumerate(values):
                self.table.setItem(row_index, column, QTableWidgetItem(value))

    def open_detail(self, row, _column):
        if not has_permission(self.user, "audit.view"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para consultar o exportar la auditoría.")
            return

        if row < 0 or row >= len(self.events):
            return
        AuditDetailDialog(self.events[row], self).exec()


    def export_csv(self):
        if not has_permission(self.user, "audit.view"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para consultar o exportar la auditoría.")
            return

        if not self.events:
            GlassMessageBox.information(
                self,
                "Auditoría",
                "No hay eventos para exportar con los filtros actuales.",
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar auditoría",
            "eshokfix_auditoria.csv",
            "CSV (*.csv)",
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.writer(handle)
                writer.writerow([
                    "ID", "Fecha", "Usuario", "Módulo", "Entidad",
                    "ID entidad", "Acción", "Referencia", "Motivo",
                    "Valor anterior", "Valor nuevo",
                ])
                for event in self.events:
                    writer.writerow([
                        event["id"],
                        event["created_at"],
                        event["user_id"] or "Sistema",
                        event["module"],
                        event["entity_type"],
                        event["entity_id"] or "",
                        event["action"],
                        event["reference"],
                        event["reason"],
                        event["old_value"] or "",
                        event["new_value"] or "",
                    ])
        except OSError as exc:
            GlassMessageBox.critical(
                self,
                "Auditoría",
                "No se pudo exportar la bitácora.\\n\\n{}".format(exc),
            )
            return

        GlassMessageBox.information(
            self,
            "Auditoría",
            "La bitácora se exportó correctamente.",
        )
