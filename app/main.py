import sys

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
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
from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_header import GlassHeader
from app.ui.components.glass_startup import GlassStartup
from app.views.clients_view import ClientsView
from app.views.config_view import ConfigView
from app.views.login_view import LoginDialog
from app.views.services_view import ServicesView
from app.views.setup_view import SetupDialog


class PlaceholderView(AppCanvas):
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
                background: transparent;
            }

            QWidget#centralWidget {
                background: transparent;
            }

            QWidget#homePage {
                background: transparent;
            }

            QStackedWidget {
                background: transparent;
                border: none;
            }
            """
        )

        # ---------------------------------------------------------
        # AppCanvas
        # ---------------------------------------------------------
        #
        # El mismo canvas utilizado por los Visual Labs.
        #
        # Esto proporciona:
        # - degradado base
        # - atmósfera púrpura
        # - contraluz violeta
        # - iluminación blanca central
        #
        # Los componentes Glass quedan encima del canvas y pueden
        # reaccionar visualmente a él.
        # ---------------------------------------------------------

        central_widget = AppCanvas()

        central_widget.setObjectName(
            "centralWidget"
        )

        self.setCentralWidget(
            central_widget
        )

        main_layout = QVBoxLayout(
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

        # ---------------------------------------------------------
        # Glass Header
        # ---------------------------------------------------------

        self.glass_header = GlassHeader(
            central_widget
        )

        main_layout.addWidget(
            self.glass_header
        )

        # ---------------------------------------------------------
        # Contenido principal
        # ---------------------------------------------------------

        self.stack = QStackedWidget()

        self.stack.setObjectName(
            "mainStack"
        )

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

        main_layout.addWidget(
            self.stack,
            1,
        )

        # ---------------------------------------------------------
        # Navegación Glass
        # ---------------------------------------------------------
        #
        # Índices:
        # 0 Inicio
        # 1 Clientes
        # 2 Servicios
        # 3 Inventario
        # 4 Caja / POS
        # 5 Reportes
        # 6 Configuración
        #
        # Los elementos que actualmente están ocultos en GlassHeader
        # permanecen disponibles internamente para compatibilidad.
        # ---------------------------------------------------------

        for index, item in enumerate(
            self.glass_header.nav_items
        ):
            item.clicked.connect(
                lambda checked=False, i=index: (
                    self.change_page(i)
                )
            )

        self.change_page(
            0
        )

    def create_home_page(self):
        page = QWidget()

        page.setObjectName(
            "homePage"
        )

        page.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        layout = QVBoxLayout(
            page
        )

        layout.setContentsMargins(
            24,
            18,
            24,
            24,
        )

        layout.setSpacing(
            0
        )

        # Inicio queda intencionalmente limpio.
        #
        # Esta zona será posteriormente el Dashboard real:
        # indicadores, actividad, servicios pendientes, etc.
        #
        # El fondo ahora proviene directamente de AppCanvas.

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

        # ---------------------------------------------------------
        # Estado visual del nuevo header
        # ---------------------------------------------------------

        for i, item in enumerate(
            self.glass_header.nav_items
        ):
            if hasattr(
                item,
                "set_active",
            ):
                item.set_active(
                    i == index
                )

        # ---------------------------------------------------------
        # Refresco de Servicios
        # ---------------------------------------------------------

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
        # El nuevo GlassHeader todavía mantiene su control visual
        # de búsqueda independiente.
        #
        # La integración funcional del buscador Glass se hará en
        # la siguiente etapa, sin alterar el sistema de búsqueda
        # existente.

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