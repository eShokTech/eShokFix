from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
    QScrollArea,
)

from app.ui.components.glass_button import GlassButton
from app.views.repair_catalog_dialog import RepairCatalogDialog


class ConfigView(QWidget):
    """Panel maestro de configuración de eShokFix."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("configView")
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet(
            """
            QWidget#configView { background: transparent; }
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
            QWidget#configScrollContent { background: transparent; }
            """
        )

        root = QVBoxLayout(self)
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
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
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
                    ("🔧", "Reparaciones", "Catálogo y variantes", self.open_repair_catalog),
                    ("🛡", "Garantías", "Duración y condiciones", None),
                    ("📋", "Servicios", "Flujo y órdenes de servicio", None),
                    ("📸", "Evidencia", "Fotos y archivos del servicio", None),
                ],
            ),
            (
                "DINERO Y VENTAS",
                "Monedas, pagos y configuración económica del taller.",
                [
                    ("💰", "Dinero y monedas", "Moneda principal y tipos de cambio", None),
                    ("💳", "Pagos y caja", "Métodos de pago y movimientos", None),
                    ("🧾", "Tickets e impresión", "Formatos y copias", None),
                    ("🛒", "POS", "Comportamiento del punto de venta", None),
                ],
            ),
            (
                "NEGOCIO",
                "Información y herramientas propias de la operación comercial.",
                [
                    ("🏪", "Empresa", "Datos e identidad del taller", None),
                    ("👤", "Clientes", "Datos e historial", None),
                    ("📦", "Inventario", "Productos, categorías y costos", None),
                    ("🎁", "Promociones", "Promociones y beneficios", None),
                ],
            ),
            (
                "ACCESO Y SISTEMA",
                "Control administrativo, seguridad y mantenimiento.",
                [
                    ("👥", "Usuarios y permisos", "Roles y acciones restringidas", None),
                    ("🔐", "Seguridad", "Accesos y auditoría", None),
                    ("💾", "Sistema y respaldos", "Datos y mantenimiento", None),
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

            for index, (icon, title_text, description, action) in enumerate(buttons):
                button = GlassButton(
                    f"{icon}  {title_text}\n{description}",
                    variant=GlassButton.SECONDARY,
                )
                button.setMinimumHeight(42)
                button.setSizePolicy(
                    QSizePolicy.Policy.Expanding,
                    QSizePolicy.Policy.Fixed,
                )
                button.setProperty("config_section", title_text.lower())
                if action is not None:
                    button.clicked.connect(action)
                self.config_buttons[title_text.lower()] = button
                grid.addWidget(button, index // 4, index % 4)

            root_layout.addLayout(grid)

        root_layout.addStretch(1)
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

    def open_repair_catalog(self):
        dialog = RepairCatalogDialog(self)
        dialog.exec()
