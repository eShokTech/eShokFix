import sys

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont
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
from app.services.search_service import (
    RESULT_CLIENT,
    RESULT_DEVICE,
    RESULT_SERVICE_ORDER,
    search,
)
from app.services.setup_service import is_initial_setup_completed
from app.services.ui_adaptation_service import UIAdaptationService
from app.ui.components.glass_startup import GlassStartup
from app.views.clients_view import ClientsView
from app.views.config_view import ConfigView
from app.views.login_view import LoginDialog
from app.views.services_view import ServicesView
from app.views.setup_view import SetupDialog


class PlaceholderView(QWidget):
    def __init__(
        self,
        title: str,
        parent=None,
    ):
        super().__init__(parent)

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            30,
            30,
            30,
            30,
        )

        label = QLabel(
            title
        )

        font = QFont()

        font.setPointSize(
            24
        )

        font.setBold(
            True
        )

        label.setFont(
            font
        )

        layout.addWidget(
            label
        )

        layout.addStretch()


class SearchResultItem(QFrame):
    def __init__(
        self,
        result,
        parent=None,
    ):
        super().__init__(parent)

        self.result = result

        self.setObjectName(
            "searchResultItem"
        )

        self.setStyleSheet(
            """
            QFrame#searchResultItem {
                background: white;
                border: 1px solid #E8E4EF;
                border-radius: 10px;
            }

            QFrame#searchResultItem:hover {
                background: #FAF8FF;
                border: 1px solid #D8CFF0;
            }

            QLabel {
                border: none;
                background: transparent;
            }

            QLabel#resultTitle {
                color: #302B38;
                font-size: 13px;
                font-weight: 700;
            }

            QLabel#resultSubtitle {
                color: #817B89;
                font-size: 11px;
            }
            """
        )

        layout = QVBoxLayout(
            self
        )

        layout.setContentsMargins(
            12,
            9,
            12,
            9,
        )

        layout.setSpacing(
            2
        )

        title = QLabel(
            self._get_title()
        )

        title.setObjectName(
            "resultTitle"
        )

        subtitle = QLabel(
            self._get_subtitle()
        )

        subtitle.setObjectName(
            "resultSubtitle"
        )

        layout.addWidget(
            title
        )

        layout.addWidget(
            subtitle
        )

    def _get_title(self):
        data = self.result

        if isinstance(
            data,
            dict,
        ):
            return str(
                data.get("title")
                or data.get("name")
                or data.get("folio")
                or "Resultado"
            )

        return str(
            data
        )

    def _get_subtitle(self):
        data = self.result

        if isinstance(
            data,
            dict,
        ):
            return str(
                data.get("subtitle")
                or data.get("description")
                or data.get("phone")
                or ""
            )

        return ""


class SearchSectionTitle(QLabel):
    def __init__(
        self,
        title: str,
        parent=None,
    ):
        super().__init__(
            title,
            parent,
        )

        self.setObjectName(
            "searchSectionTitle"
        )

        self.setStyleSheet(
            """
            QLabel#searchSectionTitle {
                color: #6C4AB6;
                font-size: 11px;
                font-weight: 700;
                padding-top: 8px;
                padding-bottom: 4px;
            }
            """
        )


class GlobalSearchResults(QWidget):
    def __init__(
        self,
        parent=None,
    ):
        super().__init__(
            parent
        )

        self.setObjectName(
            "globalSearchResults"
        )

        self.layout = QVBoxLayout(
            self
        )

        self.layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.layout.setSpacing(
            4
        )

        self.layout.addStretch()

    def clear_results(self):
        while self.layout.count():
            item = self.layout.takeAt(
                0
            )

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

    def set_results(
        self,
        results,
    ):
        self.clear_results()

        grouped = {
            RESULT_CLIENT: [],
            RESULT_DEVICE: [],
            RESULT_SERVICE_ORDER: [],
        }

        for result in results:
            result_type = (
                result.get("type")
                if isinstance(
                    result,
                    dict,
                )
                else None
            )

            if result_type in grouped:
                grouped[
                    result_type
                ].append(
                    result
                )

        labels = {
            RESULT_CLIENT: "CLIENTES",
            RESULT_DEVICE: "EQUIPOS",
            RESULT_SERVICE_ORDER: "SERVICIOS",
        }

        for result_type, items in grouped.items():
            if not items:
                continue

            self.layout.addWidget(
                SearchSectionTitle(
                    labels.get(
                        result_type,
                        "RESULTADOS",
                    )
                )
            )

            for result in items:
                self.layout.addWidget(
                    SearchResultItem(
                        result
                    )
                )

        self.layout.addStretch()


