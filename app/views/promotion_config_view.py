from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.promotion import Promotion
from app.services.promotion_service import (
    BENEFIT_FIXED,
    BENEFIT_PERCENTAGE,
    create_promotion,
    list_promotions,
    update_promotion,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_input import GlassInput
from app.ui.components.glass_message_box import GlassMessageBox


class PromotionConfigView(QWidget):
    back_requested = Signal()

    def __init__(self, user=None, parent=None):
        super().__init__(parent)
        self.user = user or {}
        self.selected_id = None
        self._build_ui()
        self.load_promotions()

    def _build_ui(self):
        self.setStyleSheet("""
            QLabel#pageTitle { color: #292631; font-size: 26px; font-weight: 800; }
            QLabel#pageSubtitle, QLabel#muted { color: #898391; font-size: 13px; }
            QLabel#sectionTitle { color: #5f5869; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
            QTableWidget {
                background: rgba(255,255,255,165);
                border: none;
                color: #4F4A58;
                outline: none;
            }
            QTableWidget::item { padding: 9px 7px; border-bottom: 1px solid rgba(220,214,230,90); }
            QTableWidget::item:selected { background: rgba(139,88,199,38); color: #292631; }
            QHeaderView::section {
                background: rgba(250,248,253,210);
                color: #6A6572;
                border: none;
                padding: 9px 7px;
                font-size: 12px;
                font-weight: 700;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)

        title_box = QVBoxLayout()
        title = QLabel("Promociones")
        title.setObjectName("pageTitle")
        subtitle = QLabel(
            "Administra beneficios y las condiciones que determinan su elegibilidad."
        )
        subtitle.setObjectName("pageSubtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        new_button = GlassButton("+ Nueva promoción", variant=GlassButton.PRIMARY)
        new_button.setMinimumWidth(170)
        new_button.setMinimumHeight(44)
        new_button.clicked.connect(self.clear_form)
        header.addWidget(new_button)
        root.addLayout(header)

        table_card = GlassCard(radius=22, shadow=True)
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(16, 14, 16, 14)
        table_layout.setSpacing(8)

        section = QLabel("PROMOCIONES CONFIGURADAS")
        section.setObjectName("sectionTitle")
        table_layout.addWidget(section)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Nombre", "Beneficio", "Compra mínima", "Vigencia", "Estado"]
        )
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.itemSelectionChanged.connect(self.load_selected)
        table_layout.addWidget(self.table, 1)
        root.addWidget(table_card, 1)

        form_card = GlassCard(radius=22, shadow=True)
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(22, 20, 22, 20)
        form_layout.setSpacing(10)

        form_title = QLabel("Regla de promoción")
        form_title.setObjectName("sectionTitle")
        form_layout.addWidget(form_title)

        form = QFormLayout()
        form.setSpacing(10)

        self.name = GlassInput()
        self.name.setPlaceholderText("Ej. Cliente frecuente 10%")
        self.description = GlassInput()
        self.description.setPlaceholderText("Descripción visible para el taller")

        self.benefit_type = QComboBox()
        self.benefit_type.addItem("Porcentaje", BENEFIT_PERCENTAGE)
        self.benefit_type.addItem("Importe fijo", BENEFIT_FIXED)

        self.benefit_value = QDoubleSpinBox()
        self.benefit_value.setRange(0, 1000000)
        self.benefit_value.setDecimals(2)
        self.benefit_value.setSingleStep(1)

        self.min_purchase = QDoubleSpinBox()
        self.min_purchase.setRange(0, 1000000)
        self.min_purchase.setDecimals(2)

        self.min_operations = QSpinBox()
        self.min_operations.setRange(0, 1000000)

        self.min_spend = QDoubleSpinBox()
        self.min_spend.setRange(0, 1000000)
        self.min_spend.setDecimals(2)

        self.max_uses = QSpinBox()
        self.max_uses.setRange(0, 1000000)
        self.max_uses.setSpecialValueText("Sin límite")

        self.valid_from = QLineEdit()
        self.valid_from.setPlaceholderText("AAAA-MM-DD · opcional")
        self.valid_until = QLineEdit()
        self.valid_until.setPlaceholderText("AAAA-MM-DD · opcional")

        form.addRow("Nombre *", self.name)
        form.addRow("Descripción", self.description)
        form.addRow("Beneficio", self.benefit_type)
        form.addRow("Valor", self.benefit_value)
        form.addRow("Compra mínima", self.min_purchase)
        form.addRow("Operaciones mínimas", self.min_operations)
        form.addRow("Gasto mínimo", self.min_spend)
        form.addRow("Usos por cliente", self.max_uses)
        form.addRow("Válida desde", self.valid_from)
        form.addRow("Válida hasta", self.valid_until)
        form_layout.addLayout(form)

        actions = QHBoxLayout()
        self.active_button = GlassButton("Activa", variant=GlassButton.SECONDARY)
        self.active_button.setCheckable(True)
        self.active_button.setChecked(True)
        self.active_button.clicked.connect(self._refresh_active_text)

        save = GlassButton("Guardar promoción", variant=GlassButton.PRIMARY)
        save.setMinimumWidth(165)
        save.clicked.connect(self.save_promotion)
        actions.addStretch()
        actions.addWidget(self.active_button)
        actions.addWidget(save)
        form_layout.addLayout(actions)
        root.addWidget(form_card)

        self._refresh_active_text()

    def _refresh_active_text(self):
        self.active_button.setText(
            "Activa" if self.active_button.isChecked() else "Inactiva"
        )

    def clear_form(self):
        self.selected_id = None
        self.name.clear()
        self.description.clear()
        self.benefit_type.setCurrentIndex(0)
        self.benefit_value.setValue(0)
        self.min_purchase.setValue(0)
        self.min_operations.setValue(0)
        self.min_spend.setValue(0)
        self.max_uses.setValue(0)
        self.valid_from.clear()
        self.valid_until.clear()
        self.active_button.setChecked(True)
        self._refresh_active_text()
        self.table.clearSelection()
        self.name.setFocus()

    def load_promotions(self):
        promotions = list_promotions()
        self.table.blockSignals(True)
        self.table.setRowCount(0)

        for promotion in promotions:
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = [
                promotion.name,
                (
                    f"{promotion.benefit_value:g}%"
                    if promotion.benefit_type == BENEFIT_PERCENTAGE
                    else f"$ {promotion.benefit_value:,.2f}"
                ),
                f"$ {promotion.min_purchase_amount:,.2f}",
                f"{promotion.valid_from or 'Inicio abierto'} → {promotion.valid_until or 'Sin vencimiento'}",
                "Activa" if promotion.active else "Inactiva",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, promotion.id)
                self.table.setItem(row, column, item)

        self.table.blockSignals(False)
        self.clear_form()

    def load_selected(self):
        row = self.table.currentRow()
        if row < 0:
            return

        item = self.table.item(row, 0)
        if item is None:
            return

        promotion_id = item.data(Qt.ItemDataRole.UserRole)
        if promotion_id is None:
            return

        promotion = next(
            (p for p in list_promotions() if p.id == int(promotion_id)),
            None,
        )
        if promotion is None:
            return

        self.selected_id = promotion.id
        self.name.setText(promotion.name)
        self.description.setText(promotion.description)
        self.benefit_type.setCurrentIndex(
            0 if promotion.benefit_type == BENEFIT_PERCENTAGE else 1
        )
        self.benefit_value.setValue(promotion.benefit_value)
        self.min_purchase.setValue(promotion.min_purchase_amount)
        self.min_operations.setValue(promotion.min_completed_operations)
        self.min_spend.setValue(promotion.min_total_spend)
        self.max_uses.setValue(promotion.max_uses_per_client or 0)
        self.valid_from.setText(promotion.valid_from or "")
        self.valid_until.setText(promotion.valid_until or "")
        self.active_button.setChecked(promotion.active)
        self._refresh_active_text()

    def save_promotion(self):
        try:
            from datetime import date
            start = self.valid_from.text().strip() or None
            end = self.valid_until.text().strip() or None
            if start:
                date.fromisoformat(start)
            if end:
                date.fromisoformat(end)
            if start and end and start > end:
                raise ValueError("La fecha inicial no puede ser posterior a la final.")

            max_uses = self.max_uses.value() or None
            promotion = Promotion(
                id=self.selected_id,
                name=self.name.text().strip(),
                description=self.description.text().strip(),
                active=self.active_button.isChecked(),
                valid_from=start,
                valid_until=end,
                benefit_type=self.benefit_type.currentData(),
                benefit_value=self.benefit_value.value(),
                min_purchase_amount=self.min_purchase.value(),
                min_completed_operations=self.min_operations.value(),
                min_total_spend=self.min_spend.value(),
                max_uses_per_client=max_uses,
                created_by=self.user.get("id") if isinstance(self.user, dict) else None,
            )

            if self.selected_id is None:
                create_promotion(promotion)
                message = "La promoción fue creada correctamente."
            else:
                if not update_promotion(promotion):
                    raise ValueError("La promoción ya no existe.")
                message = "La promoción fue actualizada correctamente."

        except ValueError as exc:
            GlassMessageBox.warning(self, "Promoción", str(exc))
            return

        self.load_promotions()
        GlassMessageBox.information(self, "Promoción", message)
