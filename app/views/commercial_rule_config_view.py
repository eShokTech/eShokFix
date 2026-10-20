from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel,
    QScrollArea, QSpinBox, QVBoxLayout, QWidget,
)
from app.services.permission_service import has_permission
from app.services.commercial_rules_service import (
    BENEFIT_FIXED, BENEFIT_PERCENTAGE, CREDIT_ENABLED, CREDIT_LIMIT,
    FIDELITY_BENEFIT_TYPE, FIDELITY_BENEFIT_VALUE, FIDELITY_ENABLED,
    FIDELITY_MAX_USES_PER_CLIENT, FIDELITY_MIN_OPERATIONS,
    FIDELITY_MIN_PURCHASE, FIDELITY_MIN_TOTAL_SPEND,
    FIDELITY_MIN_PURCHASE_ENABLED, FIDELITY_MIN_OPERATIONS_ENABLED,
    FIDELITY_MIN_TOTAL_SPEND_ENABLED, FIDELITY_MAX_USES_ENABLED,
)
from app.services.config_service import get_setting, set_setting
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_message_box import GlassMessageBox


def _bool_setting(key, default=False):
    return get_setting(key, "1" if default else "0") == "1"


class CommercialRuleConfigView(QWidget):
    back_requested = Signal()

    def __init__(self, mode, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}
        self.mode = mode
        self._condition_controls = {}
        self._condition_buttons = {}
        self._condition_active_keys = {}
        self._build_ui()
        self._load()

    def _build_ui(self):
        fidelity = self.mode == "fidelity"
        title = "Fidelidad" if fidelity else "Créditos"
        description = (
            "Configura cuándo un cliente puede recibir un beneficio por fidelidad. "
            "Las reglas que dejes en cero no se exigirán."
            if fidelity else "Define si el taller permite ventas a crédito y el límite autorizado."
        )
        self.setStyleSheet("""
            QLabel#pageTitle { color: #292631; font-size: 26px; font-weight: 800; }
            QLabel#pageSubtitle { color: #898391; font-size: 13px; }
            QLabel#sectionTitle { color: #5f5869; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
            QLabel#hint { color: #77717F; font-size: 12px; }
            QLabel#fieldTitle { color: #302B39; font-size: 13px; font-weight: 700; }
            QLabel#example { color: #72519A; font-size: 12px; }
            QComboBox, QDoubleSpinBox, QSpinBox {
                background: rgba(255,255,255,220); border: 1px solid rgba(211,193,226,190);
                border-radius: 13px; color: #292532; min-height: 40px; padding: 0 12px;
            }
            QComboBox::drop-down { border: none; width: 28px; }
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
        page_title = QLabel(title)
        page_title.setObjectName("pageTitle")
        subtitle = QLabel(description)
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        title_box.addWidget(page_title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)
        root.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(2, 2, 10, 8)
        body_layout.setSpacing(12)
        card = GlassCard(radius=24, shadow=True, tint="soft")
        form_layout = QVBoxLayout(card)
        form_layout.setContentsMargins(26, 22, 26, 22)
        form_layout.setSpacing(12)
        section = QLabel("CONFIGURACIÓN")
        section.setObjectName("sectionTitle")
        form_layout.addWidget(section)
        self.enabled_button = GlassButton("Fidelidad activa" if fidelity else "Crédito activo",
                                          variant=GlassButton.SECONDARY)
        self.enabled_button.setCheckable(True)
        self.enabled_button.setFixedWidth(190)
        self.enabled_button.clicked.connect(self._refresh_enabled_text)
        form_layout.addWidget(self.enabled_button, 0)
        enabled_hint = QLabel(
            "Activa esta opción para que eShokFix evalúe las reglas y ofrezca el beneficio. "
            "Si la desactivas, no se ofrecerá ni calculará descuento por fidelidad."
            if fidelity else "Si está desactivado, el POS no permitirá registrar ventas a crédito."
        )
        enabled_hint.setObjectName("hint")
        enabled_hint.setWordWrap(True)
        form_layout.addWidget(enabled_hint)

        if fidelity:
            benefit_card = GlassCard(radius=18, shadow=False, tint="soft")
            benefit_layout = QVBoxLayout(benefit_card)
            benefit_layout.setContentsMargins(18, 16, 18, 16)
            benefit_layout.setSpacing(8)
            benefit_title = QLabel("1. ¿Qué beneficio recibirá el cliente?")
            benefit_title.setObjectName("fieldTitle")
            benefit_layout.addWidget(benefit_title)
            benefit_help = QLabel(
                "Elige cómo quieres premiar al cliente. El porcentaje se calcula sobre la compra; "
                "el importe fijo descuenta una cantidad en pesos. El descuento nunca supera el subtotal."
            )
            benefit_help.setObjectName("hint")
            benefit_help.setWordWrap(True)
            benefit_layout.addWidget(benefit_help)
            benefit_form = QFormLayout()
            benefit_form.setSpacing(8)
            self.benefit_type = QComboBox()
            self.benefit_type.setFixedWidth(270)
            self.benefit_type.addItem("Porcentaje de descuento (%)", BENEFIT_PERCENTAGE)
            self.benefit_type.addItem("Cantidad fija en pesos ($)", BENEFIT_FIXED)
            self.benefit_type.currentIndexChanged.connect(self._refresh_value_label)
            self.benefit_value = QDoubleSpinBox()
            self.benefit_value.setRange(0, 1000000)
            self.benefit_value.setDecimals(2)
            self.benefit_value.setSingleStep(1)
            self.benefit_value.setFixedWidth(170)
            self.value_label = QLabel("Descuento (%)")
            benefit_form.addRow("Tipo de beneficio", self.benefit_type)
            benefit_form.addRow(self.value_label, self.benefit_value)
            benefit_layout.addLayout(benefit_form)
            self.benefit_example = QLabel()
            self.benefit_example.setObjectName("example")
            self.benefit_example.setWordWrap(True)
            benefit_layout.addWidget(self.benefit_example)
            form_layout.addWidget(benefit_card)

            conditions_card = GlassCard(radius=18, shadow=False, tint="soft")
            conditions_layout = QVBoxLayout(conditions_card)
            conditions_layout.setContentsMargins(18, 16, 18, 16)
            conditions_layout.setSpacing(8)
            conditions_title = QLabel("2. ¿Qué debe cumplir el cliente?")
            conditions_title.setObjectName("fieldTitle")
            conditions_layout.addWidget(conditions_title)
            intro = QLabel(
                "Cada regla tiene su propio interruptor. Solo se aplican las condiciones marcadas como activas; "
                "las inactivas se ignoran aunque conserven un valor. Puedes activar una, varias o ninguna."
            )
            intro.setObjectName("hint")
            intro.setWordWrap(True)
            conditions_layout.addWidget(intro)
            conditions_form = QFormLayout()
            conditions_form.setSpacing(8)
            self.min_purchase = QDoubleSpinBox()
            self.min_purchase.setRange(0, 1000000)
            self.min_purchase.setDecimals(2)
            self.min_purchase.setFixedWidth(180)
            self.min_purchase.setPrefix("$ ")
            self._add_condition(conditions_form, "Compra mínima de esta operación", self.min_purchase,
                "min_purchase", FIDELITY_MIN_PURCHASE_ENABLED, FIDELITY_MIN_PURCHASE)
            self._add_help(conditions_form, "Compra mínima",
                "Actívala para exigir un monto mínimo en la compra actual. Ejemplo: $300 rechaza una compra de $250.")
            self.min_operations = QSpinBox()
            self.min_operations.setRange(0, 1000000)
            self.min_operations.setFixedWidth(180)
            self.min_operations.setSuffix(" operaciones")
            self._add_condition(conditions_form, "Operaciones completadas mínimas", self.min_operations,
                "min_operations", FIDELITY_MIN_OPERATIONS_ENABLED, FIDELITY_MIN_OPERATIONS)
            self._add_help(conditions_form, "Operaciones mínimas",
                "Actívala para exigir un historial mínimo. Ejemplo: 5 requiere al menos 5 operaciones completadas.")
            self.min_total_spend = QDoubleSpinBox()
            self.min_total_spend.setRange(0, 100000000)
            self.min_total_spend.setDecimals(2)
            self.min_total_spend.setFixedWidth(180)
            self.min_total_spend.setPrefix("$ ")
            self._add_condition(conditions_form, "Gasto acumulado mínimo", self.min_total_spend,
                "min_total_spend", FIDELITY_MIN_TOTAL_SPEND_ENABLED, FIDELITY_MIN_TOTAL_SPEND)
            self._add_help(conditions_form, "Gasto acumulado",
                "Actívala para exigir que el cliente haya gastado acumuladamente ese monto en operaciones registradas.")
            self.max_uses = QSpinBox()
            self.max_uses.setRange(0, 1000000)
            self.max_uses.setFixedWidth(180)
            self.max_uses.setSpecialValueText("Sin límite")
            self.max_uses.setSuffix(" usos")
            self._add_condition(conditions_form, "Máximo de usos por cliente", self.max_uses,
                "max_uses", FIDELITY_MAX_USES_ENABLED, FIDELITY_MAX_USES_PER_CLIENT)
            self._add_help(conditions_form, "Usos máximos",
                "Actívala para limitar cuántas veces puede usar el beneficio cada cliente. Solo se cuenta el beneficio aplicado.")
            conditions_layout.addLayout(conditions_form)
            form_layout.addWidget(conditions_card)
            summary = QLabel(
                "Ejemplo completo: si configuras gasto acumulado de $5,000 y beneficio fijo de $200, "
                "el cliente que alcance ese gasto podrá recibir $200 de descuento, siempre que también "
                "cumpla las demás condiciones que hayas configurado."
            )
            summary.setObjectName("example")
            summary.setWordWrap(True)
            form_layout.addWidget(summary)
        else:
            credit_form = QFormLayout()
            credit_form.setSpacing(10)
            self.credit_limit = QDoubleSpinBox()
            self.credit_limit.setRange(0, 100000000)
            self.credit_limit.setDecimals(2)
            self.credit_limit.setFixedWidth(200)
            self.credit_limit.setSingleStep(100)
            self.credit_limit.setPrefix("$ ")
            credit_form.addRow("Límite de crédito", self.credit_limit)
            form_layout.addLayout(credit_form)
            note = QLabel(
                "Es el máximo autorizado para el crédito del cliente. Un límite de $0 significa "
                "que no hay crédito disponible. El saldo se controla por cliente registrado."
            )
            note.setObjectName("hint")
            note.setWordWrap(True)
            form_layout.addWidget(note)

        actions = QHBoxLayout()
        actions.addStretch()
        save = GlassButton("Guardar configuración", variant=GlassButton.PRIMARY)
        save.setMinimumWidth(190)
        save.clicked.connect(self._save)
        save.setEnabled(has_permission(self.user, "settings.commercial_rules.manage"))
        actions.addWidget(save)
        form_layout.addLayout(actions)
        body_layout.addWidget(card)
        body_layout.addStretch(1)
        scroll.setWidget(body)
        root.addWidget(scroll, 1)
        if fidelity:
            self.benefit_value.valueChanged.connect(self._refresh_benefit_example)
            self.benefit_type.currentIndexChanged.connect(self._refresh_benefit_example)
            self._refresh_benefit_example()

    def _add_condition(self, layout, label, control, name, active_key, value_key):
        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(8)
        button = GlassButton("Activa", variant=GlassButton.SUCCESS)
        button.setCheckable(True)
        button.setFixedWidth(104)
        button.clicked.connect(lambda _checked=False, key=name: self._refresh_condition_state(key))
        row_layout.addWidget(control, 0)
        row_layout.addWidget(button, 0)
        row_layout.addStretch(1)
        layout.addRow(label, row)
        self._condition_controls[name] = control
        self._condition_buttons[name] = button
        self._condition_active_keys[name] = (active_key, value_key)

    def _refresh_condition_state(self, name):
        button = self._condition_buttons[name]
        active = button.isChecked()
        button.setText("Activa" if active else "Inactiva")
        button.set_variant(GlassButton.SUCCESS if active else GlassButton.DANGER)
        self._condition_controls[name].setEnabled(active)

    @staticmethod
    def _add_help(layout, title, description):
        label = QLabel(f"<b>{title}:</b> {description}")
        label.setObjectName("hint")
        label.setWordWrap(True)
        layout.addRow("", label)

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
            legacy_values = {
                "min_purchase": (FIDELITY_MIN_PURCHASE_ENABLED, self.min_purchase.value()),
                "min_operations": (FIDELITY_MIN_OPERATIONS_ENABLED, self.min_operations.value()),
                "min_total_spend": (FIDELITY_MIN_TOTAL_SPEND_ENABLED, self.min_total_spend.value()),
                "max_uses": (FIDELITY_MAX_USES_ENABLED, self.max_uses.value()),
            }
            for name, (active_key, legacy_value) in legacy_values.items():
                stored = get_setting(active_key, None)
                active = _bool_setting(active_key) if stored is not None else legacy_value > 0
                self._condition_buttons[name].setChecked(active)
                self._refresh_condition_state(name)
        else:
            self.enabled_button.setChecked(_bool_setting(CREDIT_ENABLED))
            try:
                self.credit_limit.setValue(float(get_setting(CREDIT_LIMIT, "0") or 0))
            except (TypeError, ValueError):
                self.credit_limit.setValue(0)
        self._refresh_enabled_text()
        if self.mode == "fidelity":
            self._refresh_value_label()
            self._refresh_benefit_example()

    def _refresh_enabled_text(self):
        active = self.enabled_button.isChecked()
        if self.mode == "fidelity":
            self.enabled_button.setText("Fidelidad activa" if active else "Fidelidad inactiva")
        else:
            self.enabled_button.setText("Crédito activo" if active else "Crédito inactivo")
        # El color representa el estado actual, no solo el texto.
        self.enabled_button.set_variant(GlassButton.SUCCESS if active else GlassButton.DANGER)

    def _refresh_value_label(self, *_):
        if self.mode != "fidelity":
            return
        percentage = self.benefit_type.currentData() == BENEFIT_PERCENTAGE
        self.value_label.setText("Descuento (%)" if percentage else "Descuento ($)")
        self.benefit_value.setSuffix(" %" if percentage else "")
        self.benefit_value.setPrefix("" if percentage else "$ ")
        self.benefit_value.setMaximum(100 if percentage else 1000000)
        self._refresh_benefit_example()

    def _refresh_benefit_example(self, *_):
        if self.mode != "fidelity":
            return
        value = self.benefit_value.value()
        if self.benefit_type.currentData() == BENEFIT_PERCENTAGE:
            self.benefit_example.setText(
                f"Ejemplo: {value:g}% de descuento sobre una compra de $1,000 "
                f"equivale a ${1000 * value / 100:,.2f}."
            )
        else:
            self.benefit_example.setText(
                f"Ejemplo: un descuento fijo de ${value:,.2f} resta esa cantidad a la compra, "
                "sin superar el subtotal."
            )

    def _save(self):
        if not has_permission(self.user, "settings.commercial_rules.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar las reglas comerciales.")
            return

        if self.mode == "fidelity":
            validations = (
                ("min_purchase", "Compra mínima", self.min_purchase.value()),
                ("min_operations", "Operaciones mínimas", self.min_operations.value()),
                ("min_total_spend", "Gasto acumulado mínimo", self.min_total_spend.value()),
                ("max_uses", "Usos máximos por cliente", self.max_uses.value()),
            )
            for name, label, current_value in validations:
                if self._condition_buttons[name].isChecked() and current_value <= 0:
                    GlassMessageBox.warning(
                        self,
                        "Fidelidad",
                        f"La condición «{label}» está activa, pero su valor es 0. "
                        "Ingresa un valor mayor que cero o desactiva esa condición.",
                    )
                    return
            value = self.benefit_value.value()
            if self.benefit_type.currentData() == BENEFIT_PERCENTAGE and value > 100:
                GlassMessageBox.warning(self, "Fidelidad", "El porcentaje no puede superar 100.")
                return
            set_setting(FIDELITY_ENABLED, "1" if self.enabled_button.isChecked() else "0")
            set_setting(FIDELITY_BENEFIT_TYPE, self.benefit_type.currentData())
            set_setting(FIDELITY_BENEFIT_VALUE, f"{value:.2f}")
            set_setting(FIDELITY_MIN_PURCHASE, f"{self.min_purchase.value():.2f}")
            set_setting(FIDELITY_MIN_OPERATIONS, str(self.min_operations.value()))
            set_setting(FIDELITY_MIN_TOTAL_SPEND, f"{self.min_total_spend.value():.2f}")
            set_setting(FIDELITY_MAX_USES_PER_CLIENT, str(self.max_uses.value()))
            for name, (active_key, _value_key) in self._condition_active_keys.items():
                set_setting(active_key, "1" if self._condition_buttons[name].isChecked() else "0")
            title = "Fidelidad"
        else:
            set_setting(CREDIT_ENABLED, "1" if self.enabled_button.isChecked() else "0")
            set_setting(CREDIT_LIMIT, f"{self.credit_limit.value():.2f}")
            title = "Créditos"
        GlassMessageBox.information(self, title, "La configuración fue guardada correctamente.")
