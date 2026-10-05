from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QDoubleSpinBox, QSpinBox, QVBoxLayout, QWidget

from app.services.commercial_rules_service import (
    BENEFIT_FIXED,
    BENEFIT_PERCENTAGE,
    CREDIT_ENABLED,
    CREDIT_LIMIT,
    FIDELITY_BENEFIT_TYPE,
    FIDELITY_BENEFIT_VALUE,
    FIDELITY_ENABLED,
    FIDELITY_MAX_USES_PER_CLIENT,
    FIDELITY_MIN_OPERATIONS,
    FIDELITY_MIN_PURCHASE,
    FIDELITY_MIN_TOTAL_SPEND,
)
from app.services.config_service import get_setting, set_setting
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_message_box import GlassMessageBox


def _bool_setting(key, default=False):
    return get_setting(key, "1" if default else "0") == "1"


class CommercialRuleConfigView(QWidget):
    back_requested = Signal()

    def __init__(self, mode, parent=None):
        super().__init__(parent)
        self.mode = mode
        self._build_ui()
        self._load()

    def _build_ui(self):
        title = "Fidelidad" if self.mode == "fidelity" else "Créditos"
        description = (
            "Define si la fidelidad está disponible y el beneficio que puede aplicar."
            if self.mode == "fidelity"
            else "Define si el taller permite ventas a crédito y el límite autorizado."
        )

        self.setStyleSheet("""
            QLabel#pageTitle { color: #292631; font-size: 26px; font-weight: 800; }
            QLabel#pageSubtitle { color: #898391; font-size: 13px; }
            QLabel#sectionTitle { color: #5f5869; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
            QLabel#hint { color: #77717F; font-size: 12px; }
            QComboBox, QDoubleSpinBox {
                background: rgba(255,255,255,205);
                border: 1px solid rgba(211,193,226,190);
                border-radius: 13px;
                color: #292532;
                min-height: 40px;
                padding: 0 12px;
            }
            QComboBox::drop-down { border: none; width: 28px; }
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
        page_title = QLabel(title)
        page_title.setObjectName("pageTitle")
        subtitle = QLabel(description)
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        title_box.addWidget(page_title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)
        root.addLayout(header)

        card = GlassCard(radius=24, shadow=True, tint="soft")
        form_layout = QVBoxLayout(card)
        form_layout.setContentsMargins(26, 24, 26, 24)
        form_layout.setSpacing(12)

        section = QLabel("CONFIGURACIÓN")
        section.setObjectName("sectionTitle")
        form_layout.addWidget(section)

        self.enabled_button = GlassButton("Activo", variant=GlassButton.SECONDARY)
        self.enabled_button.setCheckable(True)
        self.enabled_button.clicked.connect(self._refresh_enabled_text)
        form_layout.addWidget(self.enabled_button, 0)

        hint = QLabel(
            "Si está desactivado, eShokFix no ofrecerá ni calculará este beneficio."
            if self.mode == "fidelity"
            else "Si está desactivado, el POS no permitirá registrar ventas a crédito."
        )
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        form_layout.addWidget(hint)

        if self.mode == "fidelity":
            benefit_form = QFormLayout()
            benefit_form.setSpacing(10)

            self.benefit_type = QComboBox()
            self.benefit_type.addItem("Porcentaje", BENEFIT_PERCENTAGE)
            self.benefit_type.addItem("Importe fijo", BENEFIT_FIXED)
            self.benefit_type.currentIndexChanged.connect(self._refresh_value_label)

            self.benefit_value = QDoubleSpinBox()
            self.benefit_value.setRange(0, 1000000)
            self.benefit_value.setDecimals(2)
            self.benefit_value.setSingleStep(1)

            self.min_purchase = QDoubleSpinBox()
            self.min_purchase.setRange(0, 1000000)
            self.min_purchase.setDecimals(2)

            self.min_operations = QSpinBox()
            self.min_operations.setRange(0, 1000000)

            self.min_total_spend = QDoubleSpinBox()
            self.min_total_spend.setRange(0, 100000000)
            self.min_total_spend.setDecimals(2)

            self.max_uses = QSpinBox()
            self.max_uses.setRange(0, 1000000)
            self.max_uses.setSpecialValueText("Sin límite")

            self.value_label = QLabel("Beneficio")
            benefit_form.addRow("Tipo de beneficio", self.benefit_type)
            benefit_form.addRow(self.value_label, self.benefit_value)
            benefit_form.addRow("Compra mínima", self.min_purchase)
            benefit_form.addRow("Operaciones mínimas", self.min_operations)
            benefit_form.addRow("Gasto acumulado mínimo", self.min_total_spend)
            benefit_form.addRow("Usos máximos por cliente", self.max_uses)
            form_layout.addLayout(benefit_form)

            note = QLabel(
                "Las condiciones son opcionales y se evalúan de forma independiente. "
                "Ejemplo: gasto acumulado mínimo de $5,000 y beneficio fijo de $200. "
                "No hay puntos ni fórmulas ocultas."
            )
            note.setObjectName("hint")
            note.setWordWrap(True)
            form_layout.addWidget(note)
        else:
            credit_form = QFormLayout()
            credit_form.setSpacing(10)
            self.credit_limit = QDoubleSpinBox()
            self.credit_limit.setRange(0, 100000000)
            self.credit_limit.setDecimals(2)
            self.credit_limit.setSingleStep(100)
            credit_form.addRow("Límite de crédito", self.credit_limit)
            form_layout.addLayout(credit_form)

            note = QLabel(
                "Un límite de $0 significa que no hay crédito disponible. "
                "El crédito pertenece al cliente registrado y se controla por su saldo."
            )
            note.setObjectName("hint")
            note.setWordWrap(True)
            form_layout.addWidget(note)

        actions = QHBoxLayout()
        actions.addStretch()
        save = GlassButton("Guardar configuración", variant=GlassButton.PRIMARY)
        save.setMinimumWidth(190)
        save.clicked.connect(self._save)
        actions.addWidget(save)
        form_layout.addLayout(actions)

        root.addWidget(card)
        root.addStretch(1)

    def _load(self):
        if self.mode == "fidelity":
            self.enabled_button.setChecked(_bool_setting(FIDELITY_ENABLED))
            raw_type = get_setting(FIDELITY_BENEFIT_TYPE, BENEFIT_PERCENTAGE)
            index = self.benefit_type.findData(raw_type)
            self.benefit_type.setCurrentIndex(index if index >= 0 else 0)
            try:
                self.benefit_value.setValue(float(get_setting(FIDELITY_BENEFIT_VALUE, "0") or 0))
                self.min_purchase.setValue(float(get_setting(FIDELITY_MIN_PURCHASE, "0") or 0))
                self.min_operations.setValue(int(get_setting(FIDELITY_MIN_OPERATIONS, "0") or 0))
                self.min_total_spend.setValue(float(get_setting(FIDELITY_MIN_TOTAL_SPEND, "0") or 0))
                self.max_uses.setValue(int(get_setting(FIDELITY_MAX_USES_PER_CLIENT, "0") or 0))
            except (TypeError, ValueError):
                self.benefit_value.setValue(0)
                self.min_purchase.setValue(0)
                self.min_operations.setValue(0)
                self.min_total_spend.setValue(0)
                self.max_uses.setValue(0)
        else:
            self.enabled_button.setChecked(_bool_setting(CREDIT_ENABLED))
            try:
                self.credit_limit.setValue(float(get_setting(CREDIT_LIMIT, "0") or 0))
            except (TypeError, ValueError):
                self.credit_limit.setValue(0)
        self._refresh_enabled_text()
        if self.mode == "fidelity":
            self._refresh_value_label()

    def _refresh_enabled_text(self):
        self.enabled_button.setText(
            "Activo" if self.enabled_button.isChecked() else "Inactivo"
        )

    def _refresh_value_label(self):
        if self.mode == "fidelity":
            self.value_label.setText(
                "Beneficio (%)" if self.benefit_type.currentData() == BENEFIT_PERCENTAGE
                else "Beneficio ($)"
            )

    def _save(self):
        if self.mode == "fidelity":
            value = self.benefit_value.value()
            if self.benefit_type.currentData() == BENEFIT_PERCENTAGE and value > 100:
                GlassMessageBox.warning(
                    self,
                    "Fidelidad",
                    "El porcentaje no puede superar 100.",
                )
                return
            set_setting(FIDELITY_ENABLED, "1" if self.enabled_button.isChecked() else "0")
            set_setting(FIDELITY_BENEFIT_TYPE, self.benefit_type.currentData())
            set_setting(FIDELITY_BENEFIT_VALUE, f"{value:.2f}")
            set_setting(FIDELITY_MIN_PURCHASE, f"{self.min_purchase.value():.2f}")
            set_setting(FIDELITY_MIN_OPERATIONS, str(self.min_operations.value()))
            set_setting(FIDELITY_MIN_TOTAL_SPEND, f"{self.min_total_spend.value():.2f}")
            set_setting(FIDELITY_MAX_USES_PER_CLIENT, str(self.max_uses.value()))
            title = "Fidelidad"
        else:
            set_setting(CREDIT_ENABLED, "1" if self.enabled_button.isChecked() else "0")
            set_setting(CREDIT_LIMIT, f"{self.credit_limit.value():.2f}")
            title = "Créditos"

        GlassMessageBox.information(
            self,
            title,
            "La configuración fue guardada correctamente.",
        )
