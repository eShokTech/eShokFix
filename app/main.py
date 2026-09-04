import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.database.migrations import run_migrations
from app.services.setup_service import is_initial_setup_completed
from app.views.clients_view import ClientsView
from app.views.login_view import LoginDialog
from app.views.services_view import ServicesView
from app.views.setup_view import SetupDialog


class PlaceholderView(QWidget):
    """Vista provisional para módulos todavía no implementados."""

    def __init__(self, title, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(35, 30, 35, 30)

        title_label = QLabel(title)
        title_label.setObjectName("pageTitle")

        message = QLabel(
            "Este módulo estará disponible próximamente."
        )
        message.setObjectName("placeholderText")

        layout.addWidget(title_label)
        layout.addSpacing(10)
        layout.addWidget(message)
        layout.addStretch()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("eShokFix")
        self.resize(1200, 750)
        self.setMinimumSize(1000, 650)

        # ============================================================
        # VENTANA PRINCIPAL
        # ============================================================

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ============================================================
        # BARRA LATERAL
        # ============================================================

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(18, 24, 18, 18)
        sidebar_layout.setSpacing(8)

        logo = QLabel("eShokFix")
        logo.setObjectName("logo")

        subtitle = QLabel("Gestión de reparaciones")
        subtitle.setObjectName("subtitle")

        sidebar_layout.addWidget(logo)
        sidebar_layout.addWidget(subtitle)
        sidebar_layout.addSpacing(25)

        # ============================================================
        # CONTENEDOR DE PÁGINAS
        # ============================================================

        self.pages = QStackedWidget()

        self.home_page = self.create_home_page()
        self.clients_page = ClientsView()
        self.services_page = ServicesView()

        self.inventory_page = PlaceholderView("Inventario")
        self.cash_page = PlaceholderView("Caja")
        self.reports_page = PlaceholderView("Reportes")
        self.settings_page = PlaceholderView("Configuración")

        self.pages.addWidget(self.home_page)
        self.pages.addWidget(self.clients_page)
        self.pages.addWidget(self.services_page)
        self.pages.addWidget(self.inventory_page)
        self.pages.addWidget(self.cash_page)
        self.pages.addWidget(self.reports_page)
        self.pages.addWidget(self.settings_page)

        # ============================================================
        # MENÚ
        # ============================================================

        menu_items = [
            ("Inicio", 0),
            ("Clientes", 1),
            ("Servicios", 2),
            ("Inventario", 3),
            ("Caja", 4),
            ("Reportes", 5),
            ("Configuración", 6),
        ]

        self.menu_buttons = []

        for text, page_index in menu_items:
            button = QPushButton(text)
            button.setObjectName("menuButton")
            button.setCursor(Qt.PointingHandCursor)

            button.clicked.connect(
                lambda checked=False, index=page_index:
                self.change_page(index)
            )

            sidebar_layout.addWidget(button)
            self.menu_buttons.append(button)

        sidebar_layout.addStretch()

        version = QLabel("eShokFix\nV0.1.0")
        version.setObjectName("version")
        sidebar_layout.addWidget(version)

        # ============================================================
        # ÁREA PRINCIPAL
        # ============================================================

        content = QFrame()
        content.setObjectName("content")

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        content_layout.addWidget(self.pages)

        # ============================================================
        # ENSAMBLAR VENTANA
        # ============================================================

        main_layout.addWidget(sidebar)
        main_layout.addWidget(content)

        # ============================================================
        # ESTILO
        # ============================================================

        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #F7F7FA;
            }

            #sidebar {
                background-color: #FFFFFF;
                border-right: 1px solid #E9E7EF;
            }

            #logo {
                color: #6C4AB6;
                font-size: 25px;
                font-weight: 700;
            }

            #subtitle {
                color: #9994A5;
                font-size: 11px;
            }

            #menuButton {
                background-color: transparent;
                border: none;
                border-radius: 10px;
                color: #5F5A68;
                font-size: 14px;
                text-align: left;
                padding: 11px 14px;
            }

            #menuButton:hover {
                background-color: #F3EFFB;
                color: #6C4AB6;
            }

            #menuButton:pressed {
                background-color: #E9DFF8;
            }

            #version {
                color: #AAA5B3;
                font-size: 11px;
                padding-left: 14px;
            }

            #content {
                background-color: #F7F7FA;
            }

            #pageTitle {
                color: #292631;
                font-size: 26px;
                font-weight: 700;
            }

            #placeholderText {
                color: #898391;
                font-size: 14px;
            }

            #welcome {
                color: #292631;
                font-size: 22px;
                font-weight: 600;
            }

            #description {
                color: #898391;
                font-size: 13px;
            }

            #card {
                background-color: #FFFFFF;
                border: 1px solid #ECEAF0;
                border-radius: 14px;
                min-height: 105px;
            }

            #cardNumber {
                color: #6C4AB6;
                font-size: 27px;
                font-weight: 700;
            }

            #cardText {
                color: #77717F;
                font-size: 12px;
            }

            #sectionTitle {
                color: #292631;
                font-size: 17px;
                font-weight: 600;
                margin-top: 8px;
            }

            #recent {
                background-color: #FFFFFF;
                border: 1px solid #ECEAF0;
                border-radius: 14px;
            }

            #repairItem {
                color: #5F5A68;
                font-size: 13px;
                padding: 8px;
                border-bottom: 1px solid #F0EEF3;
            }
            """
        )

        self.change_page(0)

    def create_home_page(self):
        """Crea la pantalla de inicio."""

        page = QWidget()

        content_layout = QVBoxLayout(page)
        content_layout.setContentsMargins(35, 30, 35, 30)
        content_layout.setSpacing(20)

        # ============================================================
        # ENCABEZADO
        # ============================================================

        header = QHBoxLayout()

        title = QLabel("Inicio")
        title.setObjectName("pageTitle")

        search = QLabel("Buscar cliente, equipo o folio...")
        search.setObjectName("searchBox")

        header.addWidget(title)
        header.addStretch()
        header.addWidget(search)

        content_layout.addLayout(header)

        # ============================================================
        # BIENVENIDA
        # ============================================================

        welcome = QLabel("Bienvenido a eShokFix")
        welcome.setObjectName("welcome")

        content_layout.addWidget(welcome)

        description = QLabel(
            "Administra tus reparaciones, clientes y equipos "
            "desde un solo lugar."
        )
        description.setObjectName("description")

        content_layout.addWidget(description)

        content_layout.addSpacing(10)

        # ============================================================
        # TARJETAS
        # ============================================================

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(18)

        cards = [
            ("12", "Equipos recibidos"),
            ("4", "En reparación"),
            ("3", "Listos para entregar"),
        ]

        for number, text in cards:
            card = QFrame()
            card.setObjectName("card")

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(22, 20, 22, 20)

            number_label = QLabel(number)
            number_label.setObjectName("cardNumber")

            text_label = QLabel(text)
            text_label.setObjectName("cardText")

            card_layout.addWidget(number_label)
            card_layout.addWidget(text_label)

            cards_layout.addWidget(card)

        content_layout.addLayout(cards_layout)

        # ============================================================
        # ACTIVIDAD RECIENTE
        # ============================================================

        recent_title = QLabel("Reparaciones recientes")
        recent_title.setObjectName("sectionTitle")

        content_layout.addWidget(recent_title)

        recent = QFrame()
        recent.setObjectName("recent")

        recent_layout = QVBoxLayout(recent)
        recent_layout.setContentsMargins(20, 15, 20, 15)
        recent_layout.setSpacing(10)

        repairs = [
            "ORD-00031    iPhone 13          En reparación",
            "ORD-00030    Galaxy A16         Listo",
            "ORD-00029    Moto G             Diagnóstico",
        ]

        for repair in repairs:
            repair_label = QLabel(repair)
            repair_label.setObjectName("repairItem")
            recent_layout.addWidget(repair_label)

        content_layout.addWidget(recent)
        content_layout.addStretch()

        return page

    def change_page(self, index):
        """Cambia la página visible."""

        self.pages.setCurrentIndex(index)

        if index == 2:
            self.services_page.load_orders()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # ============================================================
    # INICIO DEL PROGRAMA
    # ============================================================

    run_migrations()

    # ============================================================
    # CONFIGURACIÓN INICIAL
    # ============================================================

    if not is_initial_setup_completed():
        setup = SetupDialog()

        if setup.exec() != SetupDialog.Accepted:
            sys.exit(0)

    # ============================================================
    # INICIO DE SESIÓN
    # ============================================================

    login = LoginDialog()

    if login.exec() != LoginDialog.Accepted:
        sys.exit(0)

    # ============================================================
    # VENTANA PRINCIPAL
    # ============================================================

    window = MainWindow()
    window.current_user = login.authenticated_user
    window.show()

    sys.exit(app.exec())