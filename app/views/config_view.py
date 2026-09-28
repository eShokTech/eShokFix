from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_button import GlassButton
from app.views.repair_catalog_dialog import RepairCatalogView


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

        header.addStretch()

        root.addLayout(header)

        title_label = QLabel(title)
        title_label.setObjectName("pageTitle")
        root.addWidget(title_label)

        subtitle = QLabel(description)
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(subtitle)

        root.addSpacing(12)

        card = QFrame()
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


class ConfigView(QWidget):
    """Panel maestro de configuración de eShokFix.

    La configuración vive dentro de la ventana principal. Cada botón
    abre su propia página interna y puede regresar al panel maestro.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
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

            QFrame#configSectionCard {
                background: rgba(255, 255, 255, 150);
                border: 1px solid rgba(255, 255, 255, 190);
                border-radius: 24px;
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
        self.pages.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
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

        if key == "reparaciones":
            if key not in self._pages:
                page = RepairCatalogView()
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

        effect = self.pages.graphicsEffect()
        if not isinstance(effect, QGraphicsOpacityEffect):
            effect = QGraphicsOpacityEffect(self.pages)
            self.pages.setGraphicsEffect(effect)

        effect.setOpacity(1.0)

        fade_out = QPropertyAnimation(effect, b"opacity", self)
        fade_out.setDuration(140)
        fade_out.setStartValue(1.0)
        fade_out.setEndValue(0.0)
        fade_out.setEasingCurve(QEasingCurve.Type.InCubic)

        fade_in = QPropertyAnimation(effect, b"opacity", self)
        fade_in.setDuration(220)
        fade_in.setStartValue(0.0)
        fade_in.setEndValue(1.0)
        fade_in.setEasingCurve(QEasingCurve.Type.OutCubic)

        def finish():
            self.pages.setCurrentWidget(target)
            fade_in.start()

        fade_out.finished.connect(finish)

        self._fade_out = fade_out
        self._fade_in = fade_in
        fade_out.start()
