from PySide6.QtCore import Qt, Signal, QSettings
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.services.permission_service import has_permission
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_message_box import GlassMessageBox
from app.views.repair_catalog_dialog import RepairCatalogView
from app.views.warranty_config_view import WarrantyConfigView
from app.views.audit_view import AuditView
from app.views.promotion_config_view import PromotionConfigView
from app.views.ticket_config_view import TicketConfigView
from app.views.commercial_rule_config_view import CommercialRuleConfigView
from app.views.user_management_view import UserManagementView


class ConfigSectionPage(QWidget):
    back_requested = Signal()

    def __init__(self, title, description, parent=None):
        super().__init__(parent)
        self.setObjectName("configSectionPage")

        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(12)

        back = GlassButton(
            "← Regresar",
            variant=GlassButton.GHOST,
        )
        back.setObjectName("configBackButton")
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title_label = QLabel(title)
        title_label.setObjectName("pageTitle")
        subtitle = QLabel(description)
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        title_box.addWidget(title_label)
        title_box.addWidget(subtitle)

        header.addLayout(title_box, 1)
        root.addLayout(header)

        root.addSpacing(12)

        card = GlassCard(radius=24, shadow=True, tint="soft")
        card.setObjectName("configSectionCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(26, 24, 26, 24)
        card_layout.setSpacing(8)

        section_label = QLabel(title.upper())
        section_label.setObjectName("sectionTitle")
        card_layout.addWidget(section_label)

        message = QLabel(
            "Este apartado ya está integrado dentro de eShokFix. "
            "Aquí vivirá toda la configuración relacionada con esta sección."
        )
        message.setObjectName("sectionDescription")
        message.setWordWrap(True)
        card_layout.addWidget(message)

        card_layout.addStretch()

        root.addWidget(card, 1)



class InventorySettingsPage(QWidget):
    """Preferencias reales del catálogo y de los movimientos manuales."""

    back_requested = Signal()

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or {}
        self.settings = QSettings("eShokTech", "eShokFix")
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)
        title_box = QVBoxLayout()
        title = QLabel("Configuración de inventario")
        title.setStyleSheet("color:#292631;font-size:25px;font-weight:800;")
        subtitle = QLabel("Define cómo se muestra el catálogo y cómo se confirman los movimientos manuales.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#898391;font-size:12px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)
        root.addLayout(header)

        card = GlassCard(radius=22, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)

        self.show_prices = QCheckBox("Mostrar columnas de costo y precio de venta en Productos")
        self.show_prices.setChecked(self.settings.value("inventory/show_cost_price_columns", True, type=bool))
        self.show_prices.setToolTip("Oculta o muestra las dos columnas comerciales del catálogo.")
        self.confirm_movements = QCheckBox("Pedir confirmación antes de registrar entradas, salidas o ajustes")
        self.confirm_movements.setChecked(self.settings.value("inventory/confirm_manual_movements", True, type=bool))
        self.confirm_movements.setToolTip("Ayuda a evitar movimientos manuales accidentales.")
        self.low_stock_alert = QCheckBox("Mostrar aviso de stock bajo al abrir Productos")
        self.low_stock_alert.setChecked(self.settings.value("inventory/low_stock_alert", True, type=bool))
        self.low_stock_alert.setToolTip("Muestra una alerta una sola vez por sesión si algún artículo rebasa su mínimo configurado.")
        for checkbox in (self.show_prices, self.confirm_movements, self.low_stock_alert):
            checkbox.setStyleSheet("""
                QCheckBox { color:#342B3D; font-size:13px; spacing:10px; padding:8px; }
                QCheckBox::indicator { width:18px; height:18px; }
                QCheckBox::indicator:checked { background:#8B58C7; border:1px solid #8B58C7; border-radius:5px; }
                QCheckBox::indicator:unchecked { background:white; border:1px solid #CFC3DC; border-radius:5px; }
            """)
            layout.addWidget(checkbox)

        note = QLabel("Estas preferencias se guardan en esta computadora y no alteran existencias ni movimientos históricos.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#82778F;font-size:11px;")
        layout.addWidget(note)
        root.addWidget(card)
        root.addStretch(1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        save = GlassButton("Guardar preferencias", variant=GlassButton.PRIMARY)
        save.clicked.connect(self._save)
        save.setEnabled(has_permission(self.user, "settings.inventory.edit"))
        footer.addWidget(save)
        root.addLayout(footer)

    def _save(self):
        if not has_permission(self.user, "settings.inventory.edit"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar la configuración de inventario.")
            return
        self.settings.setValue("inventory/show_cost_price_columns", self.show_prices.isChecked())
        self.settings.setValue("inventory/confirm_manual_movements", self.confirm_movements.isChecked())
        self.settings.setValue("inventory/low_stock_alert", self.low_stock_alert.isChecked())
        self.settings.sync()
        GlassMessageBox.information(
            self, "Configuración guardada",
            "Las preferencias se guardaron y se aplicarán al volver a Productos."
        )
        self.back_requested.emit()


class ConfigView(QWidget):
    """Panel maestro de configuración de eShokFix.

    La configuración vive dentro de la ventana principal. Cada botón
    abre su propia página interna y puede regresar al panel maestro.
    """

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        # Conservamos la ventana principal para abrir módulos operativos
        # desde accesos de configuración sin duplicar vistas ni datos.
        self.main_window = parent
        self.user = user or {}
        self.setObjectName("configView")
        self._pages = {}
        self._build_ui()

    def _build_ui(self):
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

            QLabel#sectionTitle {
                color: #5f5869;
                font-size: 12px;
                font-weight: 700;
                letter-spacing: 1px;
            }

            QLabel#sectionDescription {
                color: #9a94a1;
                font-size: 11px;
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
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.pages = QStackedWidget()
        self.pages.setObjectName("configPages")
        self.pages.setStyleSheet(
            "QStackedWidget#configPages { background: transparent; border: none; }"
        )
        root.addWidget(self.pages)

        self.overview_page = self._build_overview_page()
        self.pages.addWidget(self.overview_page)

    def _build_overview_page(self):
        page = QWidget()
        root = QVBoxLayout(page)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(8)

        title = QLabel("Configuración")
        title.setObjectName("pageTitle")
        root.addWidget(title)

        subtitle = QLabel(
            "Administra desde un solo lugar todo lo que define el funcionamiento del taller."
        )
        subtitle.setObjectName("pageSubtitle")
        root.addWidget(subtitle)
        root.addSpacing(14)

        scroll = QScrollArea()
        scroll.setObjectName("configScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()
        content.setObjectName("configScrollContent")
        root_layout = QVBoxLayout(content)
        root_layout.setContentsMargins(2, 2, 12, 12)
        root_layout.setSpacing(22)

        self.config_buttons = {}

        sections = [
            (
                "OPERACIÓN",
                "Configuraciones que afectan el trabajo diario del taller.",
                [
                    ("🔧", "Reparaciones", "Catálogo y variantes"),
                    ("🛡", "Garantías", "Duración y condiciones"),
                    ("📋", "Servicios", "Flujo y órdenes de servicio"),
                    ("📸", "Evidencia", "Fotos y archivos del servicio"),
                ],
            ),
            (
                "DINERO Y VENTAS",
                "Monedas, pagos y configuración económica del taller.",
                [
                    ("💰", "Dinero y monedas", "Moneda principal y tipos de cambio"),
                    ("💳", "Pagos y caja", "Métodos de pago y movimientos"),
                    ("🧾", "Tickets e impresión", "Formatos y copias"),
                    ("🛒", "POS", "Comportamiento del punto de venta"),
                ],
            ),
            (
                "NEGOCIO",
                "Información y herramientas propias de la operación comercial.",
                [
                    ("🏪", "Empresa", "Datos e identidad del taller"),
                    ("👤", "Clientes", "Datos e historial"),
                    ("❤️", "Fidelidad", "Beneficios para clientes"),
                    ("💳", "Créditos", "Ventas y saldos a crédito"),
                    ("📦", "Inventario", "Productos, categorías y costos"),
                    ("🎁", "Promociones", "Promociones y beneficios"),
                ],
            ),
            (
                "ACCESO Y SISTEMA",
                "Control administrativo, seguridad y mantenimiento.",
                [
                    ("👥", "Usuarios y permisos", "Roles y acciones restringidas"),
                    ("🔐", "Seguridad", "Accesos y auditoría"),
                    ("💾", "Sistema y respaldos", "Datos y mantenimiento"),
                ],
            ),
        ]

        for section_title, section_description, buttons in sections:
            header = QVBoxLayout()
            header.setSpacing(2)

            label = QLabel(section_title)
            label.setObjectName("sectionTitle")
            header.addWidget(label)

            desc = QLabel(section_description)
            desc.setObjectName("sectionDescription")
            header.addWidget(desc)

            root_layout.addLayout(header)

            grid = QGridLayout()
            grid.setHorizontalSpacing(12)
            grid.setVerticalSpacing(12)

            for index, (icon, title_text, description) in enumerate(buttons):
                button = GlassButton(
                    f"{icon}  {title_text}\n{description}",
                    variant=GlassButton.SECONDARY,
                )
                button.setMinimumHeight(42)
                button.setSizePolicy(
                    QSizePolicy.Policy.Expanding,
                    QSizePolicy.Policy.Fixed,
                )
                button.setProperty(
                    "config_section",
                    title_text.lower(),
                )
                button.clicked.connect(
                    lambda checked=False, title=title_text, desc=description:
                    self.open_section(title, desc)
                )

                self.config_buttons[title_text.lower()] = button
                grid.addWidget(button, index // 4, index % 4)

            root_layout.addLayout(grid)

        root_layout.addStretch(1)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        return page

    def open_section(self, title, description):
        key = title.lower()

        if key == "inventario":
            if key not in self._pages:
                page = InventorySettingsPage(user=self.user)
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]
            self._switch_to(target)
            return

        if key == "garantías":
            if key not in self._pages:
                page = WarrantyConfigView(user=self.user)
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]

        elif key == "seguridad":
            if key not in self._pages:
                page = AuditView(user=self.user)
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]

        elif key == "tickets e impresión":
            if key not in self._pages:
                page = TicketConfigView(user=self.user)
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]

        elif key == "fidelidad":
            if key not in self._pages:
                page = CommercialRuleConfigView("fidelity", user=self.user)
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]

        elif key == "créditos":
            if key not in self._pages:
                page = CommercialRuleConfigView("credit", user=self.user)
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]

        elif key == "usuarios y permisos":
            if not has_permission(self.user, "users.manage"):
                GlassMessageBox.warning(
                    self,
                    "Acceso restringido",
                    "Solo acceso con permiso de administrador.",
                )
                return
            if key not in self._pages:
                page = UserManagementView(current_user=self.user)
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]

        elif key == "promociones":
            if key not in self._pages:
                page = PromotionConfigView(user=self.user)
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]

        elif key == "reparaciones":
            if key not in self._pages:
                page = RepairCatalogView(user=self.user)
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]
        else:
            if key not in self._pages:
                page = ConfigSectionPage(
                    title,
                    description,
                )
                page.back_requested.connect(self.show_overview)
                self._pages[key] = page
                self.pages.addWidget(page)
            target = self._pages[key]

        self._switch_to(target)

    def show_overview(self):
        self._switch_to(self.overview_page)

    def _switch_to(self, target):
        current = self.pages.currentWidget()

        if current is target:
            return

        # Cambio inmediato y estable. La animación de opacidad sobre el
        # QStackedWidget disparaba repaints simultáneos en GlassUI y
        # provocaba los errores QPainter vistos durante la navegación.
        self.pages.setCurrentWidget(target)