class MainWindow(QMainWindow):
    def __init__(
        self,
        parent=None,
    ):
        super().__init__(
            parent
        )

        self.setWindowTitle(
            "eShokFix"
        )

        self.setObjectName(
            "mainWindow"
        )

        screen_info = (
            UIAdaptationService.get_screen_info()
        )

        initial_width, initial_height = (
            UIAdaptationService.get_initial_window_size()
        )

        self.setMinimumSize(
            min(
                900,
                screen_info.available_width,
            ),
            min(
                600,
                screen_info.available_height,
            ),
        )

        self.resize(
            min(
                initial_width,
                screen_info.available_width,
            ),
            min(
                initial_height,
                screen_info.available_height,
            ),
        )

        self.ui_profile = (
            UIAdaptationService.get_profile()
        )

        self.current_user = None

        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet(
            """
            QMainWindow#mainWindow {
                background: #F7F7FA;
            }

            QWidget#centralWidget {
                background: #F7F7FA;
            }

            QFrame#sidebar {
                background: #FFFFFF;
                border-right: 1px solid #E9E6EF;
            }

            QLabel#appTitle {
                color: #302B38;
                font-size: 21px;
                font-weight: 800;
            }

            QLabel#appSubtitle {
                color: #8B8592;
                font-size: 11px;
            }

            QPushButton#menuButton {
                background: transparent;
                color: #625C69;
                border: none;
                border-radius: 9px;
                text-align: left;
                padding: 10px 13px;
                font-size: 12px;
                font-weight: 600;
            }

            QPushButton#menuButton:hover {
                background: #F4F0FB;
                color: #6C4AB6;
            }

            QPushButton#menuButton:checked {
                background: #EEE9F8;
                color: #6C4AB6;
                font-weight: 700;
            }

            QFrame#topBar {
                background: #FFFFFF;
                border-bottom: 1px solid #E9E6EF;
            }

            QLineEdit#globalSearch {
                background: #F7F5FA;
                border: 1px solid #E6E1EC;
                border-radius: 9px;
                color: #302B38;
                padding: 9px 12px;
                font-size: 12px;
            }

            QLineEdit#globalSearch:focus {
                border: 1px solid #BBA8E8;
                background: #FFFFFF;
            }

            QLabel#userLabel {
                color: #625C69;
                font-size: 11px;
                font-weight: 600;
            }

            QFrame#searchResultsFrame {
                background: #FFFFFF;
                border: 1px solid #E6E1EC;
                border-radius: 10px;
            }
            """
        )

        central_widget = QWidget()

        central_widget.setObjectName(
            "centralWidget"
        )

        self.setCentralWidget(
            central_widget
        )

        main_layout = QHBoxLayout(
            central_widget
        )

        main_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        main_layout.setSpacing(
            0
        )

        sidebar = self.create_sidebar()

        main_layout.addWidget(
            sidebar
        )

        right_layout = QVBoxLayout()

        right_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        right_layout.setSpacing(
            0
        )

        top_bar = self.create_top_bar()

        right_layout.addWidget(
            top_bar
        )

        self.stack = QStackedWidget()

        self.home_page = (
            self.create_home_page()
        )

        self.clients_page = (
            ClientsView()
        )

        self.services_page = (
            ServicesView()
        )

        self.inventory_page = (
            PlaceholderView(
                "Inventario"
            )
        )

        self.cash_page = (
            PlaceholderView(
                "Caja"
            )
        )

        self.reports_page = (
            PlaceholderView(
                "Reportes"
            )
        )

        self.settings_page = (
            ConfigView()
        )

        self.stack.addWidget(
            self.home_page
        )

        self.stack.addWidget(
            self.clients_page
        )

        self.stack.addWidget(
            self.services_page
        )

        self.stack.addWidget(
            self.inventory_page
        )

        self.stack.addWidget(
            self.cash_page
        )

        self.stack.addWidget(
            self.reports_page
        )

        self.stack.addWidget(
            self.settings_page
        )

        right_layout.addWidget(
            self.stack
        )

        main_layout.addLayout(
            right_layout,
            1,
        )

    def create_sidebar(self):
        sidebar = QFrame()

        sidebar.setObjectName(
            "sidebar"
        )

        sidebar.setFixedWidth(
            190
        )

        layout = QVBoxLayout(
            sidebar
        )

        layout.setContentsMargins(
            14,
            20,
            14,
            14,
        )

        layout.setSpacing(
            5
        )

        title = QLabel(
            "eShokFix"
        )

        title.setObjectName(
            "appTitle"
        )

        subtitle = QLabel(
            "Gestión de servicio técnico"
        )

        subtitle.setObjectName(
            "appSubtitle"
        )

        layout.addWidget(
            title
        )

        layout.addWidget(
            subtitle
        )

        layout.addSpacing(
            20
        )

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

        for text, index in menu_items:
            button = QPushButton(
                text
            )

            button.setObjectName(
                "menuButton"
            )

            button.setCheckable(
                True
            )

            button.clicked.connect(
                lambda checked=False, i=index: (
                    self.change_page(i)
                )
            )

            layout.addWidget(
                button
            )

            self.menu_buttons.append(
                button
            )

        layout.addStretch()

        if self.menu_buttons:
            self.menu_buttons[0].setChecked(
                True
            )

        return sidebar

    def create_top_bar(self):
        top_bar = QFrame()

        top_bar.setObjectName(
            "topBar"
        )

        top_layout = QHBoxLayout(
            top_bar
        )

        top_layout.setContentsMargins(
            16,
            10,
            16,
            10,
        )

        top_layout.setSpacing(
            10
        )

        from PySide6.QtWidgets import QLineEdit

        self.global_search = QLineEdit()

        self.global_search.setObjectName(
            "globalSearch"
        )

        self.global_search.setPlaceholderText(
            "Buscar clientes, equipos, servicios..."
        )

        self.global_search.textChanged.connect(
            self.handle_global_search
        )

        top_layout.addWidget(
            self.global_search,
            1,
        )

        self.user_label = QLabel(
            "Usuario"
        )

        self.user_label.setObjectName(
            "userLabel"
        )

        top_layout.addWidget(
            self.user_label
        )

        return top_bar

    def create_home_page(self):
        page = QWidget()

        layout = QVBoxLayout(
            page
        )

        layout.setContentsMargins(
            30,
            30,
            30,
            30,
        )

        title = QLabel(
            "Inicio"
        )

        title.setStyleSheet(
            """
            QLabel {
                color: #302B38;
                font-size: 26px;
                font-weight: 700;
            }
            """
        )

        subtitle = QLabel(
            "Panel principal de eShokFix."
        )

        subtitle.setStyleSheet(
            """
            QLabel {
                color: #898391;
                font-size: 13px;
            }
            """
        )

        layout.addWidget(
            title
        )

        layout.addWidget(
            subtitle
        )

        layout.addStretch()

        return page

    def change_page(
        self,
        index: int,
    ):
        if index < 0:
            return

        if index >= self.stack.count():
            return

        self.stack.setCurrentIndex(
            index
        )

        for i, button in enumerate(
            self.menu_buttons
        ):
            button.setChecked(
                i == index
            )

        if index == 2:
            if hasattr(
                self.services_page,
                "refresh",
            ):
                self.services_page.refresh()

    def handle_global_search(
        self,
        text: str,
    ):
        text = (
            text or ""
        ).strip()

        if not text:
            return

        try:
            results = search(
                text
            )

        except Exception:
            return

        # La búsqueda global conserva su comportamiento actual.
        # Los resultados son procesados por el servicio de búsqueda.
        return results


