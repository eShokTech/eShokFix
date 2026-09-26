from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.services.config_service import get_setting, set_setting
from app.services.currency_service import (
    get_currency_catalog,
    get_enabled_currencies,
    get_exchange_rate,
    get_main_currency,
    set_enabled_currencies,
    set_exchange_rate,
    set_main_currency,
)
from app.ui.components.glass_message_box import GlassMessageBox
from app.views.repair_catalog_dialog import RepairCatalogDialog


EVIDENCE_STORAGE_SETTING = "evidence_storage_path"


class ConfigView(QWidget):
    """
    Vista principal de configuración.

    Este bloque mantiene únicamente la configuración que ya existe y
    la infraestructura financiera que el POS necesita actualmente.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("configView")
        self.rate_inputs = {}
        self.setup_ui()
        self.load_settings()

    def setup_ui(self):
        self.setStyleSheet(
            """
            QWidget#configView {
                background-color: #F7F7FA;
            }

            QLabel#pageTitle {
                color: #292631;
                font-size: 26px;
                font-weight: 700;
            }

            QLabel#pageSubtitle {
                color: #898391;
                font-size: 13px;
            }

            QFrame#sectionCard {
                background-color: #FFFFFF;
                border: 1px solid #ECEAF0;
                border-radius: 14px;
            }

            QLabel#sectionTitle {
                color: #292631;
                font-size: 17px;
                font-weight: 700;
            }

            QLabel#sectionDescription {
                color: #898391;
                font-size: 13px;
            }

            QLabel#fieldLabel {
                color: #5F5A68;
                font-size: 12px;
                font-weight: 600;
            }

            QLineEdit#pathInput,
            QComboBox#configCombo,
            QListWidget#currencyList {
                background-color: #FFFFFF;
                border: 1px solid #DDD9E5;
                border-radius: 9px;
                color: #292631;
                font-size: 13px;
            }

            QLineEdit#pathInput {
                padding: 9px 11px;
            }

            QComboBox#configCombo {
                padding: 8px 10px;
                min-height: 18px;
            }

            QComboBox#configCombo::drop-down {
                border: none;
                width: 28px;
            }

            QListWidget#currencyList {
                padding: 5px;
            }

            QListWidget#currencyList::item {
                padding: 6px 8px;
            }

            QLineEdit#pathInput:focus,
            QComboBox#configCombo:focus,
            QListWidget#currencyList:focus {
                border: 1px solid #8B72D6;
            }

            QPushButton#browseButton {
                background-color: #EEEAF9;
                color: #6C4AB6;
                border: 1px solid #D8CEF4;
                border-radius: 9px;
                padding: 9px 15px;
                font-size: 12px;
                font-weight: 700;
            }

            QPushButton#browseButton:hover {
                background-color: #E4DCF8;
            }

            QPushButton#saveButton {
                background-color: #6C4AB6;
                color: #FFFFFF;
                border: none;
                border-radius: 9px;
                padding: 10px 20px;
                font-size: 12px;
                font-weight: 700;
            }

            QPushButton#saveButton:hover {
                background-color: #5F3FA6;
            }

            QLabel#statusLabel {
                color: #6C4AB6;
                font-size: 12px;
                font-weight: 600;
            }

            QLabel#rateHint {
                color: #898391;
                font-size: 11px;
            }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 30)
        root.setSpacing(20)

        title = QLabel("Configuración")
        title.setObjectName("pageTitle")
        root.addWidget(title)

        subtitle = QLabel(
            "Administra las preferencias generales de eShokFix."
        )
        subtitle.setObjectName("pageSubtitle")
        root.addWidget(subtitle)

        # ============================================================
        # ALMACENAMIENTO
        # ============================================================

        storage_card = QFrame()
        storage_card.setObjectName("sectionCard")
        storage_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        storage_layout = QVBoxLayout(storage_card)
        storage_layout.setContentsMargins(22, 20, 22, 20)
        storage_layout.setSpacing(12)

        storage_title = QLabel("Almacenamiento")
        storage_title.setObjectName("sectionTitle")
        storage_layout.addWidget(storage_title)

        storage_description = QLabel(
            "Define dónde se guardarán físicamente las fotografías y "
            "evidencias de los expedientes."
        )
        storage_description.setObjectName("sectionDescription")
        storage_description.setWordWrap(True)
        storage_layout.addWidget(storage_description)

        storage_layout.addSpacing(8)

        evidence_label = QLabel("Ruta de almacenamiento de evidencias")
        evidence_label.setObjectName("fieldLabel")
        storage_layout.addWidget(evidence_label)

        path_layout = QHBoxLayout()
        path_layout.setSpacing(8)

        self.evidence_path_input = QLineEdit()
        self.evidence_path_input.setObjectName("pathInput")
        self.evidence_path_input.setPlaceholderText(
            r"C:\eShokFix\data\Evidencias"
        )
        path_layout.addWidget(self.evidence_path_input, 1)

        self.browse_button = QPushButton("Examinar...")
        self.browse_button.setObjectName("browseButton")
        self.browse_button.clicked.connect(self.browse_evidence_path)
        path_layout.addWidget(self.browse_button)

        storage_layout.addLayout(path_layout)

        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        storage_layout.addWidget(self.status_label)

        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()

        self.save_button = QPushButton("Guardar")
        self.save_button.setObjectName("saveButton")
        self.save_button.clicked.connect(self.save_settings)
        buttons_layout.addWidget(self.save_button)

        storage_layout.addLayout(buttons_layout)
        root.addWidget(storage_card)

        # ============================================================
        # MONEDAS
        # ============================================================

        currency_card = QFrame()
        currency_card.setObjectName("sectionCard")
        currency_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        currency_layout = QVBoxLayout(currency_card)
        currency_layout.setContentsMargins(22, 20, 22, 20)
        currency_layout.setSpacing(12)

        currency_title = QLabel("Monedas")
        currency_title.setObjectName("sectionTitle")
        currency_layout.addWidget(currency_title)

        currency_description = QLabel(
            "Define la moneda principal del negocio, las monedas aceptadas "
            "y el tipo de cambio de cada moneda secundaria."
        )
        currency_description.setObjectName("sectionDescription")
        currency_description.setWordWrap(True)
        currency_layout.addWidget(currency_description)

        main_label = QLabel("Moneda principal")
        main_label.setObjectName("fieldLabel")
        currency_layout.addWidget(main_label)

        self.main_currency_combo = QComboBox()
        self.main_currency_combo.setObjectName("configCombo")
        self.main_currency_combo.currentIndexChanged.connect(
            self.on_main_currency_changed
        )
        currency_layout.addWidget(self.main_currency_combo)

        enabled_label = QLabel("Monedas habilitadas")
        enabled_label.setObjectName("fieldLabel")
        currency_layout.addWidget(enabled_label)

        self.currency_list = QListWidget()
        self.currency_list.setObjectName("currencyList")
        self.currency_list.setMinimumHeight(170)
        self.currency_list.setMaximumHeight(220)
        self.currency_list.itemChanged.connect(self.refresh_rate_inputs)
        currency_layout.addWidget(self.currency_list)

        rates_label = QLabel("Tipos de cambio")
        rates_label.setObjectName("fieldLabel")
        currency_layout.addWidget(rates_label)

        self.rates_container = QVBoxLayout()
        self.rates_container.setSpacing(8)
        currency_layout.addLayout(self.rates_container)

        self.currency_status_label = QLabel("")
        self.currency_status_label.setObjectName("statusLabel")
        self.currency_status_label.setWordWrap(True)
        currency_layout.addWidget(self.currency_status_label)

        currency_buttons = QHBoxLayout()
        currency_buttons.addStretch()

        self.currency_save_button = QPushButton("Guardar monedas")
        self.currency_save_button.setObjectName("saveButton")
        self.currency_save_button.clicked.connect(self.save_currency_settings)
        currency_buttons.addWidget(self.currency_save_button)

        currency_layout.addLayout(currency_buttons)
        root.addWidget(currency_card)

        # ============================================================
        # REPARACIONES Y GARANTÍAS
        # ============================================================

        repair_card = QFrame()
        repair_card.setObjectName("sectionCard")
        repair_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        repair_layout = QVBoxLayout(repair_card)
        repair_layout.setContentsMargins(22, 20, 22, 20)
        repair_layout.setSpacing(10)

        repair_title = QLabel("Reparaciones y garantías")
        repair_title.setObjectName("sectionTitle")
        repair_layout.addWidget(repair_title)

        repair_description = QLabel(
            "Administra las reparaciones que ofrece el taller y define "
            "si cada una aplica garantía y por cuántos días."
        )
        repair_description.setObjectName("sectionDescription")
        repair_description.setWordWrap(True)
        repair_layout.addWidget(repair_description)

        repair_button_row = QHBoxLayout()
        repair_button_row.addStretch()
        self.repair_catalog_button = QPushButton("Administrar reparaciones")
        self.repair_catalog_button.setObjectName("saveButton")
        self.repair_catalog_button.clicked.connect(self.open_repair_catalog)
        repair_button_row.addWidget(self.repair_catalog_button)
        repair_layout.addLayout(repair_button_row)

        root.addWidget(repair_card)

        root.addStretch()

    def open_repair_catalog(self):
        dialog = RepairCatalogDialog(self)
        dialog.exec()

    # ================================================================
    # MONEDAS
    # ================================================================

    def populate_currency_catalog(self):
        catalog = get_currency_catalog()
        main = get_main_currency()
        enabled = set(get_enabled_currencies())

        self.main_currency_combo.blockSignals(True)
        self.main_currency_combo.clear()

        for code, info in catalog.items():
            self.main_currency_combo.addItem(
                f"{code} · {info['name']} ({info['region']})",
                code,
            )

        index = self.main_currency_combo.findData(main)
        if index >= 0:
            self.main_currency_combo.setCurrentIndex(index)
        self.main_currency_combo.blockSignals(False)

        self.currency_list.blockSignals(True)
        self.currency_list.clear()

        for code, info in catalog.items():
            item = QListWidgetItem(
                f"{code} · {info['name']} · {info['region']}"
            )
            item.setData(Qt.UserRole, code)
            item.setFlags(
                item.flags()
                | Qt.ItemIsUserCheckable
                | Qt.ItemIsEnabled
            )
            item.setCheckState(
                Qt.Checked if code in enabled else Qt.Unchecked
            )

            if code == main:
                item.setCheckState(Qt.Checked)
                item.setFlags(item.flags() & ~Qt.ItemIsUserCheckable)

            self.currency_list.addItem(item)

        self.currency_list.blockSignals(False)
        self.refresh_rate_inputs()

    def get_checked_currencies(self):
        codes = []

        for index in range(self.currency_list.count()):
            item = self.currency_list.item(index)
            if item.checkState() == Qt.Checked:
                codes.append(item.data(Qt.UserRole))

        main = self.main_currency_combo.currentData()
        if main and main not in codes:
            codes.insert(0, main)

        return codes

    def clear_rate_inputs(self):
        while self.rates_container.count():
            item = self.rates_container.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        self.rate_inputs = {}

    def refresh_rate_inputs(self, *_):
        self.clear_rate_inputs()

        main = self.main_currency_combo.currentData() or get_main_currency()
        checked = self.get_checked_currencies()
        catalog = get_currency_catalog()

        if not checked:
            return

        for code in checked:
            if code == main:
                continue

            row = QHBoxLayout()
            label = QLabel(
                f"1 {code} ="
            )
            label.setObjectName("fieldLabel")
            row.addWidget(label)

            input_box = QLineEdit()
            input_box.setObjectName("pathInput")
            input_box.setPlaceholderText("Ej. 18.50")
            input_box.setMaximumWidth(180)
            input_box.setProperty("currency_code", code)

            try:
                rate = get_exchange_rate(code, main)
                input_box.setText(
                    "{:.6f}".format(rate).rstrip("0").rstrip(".")
                )
            except ValueError:
                input_box.clear()

            row.addWidget(input_box)

            base_label = QLabel(
                f"{main} · {catalog[main]['name']}"
            )
            base_label.setObjectName("rateHint")
            row.addWidget(base_label)
            row.addStretch()

            self.rates_container.addLayout(row)
            self.rate_inputs[code] = input_box

    def on_main_currency_changed(self, *_):
        self.refresh_rate_inputs()

        current = self.main_currency_combo.currentData()
        if current:
            self.currency_status_label.setText(
                "Cambiar la moneda principal requiere volver a capturar "
                "los tipos de cambio de las monedas secundarias."
            )

    def save_currency_settings(self):
        main = self.main_currency_combo.currentData()
        checked = self.get_checked_currencies()

        if not main:
            GlassMessageBox.warning(
                self,
                "Moneda principal",
                "Selecciona una moneda principal.",
            )
            return

        if not checked:
            checked = [main]

        # Capturamos los valores antes de cambiar la moneda principal,
        # porque set_main_currency limpia las tasas de la base anterior.
        rates = {}
        for code, input_box in self.rate_inputs.items():
            raw = input_box.text().strip().replace(",", ".")
            try:
                rate = float(raw)
            except ValueError:
                GlassMessageBox.warning(
                    self,
                    "Tipo de cambio inválido",
                    f"Captura un valor numérico para {code}.",
                )
                return

            if rate <= 0:
                GlassMessageBox.warning(
                    self,
                    "Tipo de cambio inválido",
                    f"El tipo de cambio de {code} debe ser mayor que cero.",
                )
                return

            rates[code] = rate

        try:
            set_main_currency(main)
            set_enabled_currencies(checked)

            for code, rate in rates.items():
                set_exchange_rate(code, rate, main)

        except ValueError as exc:
            GlassMessageBox.warning(
                self,
                "No se pudo guardar",
                str(exc),
            )
            return

        self.populate_currency_catalog()

        enabled_text = ", ".join(checked)
        self.currency_status_label.setText(
            f"Configuración guardada. Moneda principal: {main}. "
            f"Habilitadas: {enabled_text}."
        )

        GlassMessageBox.information(
            self,
            "Configuración guardada",
            "La configuración de monedas se actualizó correctamente.",
        )

    # ================================================================
    # LOAD SETTINGS
    # ================================================================

    def load_settings(self):
        default_path = Path.cwd() / "data" / "Evidencias"
        configured_path = get_setting(EVIDENCE_STORAGE_SETTING, "")

        if configured_path:
            self.evidence_path_input.setText(configured_path)
            self.status_label.setText("Ruta configurada.")
        else:
            self.evidence_path_input.setText(str(default_path))
            self.status_label.setText(
                "Todavía no se ha guardado una ruta."
            )

        self.populate_currency_catalog()

    # ================================================================
    # BROWSE
    # ================================================================

    def browse_evidence_path(self):
        current_path = self.evidence_path_input.text().strip()

        if current_path:
            path = Path(current_path)
            initial_directory = str(path if path.exists() else path.parent)
        else:
            initial_directory = str(Path.cwd())

        selected_path = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta para evidencias",
            initial_directory,
        )

        if not selected_path:
            return

        self.evidence_path_input.setText(selected_path)
        self.status_label.setText(
            "Nueva ruta seleccionada. Pulsa Guardar para aplicarla."
        )

    # ================================================================
    # SAVE
    # ================================================================

    def save_settings(self):
        path_text = self.evidence_path_input.text().strip()

        if not path_text:
            GlassMessageBox.warning(
                self,
                "Ruta obligatoria",
                "Debes seleccionar una carpeta para almacenar las evidencias.",
            )
            return

        storage_path = Path(path_text)

        try:
            storage_path.mkdir(parents=True, exist_ok=True)

            if not storage_path.exists():
                raise RuntimeError("La carpeta no pudo crearse.")

            if not storage_path.is_dir():
                raise RuntimeError(
                    "La ruta seleccionada no corresponde a una carpeta."
                )

            set_setting(
                EVIDENCE_STORAGE_SETTING,
                str(storage_path),
            )

        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo guardar",
                (
                    "No fue posible configurar la carpeta "
                    "de almacenamiento de evidencias.\n\n"
                    f"{exc}"
                ),
            )
            return

        self.evidence_path_input.setText(str(storage_path))
        self.status_label.setText(
            "Ruta de almacenamiento guardada correctamente."
        )

        GlassMessageBox.information(
            self,
            "Configuración guardada",
            "La ruta de almacenamiento de evidencias se configuró correctamente.",
        )
