from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.services.config_service import (
    get_setting,
    set_setting,
)
from app.ui.components.glass_message_box import GlassMessageBox


EVIDENCE_STORAGE_SETTING = "evidence_storage_path"
USD_EXCHANGE_RATE_SETTING = "usd_exchange_rate"


class ConfigView(QWidget):
    """
    Vista principal de configuración de eShokFix.

    Actualmente contiene la configuración de almacenamiento
    de fotografías y evidencias.
    """

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self.setObjectName(
            "configView"
        )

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

            QLineEdit#pathInput {
                background-color: #FFFFFF;
                border: 1px solid #DDD9E5;
                border-radius: 9px;
                color: #292631;
                font-size: 13px;
                padding: 9px 11px;
            }

            QLineEdit#pathInput:focus {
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
            """
        )

        root = QVBoxLayout(
            self
        )

        root.setContentsMargins(
            35,
            30,
            35,
            30,
        )

        root.setSpacing(
            20
        )

        # ============================================================
        # HEADER
        # ============================================================

        title = QLabel(
            "Configuración"
        )

        title.setObjectName(
            "pageTitle"
        )

        root.addWidget(
            title
        )

        subtitle = QLabel(
            "Administra las preferencias generales de eShokFix."
        )

        subtitle.setObjectName(
            "pageSubtitle"
        )

        root.addWidget(
            subtitle
        )

        # ============================================================
        # ALMACENAMIENTO
        # ============================================================

        storage_card = QFrame()

        storage_card.setObjectName(
            "sectionCard"
        )

        storage_card.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Maximum,
        )

        storage_layout = QVBoxLayout(
            storage_card
        )

        storage_layout.setContentsMargins(
            22,
            20,
            22,
            20,
        )

        storage_layout.setSpacing(
            12
        )

        storage_title = QLabel(
            "Almacenamiento"
        )

        storage_title.setObjectName(
            "sectionTitle"
        )

        storage_layout.addWidget(
            storage_title
        )

        storage_description = QLabel(
            "Define dónde se guardarán físicamente las fotografías y "
            "evidencias de los expedientes."
        )

        storage_description.setObjectName(
            "sectionDescription"
        )

        storage_description.setWordWrap(
            True
        )

        storage_layout.addWidget(
            storage_description
        )

        storage_layout.addSpacing(
            8
        )

        evidence_label = QLabel(
            "Ruta de almacenamiento de evidencias"
        )

        evidence_label.setObjectName(
            "fieldLabel"
        )

        storage_layout.addWidget(
            evidence_label
        )

        path_layout = QHBoxLayout()

        path_layout.setSpacing(
            8
        )

        self.evidence_path_input = QLineEdit()

        self.evidence_path_input.setObjectName(
            "pathInput"
        )

        self.evidence_path_input.setPlaceholderText(
            r"C:\eShokFix\data\Evidencias"
        )

        path_layout.addWidget(
            self.evidence_path_input,
            1,
        )

        self.browse_button = QPushButton(
            "Examinar..."
        )

        self.browse_button.setObjectName(
            "browseButton"
        )

        self.browse_button.clicked.connect(
            self.browse_evidence_path
        )

        path_layout.addWidget(
            self.browse_button
        )

        storage_layout.addLayout(
            path_layout
        )

        self.status_label = QLabel(
            ""
        )

        self.status_label.setObjectName(
            "statusLabel"
        )

        self.status_label.setWordWrap(
            True
        )

        storage_layout.addWidget(
            self.status_label
        )

        buttons_layout = QHBoxLayout()

        buttons_layout.addStretch()

        self.save_button = QPushButton(
            "Guardar"
        )

        self.save_button.setObjectName(
            "saveButton"
        )

        self.save_button.clicked.connect(
            self.save_settings
        )

        buttons_layout.addWidget(
            self.save_button
        )

        storage_layout.addLayout(
            buttons_layout
        )

        root.addWidget(
            storage_card
        )

        # ============================================================
        # MONEDA
        # ============================================================

        currency_card = QFrame()
        currency_card.setObjectName("sectionCard")
        currency_card.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Maximum,
        )

        currency_layout = QVBoxLayout(currency_card)
        currency_layout.setContentsMargins(22, 20, 22, 20)
        currency_layout.setSpacing(12)

        currency_title = QLabel("Moneda y tipo de cambio")
        currency_title.setObjectName("sectionTitle")
        currency_layout.addWidget(currency_title)

        currency_description = QLabel(
            "La moneda principal de eShokFix es MXN. Configura aquí el "
            "tipo de cambio del dólar para los cobros en efectivo en USD."
        )
        currency_description.setObjectName("sectionDescription")
        currency_description.setWordWrap(True)
        currency_layout.addWidget(currency_description)

        usd_row = QHBoxLayout()
        usd_label = QLabel("1 USD equivale a")
        usd_label.setObjectName("fieldLabel")
        usd_row.addWidget(usd_label)

        self.usd_rate_input = QLineEdit()
        self.usd_rate_input.setObjectName("pathInput")
        self.usd_rate_input.setPlaceholderText("Ej. 18.50")
        self.usd_rate_input.setMaximumWidth(180)
        usd_row.addWidget(self.usd_rate_input)

        mxn_label = QLabel("MXN")
        mxn_label.setObjectName("fieldLabel")
        usd_row.addWidget(mxn_label)
        usd_row.addStretch()

        currency_layout.addLayout(usd_row)

        self.currency_status_label = QLabel("")
        self.currency_status_label.setObjectName("statusLabel")
        currency_layout.addWidget(self.currency_status_label)

        currency_buttons = QHBoxLayout()
        currency_buttons.addStretch()

        self.currency_save_button = QPushButton("Guardar")
        self.currency_save_button.setObjectName("saveButton")
        self.currency_save_button.clicked.connect(self.save_currency_settings)
        currency_buttons.addWidget(self.currency_save_button)

        currency_layout.addLayout(currency_buttons)

        root.addWidget(currency_card)

        root.addStretch()

    # ================================================================
    # LOAD SETTINGS
    # ================================================================

    def load_settings(self):
        """
        Carga la ruta de evidencias guardada.

        Si todavía no existe, propone una ubicación predeterminada
        dentro de la instalación de eShokFix.
        """

        default_path = (
            Path.cwd()
            / "data"
            / "Evidencias"
        )

        configured_path = get_setting(
            EVIDENCE_STORAGE_SETTING,
            "",
        )

        if configured_path:
            self.evidence_path_input.setText(
                configured_path
            )

            self.status_label.setText(
                "Ruta configurada."
            )

        else:
            self.evidence_path_input.setText(
                str(default_path)
            )

            self.status_label.setText(
                "Todavía no se ha guardado una ruta."
            )

        configured_rate = get_setting(
            USD_EXCHANGE_RATE_SETTING,
            "1",
        )
        self.usd_rate_input.setText(
            str(configured_rate)
        )
        self.currency_status_label.setText(
            "Tipo de cambio actual: 1 USD = " + str(configured_rate) + " MXN"
        )

    def save_currency_settings(self):
        """Guarda el tipo de cambio USD usado por el POS."""
        raw = self.usd_rate_input.text().strip().replace(",", ".")

        try:
            rate = float(raw)
        except ValueError:
            GlassMessageBox.warning(
                self,
                "Tipo de cambio inválido",
                "Captura un valor numérico para el dólar.",
            )
            return

        if rate <= 0:
            GlassMessageBox.warning(
                self,
                "Tipo de cambio inválido",
                "El tipo de cambio debe ser mayor que cero.",
            )
            return

        normalized = "{:.4f}".format(rate).rstrip("0").rstrip(".")
        set_setting(
            USD_EXCHANGE_RATE_SETTING,
            normalized,
        )

        self.usd_rate_input.setText(normalized)
        self.currency_status_label.setText(
            "Tipo de cambio guardado: 1 USD = " + normalized + " MXN"
        )

        GlassMessageBox.information(
            self,
            "Configuración guardada",
            "El tipo de cambio del dólar se actualizó correctamente.",
        )

    # ================================================================
    # BROWSE
    # ================================================================

    def browse_evidence_path(self):
        """Permite seleccionar la carpeta de almacenamiento."""

        current_path = (
            self.evidence_path_input.text().strip()
        )

        if current_path:
            path = Path(
                current_path
            )

            if path.exists():
                initial_directory = str(
                    path
                )
            else:
                initial_directory = str(
                    path.parent
                )
        else:
            initial_directory = str(
                Path.cwd()
            )

        selected_path = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta para evidencias",
            initial_directory,
        )

        if not selected_path:
            return

        self.evidence_path_input.setText(
            selected_path
        )

        self.status_label.setText(
            "Nueva ruta seleccionada. Pulsa Guardar para aplicarla."
        )

    # ================================================================
    # SAVE
    # ================================================================

    def save_settings(self):
        """Guarda y valida la ruta de almacenamiento."""

        path_text = (
            self.evidence_path_input.text().strip()
        )

        if not path_text:
            GlassMessageBox.warning(
                self,
                "Ruta obligatoria",
                "Debes seleccionar una carpeta para almacenar las evidencias.",
            )

            return

        storage_path = Path(
            path_text
        )

        try:
            storage_path.mkdir(
                parents=True,
                exist_ok=True,
            )

            if not storage_path.exists():
                raise RuntimeError(
                    "La carpeta no pudo crearse."
                )

            if not storage_path.is_dir():
                raise RuntimeError(
                    "La ruta seleccionada no corresponde a una carpeta."
                )

            set_setting(
                EVIDENCE_STORAGE_SETTING,
                str(
                    storage_path
                ),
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

        self.evidence_path_input.setText(
            str(
                storage_path
            )
        )

        self.status_label.setText(
            "Ruta de almacenamiento guardada correctamente."
        )

        GlassMessageBox.information(
            self,
            "Configuración guardada",
            (
                "La ruta de almacenamiento de evidencias "
                "se configuró correctamente."
            ),
        )