if __name__ == "__main__":
    app = QApplication(
        sys.argv
    )

    # -------------------------------------------------------------
    # Identidad de la aplicación
    # -------------------------------------------------------------

    app.setApplicationName(
        "eShokFix"
    )

    app.setApplicationDisplayName(
        "eShokFix"
    )

    # -------------------------------------------------------------
    # Durante el arranque todavía no existe la ventana principal.
    # Evitamos que Qt termine la aplicación cuando el splash
    # desaparece antes de que aparezca Login/MainWindow.
    # -------------------------------------------------------------

    app.setQuitOnLastWindowClosed(
        False
    )

    splash = GlassStartup()

    def continue_startup():
        run_migrations()

        if not is_initial_setup_completed():
            setup = SetupDialog()

            if (
                setup.exec()
                != SetupDialog.Accepted
            ):
                app.quit()
                return

        login = LoginDialog()

        if (
            login.exec()
            != LoginDialog.Accepted
        ):
            app.quit()
            return

        window = MainWindow()

        window.current_user = (
            login.authenticated_user
        )

        window.show()

        # Mantener referencia mientras vive la aplicación.
        app.main_window = window

        # Ya existe la ventana principal.
        # Restauramos el comportamiento normal de Qt.
        app.setQuitOnLastWindowClosed(
            True
        )

    # -------------------------------------------------------------
    # IMPORTANTE:
    #
    # GlassStartup emite finished mientras todavía está terminando
    # su cierre. Si abrimos Login directamente desde esta señal,
    # el Splash todavía puede permanecer como ventana superior.
    #
    # Dejamos que Qt termine primero el ciclo de cierre del Splash
    # y abrimos Login en el siguiente ciclo del event loop.
    # -------------------------------------------------------------

    splash.finished.connect(
        lambda: QTimer.singleShot(
            0,
            continue_startup,
        )
    )

    splash.show()

    splash.start()

    sys.exit(
        app.exec()
    )