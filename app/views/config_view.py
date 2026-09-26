from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFileDialog,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
    QScrollArea,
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
from app.ui.components.glass_button import GlassButton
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
        # ============================================================
        # CONFIGURACIÓN · PANEL PRINCIPAL
        # ============================================================
        #
        # Esta vista es deliberadamente un mapa visual completo.
        # Cada GlassButton representa un apartado independiente de
        # configuración. Las acciones se irán conectando por módulo,
        # sin volver a rediseñar esta pantalla.
        #

        self.setStyleSheet(
            """
            QWidget#configView {
                background: transparent;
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

            QScrollArea#configScroll {
                background: transparent;
                border: none;
            }

            QWidget#configScrollContent {
                background: transparent;
            }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(8)

        title = QLabel("Configuración")
        title.setObjectName("pageTitle")
        root.addWidget(title)

        subtitle = QLabel(
            "Administra desde un solo lugar todo lo que define "
            "el funcionamiento del taller."
        )
        subtitle.setObjectName("pageSubtitle")
        root.addWidget(subtitle)

        root.addSpacing(16)

        scroll = QScrollArea()
        scroll.setObjectName("configScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        content.setObjectName("configScrollContent")

        grid = QGridLayout(content)
        grid.setContentsMargins(2, 2, 12, 12)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)

        # ------------------------------------------------------------
        # Mapa completo de configuración.
        # ------------------------------------------------------------
        #
        # El texto secundario es parte del diseño: permite identificar
        # rápidamente qué contiene cada apartado sin abrirlo.
        #
        sections = [
            (
                "🏪  EMPRESA",
                "Datos del taller, identidad, logo e información general",
            ),
            (
                "💰  DINERO Y MONEDAS",
                "Moneda principal, monedas aceptadas y tipo de cambio",
            ),
            (
                "💳  PAGOS Y CAJA",
                "Métodos de pago, movimientos y reglas de caja",
            ),
            (
                "🔧  REPARACIONES",
                "Catálogo de reparaciones y variantes",
            ),
            (
                "🛡  GARANTÍAS",
                "Reglas, duración, condiciones y aplicación",
            ),
            (
                "📋  SERVICIOS Y ÓRDENES",
                "Políticas, flujo, estados y comportamiento del servicio",
            ),
            (
                "🧾  TICKETS E IMPRESIÓN",
                "Formatos 58 mm, 80 mm, carta y copias",
            ),
            (
                "📦  INVENTARIO",
                "Productos, categorías, costos y reglas de inventario",
            ),
            (
                "🛒  POS Y RENTABILIDAD",
                "Venta, costos directos y configuración técnica",
            ),
            (
                "👤  CLIENTES",
                "Datos, historial y comportamiento del cliente",
            ),
            (
                "🎁  FIDELIDAD Y PROMOCIONES",
                "Beneficios, promociones, vigencias y restricciones",
            ),
            (
                "👥  USUARIOS Y PERMISOS",
                "Usuarios, roles y acciones restringidas",
            ),
            (
                "🔐  SEGURIDAD Y AUDITORÍA",
                "Accesos, acciones sensibles y registro de cambios",
            ),
            (
                "📸  EVIDENCIA Y ALMACENAMIENTO",
                "Fotografías, evidencias y ubicación de archivos",
            ),
            (
                "💾  SISTEMA Y RESPALDOS",
                "Base de datos, respaldos y mantenimiento del sistema",
            ),
        ]

        self.config_buttons = {}

        for index, (title_text, description) in enumerate(sections):
            button = GlassButton(
                f"{title_text}\n{description}",
                variant=GlassButton.SECONDARY,
            )
            button.setMinimumHeight(112)
            button.setMaximumHeight(132)
            button.setSizePolicy(
                QSizePolicy.Policy.Expanding,
                QSizePolicy.Policy.Expanding,
            )
            button.setCursor(Qt.CursorShape.PointingHandCursor)

            # Identificador estable para conectar cada apartado después.
            key = title_text.split("  ", 1)[-1].lower()
            button.setProperty("config_section", key)

            row = index // 3
            column = index % 3
            grid.addWidget(button, row, column)
            self.config_buttons[key] = button

        # Reparaciones es el primer apartado que ya tiene contenido
        # funcional construido. Los demás quedan visualmente listos.
        repair_key = "reparaciones"
        self.config_buttons[repair_key].clicked.connect(
            self.open_repair_catalog
        )

        scroll.setWidget(content)
        root.addWidget(scroll, 1)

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
