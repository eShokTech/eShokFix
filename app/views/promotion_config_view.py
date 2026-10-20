from PySide6.QtCore import QDate, QSize, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QVBoxLayout, QWidget,
)

from app.models.promotion import Promotion
from app.services.permission_service import has_permission
from app.services.promotion_service import (
    BENEFIT_FIXED, BENEFIT_PERCENTAGE, create_promotion,
    list_promotions, update_promotion,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_input import GlassInput
from app.ui.components.glass_message_box import GlassMessageBox
from app.ui.components.glass_date_picker import GlassDatePicker


class PromotionConfigView(QWidget):
    back_requested = Signal()

    def __init__(self, user=None, parent=None):
        super().__init__(parent)
        self.user = user or {}
        self.selected_id = None
        self._loading_list = False
        self._build_ui()
        self.load_promotions()

    def _build_ui(self):
        self.setStyleSheet("""
            QLabel#pageTitle { color: #292631; font-size: 26px; font-weight: 800; }
            QLabel#pageSubtitle, QLabel#muted { color: #898391; font-size: 13px; }
            QLabel#sectionTitle { color: #5f5869; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
            QLabel#fieldHint { color: #77717F; font-size: 12px; }
            QLabel#pillTitle { color: #302B39; font-size: 14px; font-weight: 750; }
            QListWidget {
                background: transparent; border: none; outline: none;
                padding: 3px; color: #4F4A58;
            }
            QListWidget::item {
                border: 1px solid rgba(218,210,224,150);
                border-radius: 18px; padding: 12px 14px; margin: 4px 2px;
            }
            QListWidget::item:selected {
                border: 2px solid rgba(139,88,199,210);
                color: #292631;
            }
            QComboBox, QDoubleSpinBox {
                background: rgba(255,255,255,220);
                border: 1px solid rgba(211,193,226,190);
                border-radius: 13px; color: #292532;
                min-height: 40px; padding: 0 12px;
            }
            QComboBox::drop-down { border: none; width: 28px; }
            QCheckBox { color: #77717F; spacing: 7px; }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(35, 24, 35, 22)
        root.setSpacing(12)

        header = QHBoxLayout()
        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)
        title_box = QVBoxLayout()
        title = QLabel("Promociones")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Crea ofertas directas por porcentaje o cantidad fija.")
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

        list_card = GlassCard(radius=22, shadow=True)
        list_layout = QVBoxLayout(list_card)
        list_layout.setContentsMargins(16, 14, 16, 14)
        list_layout.setSpacing(6)
        section = QLabel("TUS PROMOCIONES")
        section.setObjectName("sectionTitle")
        list_layout.addWidget(section)
        helper = QLabel("Selecciona una cápsula para editarla. Verde = activa · gris/lila = inactiva.")
        helper.setObjectName("fieldHint")
        helper.setWordWrap(True)
        list_layout.addWidget(helper)
        self.list_widget = QListWidget()
        self.list_widget.setMinimumHeight(140)
        self.list_widget.setMaximumHeight(235)
        self.list_widget.currentItemChanged.connect(self.load_selected)
        list_layout.addWidget(self.list_widget)
        root.addWidget(list_card)

        form_card = GlassCard(radius=22, shadow=True)
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(22, 18, 22, 18)
        form_layout.setSpacing(8)
        self.form_title = QLabel("Nueva promoción")
        self.form_title.setObjectName("sectionTitle")
        form_layout.addWidget(self.form_title)
        form = QFormLayout()
        form.setSpacing(8)
        self.name = GlassInput()
        self.name.setPlaceholderText("Ej. Descuento de temporada")
        self.description = GlassInput()
        self.description.setPlaceholderText("Explica brevemente en qué consiste")
        self.benefit_type = QComboBox()
        self.benefit_type.addItem("Porcentaje de descuento", BENEFIT_PERCENTAGE)
        self.benefit_type.addItem("Importe fijo en pesos", BENEFIT_FIXED)
        self.benefit_value = QDoubleSpinBox()
        self.benefit_value.setRange(0, 1000000)
        self.benefit_value.setDecimals(2)
        self.benefit_value.setSingleStep(1)
        self.benefit_type.currentIndexChanged.connect(self._refresh_benefit_value)
        form.addRow("Nombre *", self.name)
        form.addRow("Descripción", self.description)
        form.addRow("Tipo de beneficio", self.benefit_type)
        form.addRow("Valor del descuento", self.benefit_value)
        form_layout.addLayout(form)

        date_heading = QLabel("Vigencia")
        date_heading.setObjectName("pillTitle")
        form_layout.addWidget(date_heading)
        date_help = QLabel("Haz clic en cada campo para abrir el calendario visual. Puedes dejar cualquiera de las fechas sin límite.")
        date_help.setObjectName("fieldHint")
        date_help.setWordWrap(True)
        form_layout.addWidget(date_help)

        dates = QHBoxLayout()
        dates.setSpacing(14)
        start_box = QVBoxLayout()
        start_label = QLabel("Válida desde")
        start_label.setObjectName("fieldHint")
        self.valid_from = GlassDatePicker()
        self.valid_from.setPlaceholderText("Elegir fecha inicial")
        self.no_start_date = QCheckBox("Sin fecha de inicio")
        self.no_start_date.toggled.connect(lambda checked: self.valid_from.setEnabled(not checked))
        start_box.addWidget(start_label)
        start_box.addWidget(self.valid_from)
        start_box.addWidget(self.no_start_date)
        dates.addLayout(start_box, 1)

        end_box = QVBoxLayout()
        end_label = QLabel("Válida hasta")
        end_label.setObjectName("fieldHint")
        self.valid_until = GlassDatePicker()
        self.valid_until.setPlaceholderText("Elegir fecha de vencimiento")
        self.no_end_date = QCheckBox("Sin vencimiento")
        self.no_end_date.toggled.connect(lambda checked: self.valid_until.setEnabled(not checked))
        end_box.addWidget(end_label)
        end_box.addWidget(self.valid_until)
        end_box.addWidget(self.no_end_date)
        dates.addLayout(end_box, 1)
        form_layout.addLayout(dates)

        actions = QHBoxLayout()
        self.active_button = GlassButton("Activa", variant=GlassButton.SECONDARY)
        self.active_button.setCheckable(True)
        self.active_button.setChecked(True)
        self.active_button.clicked.connect(self._refresh_active_text)
        save = GlassButton("Guardar promoción", variant=GlassButton.PRIMARY)
        save.setMinimumWidth(165)
        save.clicked.connect(self.save_promotion)
        save.setEnabled(has_permission(self.user, "settings.promotions.manage"))
        actions.addStretch()
        actions.addWidget(self.active_button)
        actions.addWidget(save)
        form_layout.addLayout(actions)
        root.addWidget(form_card, 1)
        self._refresh_active_text()
        self._refresh_benefit_value()

    def _refresh_active_text(self):
        active = self.active_button.isChecked()
        self.active_button.setText("● Activa" if active else "○ Inactiva")

    def _refresh_benefit_value(self, *_):
        percentage = self.benefit_type.currentData() == BENEFIT_PERCENTAGE
        self.benefit_value.setMaximum(100 if percentage else 1000000)
        self.benefit_value.setPrefix("" if percentage else "$ ")
        self.benefit_value.setSuffix(" %" if percentage else "")

    def clear_form(self):
        self.selected_id = None
        self.form_title.setText("Nueva promoción")
        self.name.clear()
        self.description.clear()
        self.benefit_type.setCurrentIndex(0)
        self.benefit_value.setValue(0)
        self.no_start_date.setChecked(True)
        self.no_end_date.setChecked(True)
        self.valid_from.setDate(QDate.currentDate())
        self.valid_until.setDate(QDate.currentDate())
        self.active_button.setChecked(True)
        self._refresh_active_text()
        self._loading_list = True
        self.list_widget.clearSelection()
        self.list_widget.setCurrentRow(-1)
        self._loading_list = False
        self.name.setFocus()

    @staticmethod
    def _format_benefit(promotion):
        if promotion.benefit_type == BENEFIT_PERCENTAGE:
            return f"{promotion.benefit_value:g}% de descuento"
        return f"$ {promotion.benefit_value:,.2f} de descuento"

    @staticmethod
    def _parse_date(value):
        if not value:
            return None
        date = QDate.fromString(str(value)[:10], "yyyy-MM-dd")
        if not date.isValid():
            raise ValueError(f"La fecha guardada '{value}' no tiene un formato válido.")
        return date

    def load_promotions(self):
        promotions = list_promotions()
        self._loading_list = True
        self.list_widget.clear()
        for promotion in promotions:
            status = "ACTIVA" if promotion.active else "INACTIVA"
            start = promotion.valid_from or "Desde cualquier fecha"
            end = promotion.valid_until or "Sin vencimiento"
            item = QListWidgetItem(
                f"{'●' if promotion.active else '○'}  {promotion.name}   ·   {status}\n"
                f"{self._format_benefit(promotion)}\n"
                f"{start}  →  {end}"
            )
            item.setData(Qt.ItemDataRole.UserRole, promotion.id)
            item.setSizeHint(QSize(0, 78))
            item.setBackground(QColor(224, 244, 232, 210) if promotion.active
                               else QColor(239, 235, 244, 210))
            item.setForeground(QColor("#285C42") if promotion.active else QColor("#716A7D"))
            item.setToolTip(promotion.description or "Selecciona para editar esta promoción.")
            self.list_widget.addItem(item)
        self._loading_list = False
        self.clear_form()

    def load_selected(self, current=None, previous=None):
        if self._loading_list or current is None:
            return
        promotion_id = current.data(Qt.ItemDataRole.UserRole)
        if promotion_id is None:
            return
        promotion = next((p for p in list_promotions() if p.id == int(promotion_id)), None)
        if promotion is None:
            return
        self.selected_id = promotion.id
        self.form_title.setText(f"Editar promoción · {promotion.name}")
        self.name.setText(promotion.name)
        self.description.setText(promotion.description or "")
        index = self.benefit_type.findData(promotion.benefit_type)
        self.benefit_type.setCurrentIndex(index if index >= 0 else 0)
        self.benefit_value.setValue(promotion.benefit_value)
        start = self._parse_date(promotion.valid_from)
        end = self._parse_date(promotion.valid_until)
        self.no_start_date.setChecked(start is None)
        self.no_end_date.setChecked(end is None)
        if start:
            self.valid_from.setDate(start)
        if end:
            self.valid_until.setDate(end)
        self.active_button.setChecked(promotion.active)
        self._refresh_active_text()
        self._refresh_benefit_value()

    def save_promotion(self):
        if not has_permission(self.user, "settings.promotions.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para crear o modificar promociones.")
            return

        try:
            name = self.name.text().strip()
            if not name:
                raise ValueError("Escribe un nombre para la promoción.")
            if self.benefit_type.currentData() == BENEFIT_PERCENTAGE and self.benefit_value.value() > 100:
                raise ValueError("El porcentaje no puede superar 100.")
            start = None if self.no_start_date.isChecked() else self.valid_from.date().toString("yyyy-MM-dd")
            end = None if self.no_end_date.isChecked() else self.valid_until.date().toString("yyyy-MM-dd")
            if start and end and start > end:
                raise ValueError("La fecha inicial no puede ser posterior a la fecha final.")
            promotion = Promotion(
                id=self.selected_id,
                name=name,
                description=self.description.text().strip(),
                active=self.active_button.isChecked(),
                valid_from=start,
                valid_until=end,
                benefit_type=self.benefit_type.currentData(),
                benefit_value=self.benefit_value.value(),
                min_purchase_amount=0.0,
                min_completed_operations=0,
                min_total_spend=0.0,
                max_uses_per_client=None,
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
