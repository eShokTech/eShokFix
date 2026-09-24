import sys

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QGraphicsOpacityEffect,
    QPushButton,
    QScrollArea,
    QSizePolicy,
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
from app.views.clients_view import ClientsView
from app.views.login_view import LoginDialog
from app.views.services_view import ServicesView
from app.views.setup_view import SetupDialog
from app.services.valora_bridge import ValoraWorkspace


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


class SearchResultItem(QFrame):
    """Elemento visual individual de un resultado de búsqueda."""

    clicked = Signal(object)

    def __init__(self, result, parent=None):
        super().__init__(parent)

        self.result = result
        self.setObjectName("searchResultItem")
        self.setCursor(Qt.PointingHandCursor)

        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed,
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            10,
            8,
            10,
            8,
        )
        layout.setSpacing(2)

        title = QLabel(result.title)
        title.setObjectName("searchResultTitle")
        title.setWordWrap(False)
        title.setAttribute(
            Qt.WA_TransparentForMouseEvents
        )

        layout.addWidget(title)

        subtitle_text = result.subtitle.strip()

        if subtitle_text:
            subtitle = QLabel(subtitle_text)
            subtitle.setObjectName(
                "searchResultSubtitle"
            )
            subtitle.setWordWrap(False)
            subtitle.setAttribute(
                Qt.WA_TransparentForMouseEvents
            )

            layout.addWidget(subtitle)

        if subtitle_text:
            self.setToolTip(subtitle_text)

        self.adjustSize()


    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.result)

        super().mousePressEvent(event)


class SearchSectionTitle(QLabel):
    """Título de una sección de resultados."""

    def __init__(self, title, parent=None):
        super().__init__(title, parent)

        self.setObjectName("searchSectionTitle")
        self.setAttribute(
            Qt.WA_TransparentForMouseEvents
        )


class GlobalSearchResults(QFrame):
    """Panel visual para mostrar resultados de búsqueda global."""

    result_clicked = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("globalSearchResults")
        self.setVisible(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            8,
            8,
            8,
            8,
        )
        layout.setSpacing(0)

        self.scroll_area = QScrollArea()
        self.scroll_area.setObjectName(
            "globalSearchScrollArea"
        )

        self.scroll_area.setWidgetResizable(True)

        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        self.scroll_area.setFrameShape(
            QFrame.NoFrame
        )

        self.scroll_content = QWidget()
        self.scroll_content.setObjectName(
            "globalSearchScrollContent"
        )

        self.scroll_content.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed,
        )

        self.results_layout = QVBoxLayout(
            self.scroll_content
        )

        self.results_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.results_layout.setSpacing(2)

        self.scroll_area.setWidget(
            self.scroll_content
        )

        layout.addWidget(
            self.scroll_area
        )

        # ------------------------------------------------------------
        # IMPORTANTE:
        # Este es el tamaño VISIBLE del panel.
        #
        # El contenido interno NO está limitado a esta altura.
        # ------------------------------------------------------------

        self.setFixedHeight(330)

        self.setStyleSheet(
            """
            #globalSearchResults {
                background-color: #FFFFFF;
                border: 1px solid #E4E1EA;
                border-radius: 11px;
            }

            #globalSearchScrollArea {
                background-color: transparent;
                border: none;
            }

            #globalSearchScrollContent {
                background-color: transparent;
            }

            #searchSectionTitle {
                color: #6C4AB6;
                font-size: 12px;
                font-weight: 700;
                padding: 7px 10px 4px 10px;
            }

            #searchResultItem {
                background-color: transparent;
                border-radius: 8px;
                min-height: 42px;
            }

            #searchResultItem:hover {
                background-color: #F3EFFB;
            }

            #searchResultTitle {
                color: #292631;
                font-size: 13px;
                font-weight: 500;
            }

            #searchResultSubtitle {
                color: #898391;
                font-size: 11px;
            }

            QScrollBar:vertical {
                background-color: #F4F2F7;
                width: 8px;
                margin: 2px 0 2px 0;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical {
                background-color: #C9C2D5;
                min-height: 25px;
                border-radius: 4px;
            }

            QScrollBar::handle:vertical:hover {
                background-color: #AFA5C0;
            }

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
            """
        )


    def _clear_layout(self):
        """Elimina todos los widgets actuales del contenido."""

        while self.results_layout.count():
            item = self.results_layout.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        # ------------------------------------------------------------
        # Dejamos que el siguiente resultado vuelva a definir
        # completamente la altura del contenido.
        # ------------------------------------------------------------

        self.scroll_content.setFixedHeight(0)

        self.scroll_content.setMinimumHeight(0)

        self.scroll_content.setMaximumHeight(
            16777215
        )


    def clear_results(self):
        self._clear_layout()

        self.scroll_area.verticalScrollBar().setValue(
            0
        )

        self.setVisible(False)


    def _calculate_content_height(self):
        """
        Calcula explícitamente la altura REAL de todos los widgets
        que forman la búsqueda.

        No depende de la altura del viewport.

        El resultado puede ser de cualquier tamaño. El viewport
        solamente muestra una parte y el scrollbar permite recorrer
        el contenido completo.
        """

        count = self.results_layout.count()

        if count == 0:
            return 0

        total_height = 0

        for index in range(count):
            item = self.results_layout.itemAt(index)

            if item is None:
                continue

            widget = item.widget()

            if widget is None:
                continue

            # Aseguramos que el widget conozca su tamaño real.
            widget.adjustSize()

            total_height += widget.sizeHint().height()

        # El layout utiliza 2 px entre cada elemento.
        if count > 1:
            total_height += (
                self.results_layout.spacing()
                * (count - 1)
            )

        # Márgenes verticales del layout.
        margins = self.results_layout.contentsMargins()

        total_height += (
            margins.top()
            + margins.bottom()
        )

        return total_height


    def show_results(self, results):
        self._clear_layout()

        if not results:
            self.setVisible(False)
            return

        grouped = [
            (
                RESULT_CLIENT,
                "CLIENTES",
            ),
            (
                RESULT_DEVICE,
                "EQUIPOS",
            ),
            (
                RESULT_SERVICE_ORDER,
                "SERVICIOS",
            ),
        ]

        added_any = False

        for result_type, section_title in grouped:
            matching = [
                result
                for result in results
                if result.result_type == result_type
            ]

            if not matching:
                continue

            section_label = SearchSectionTitle(
                section_title
            )

            self.results_layout.addWidget(
                section_label
            )

            for result in matching:
                result_widget = SearchResultItem(
                    result
                )

                result_widget.clicked.connect(
                    self._result_item_clicked
                )

                self.results_layout.addWidget(
                    result_widget
                )

                added_any = True

        if not added_any:
            self.setVisible(False)
            return

        # ============================================================
        # CALCULAR ALTURA REAL
        # ============================================================
        #
        # NO usamos el viewport para determinar la altura.
        #
        # Medimos TODOS los widgets que acabamos de agregar:
        #
        #   CLIENTES
        #   todos sus resultados
        #   EQUIPOS
        #   todos sus resultados
        #   SERVICIOS
        #   todos sus resultados
        #
        # El contenido interno crecerá exactamente lo necesario.
        # ============================================================

        self.results_layout.activate()

        content_height = (
            self._calculate_content_height()
        )

        # Nunca dejamos que un contenido existente quede por debajo
        # de su tamaño mínimo natural.
        layout_hint_height = (
            self.results_layout.sizeHint().height()
        )

        content_height = max(
            content_height,
            layout_hint_height,
        )

        # ============================================================
        # EL PUNTO CLAVE
        # ============================================================
        #
        # setFixedHeight evita que QScrollArea con
        # setWidgetResizable(True) vuelva a encoger verticalmente
        # el contenido hasta el tamaño del viewport.
        #
        # El viewport sigue midiendo 330 px.
        # scroll_content puede medir 500, 800, 1500, etc.
        # ============================================================

        self.scroll_content.setFixedHeight(
            content_height
        )

        # El ancho sí debe seguir el ancho disponible.
        self.scroll_content.setMinimumWidth(
            self.scroll_area.viewport().width()
        )

        self.scroll_content.setMaximumWidth(
            16777215
        )

        # Actualizamos geometría después de establecer la altura.
        self.scroll_content.updateGeometry()

        self.results_layout.activate()

        # ============================================================
        # MOSTRAR RESULTADOS
        # ============================================================

        self.setVisible(True)

        # Cada nueva búsqueda empieza arriba.
        self.scroll_area.verticalScrollBar().setValue(
            0
        )

        self.scroll_area.verticalScrollBar().updateGeometry()

        self.scroll_content.updateGeometry()
        self.scroll_area.updateGeometry()


    def _result_item_clicked(self, result):
        """Emite el resultado seleccionado."""

        self.result_clicked.emit(result)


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

        main_layout = QHBoxLayout(
            central_widget
        )

        main_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        main_layout.setSpacing(0)

        # ============================================================
        # BARRA LATERAL
        # ============================================================

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(230)

        sidebar_layout = QVBoxLayout(
            sidebar
        )

        sidebar_layout.setContentsMargins(
            18,
            24,
            18,
            18,
        )

        sidebar_layout.setSpacing(8)

        logo = QLabel("eShokFix")
        logo.setObjectName("logo")

        subtitle = QLabel(
            "Gestión de reparaciones"
        )

        subtitle.setObjectName("subtitle")

        sidebar_layout.addWidget(
            logo
        )

        sidebar_layout.addWidget(
            subtitle
        )

        sidebar_layout.addSpacing(25)

        # ============================================================
        # CONTENEDOR DE PÁGINAS
        # ============================================================

        self.pages = QStackedWidget()

        self.home_page = self.create_home_page()
        self.clients_page = ClientsView()
        self.services_page = ServicesView()

        self.inventory_page = PlaceholderView(
            "Inventario"
        )

        self.cash_page = PlaceholderView(
            "Caja"
        )

        self.reports_page = PlaceholderView(
            "Reportes"
        )

        self.settings_page = PlaceholderView(
            "Configuración"
        )

        self.pages.addWidget(
            self.home_page
        )

        self.pages.addWidget(
            self.clients_page
        )

        self.pages.addWidget(
            self.services_page
        )

        self.pages.addWidget(
            self.inventory_page
        )

        self.pages.addWidget(
            self.cash_page
        )

        self.pages.addWidget(
            self.reports_page
        )

        self.pages.addWidget(
            self.settings_page
        )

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

            button.setObjectName(
                "menuButton"
            )

            button.setCursor(
                Qt.PointingHandCursor
            )

            button.clicked.connect(
                lambda checked=False,
                index=page_index:
                self.change_page(index)
            )

            sidebar_layout.addWidget(
                button
            )

            self.menu_buttons.append(
                button
            )

        valora_button = QPushButton("Valora")
        valora_button.setObjectName("menuButton")
        valora_button.setCursor(Qt.PointingHandCursor)
        valora_button.clicked.connect(self.enter_valora)
        sidebar_layout.addWidget(valora_button)
        self.valora_button = valora_button

        sidebar_layout.addStretch()

        version = QLabel(
            "eShokFix\nV0.1.0"
        )

        version.setObjectName("version")

        sidebar_layout.addWidget(
            version
        )

        # ============================================================
        # ÁREA PRINCIPAL
        # ============================================================

        content = QFrame()
        content.setObjectName("content")

        content_layout = QVBoxLayout(
            content
        )

        content_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        content_layout.setSpacing(0)

        content_layout.addWidget(
            self.pages
        )

        # ============================================================
        # ESPACIOS DE TRABAJO
        # ============================================================
        # Fix y Valora viven dentro de la misma ventana.

        self.fix_shell = QWidget()
        fix_layout = QHBoxLayout(self.fix_shell)
        fix_layout.setContentsMargins(0, 0, 0, 0)
        fix_layout.setSpacing(0)
        fix_layout.addWidget(sidebar)
        fix_layout.addWidget(content)

        self.workspace_stack = QStackedWidget()
        self.workspace_stack.setFrameShape(QFrame.Shape.NoFrame)
        self.workspace_stack.addWidget(self.fix_shell)

        self.valora_workspace = ValoraWorkspace()
        self.valora_workspace.exit_requested.connect(
            self.exit_valora
        )
        self.workspace_stack.addWidget(self.valora_workspace)

        main_layout.addWidget(self.workspace_stack)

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

            #homeSearchFrame {
                background-color: #FFFFFF;
                border: 1px solid #E4E1EA;
                border-radius: 10px;
            }

            #homeSearchInput {
                background-color: transparent;
                border: none;
                padding: 9px 10px;
                color: #292631;
                font-size: 13px;
            }

            #homeSearchInput:focus {
                border: none;
            }
            """
        )

        self.change_page(0)


    def create_home_page(self):
        """Crea la pantalla de inicio."""

        page = QWidget()

        content_layout = QVBoxLayout(
            page
        )

        content_layout.setContentsMargins(
            35,
            30,
            35,
            30,
        )

        content_layout.setSpacing(20)

        # ============================================================
        # ENCABEZADO
        # ============================================================

        header = QHBoxLayout()

        title = QLabel("Inicio")
        title.setObjectName("pageTitle")

        # ------------------------------------------------------------
        # BUSCADOR GLOBAL
        # ------------------------------------------------------------

        search_container = QWidget()

        search_container.setMinimumWidth(
            330
        )

        search_container.setMaximumWidth(
            430
        )

        search_layout = QVBoxLayout(
            search_container
        )

        search_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        search_layout.setSpacing(4)

        search_frame = QFrame()

        search_frame.setObjectName(
            "homeSearchFrame"
        )

        search_frame_layout = QHBoxLayout(
            search_frame
        )

        search_frame_layout.setContentsMargins(
            6,
            3,
            6,
            3,
        )

        self.global_search_input = QLineEdit()

        self.global_search_input.setObjectName(
            "homeSearchInput"
        )

        self.global_search_input.setPlaceholderText(
            "Buscar cliente, equipo o folio..."
        )

        self.global_search_input.setClearButtonEnabled(
            True
        )

        self.global_search_input.textChanged.connect(
            self.on_global_search_changed
        )

        search_frame_layout.addWidget(
            self.global_search_input
        )

        search_layout.addWidget(
            search_frame
        )

        self.global_search_results = (
            GlobalSearchResults()
        )

        self.global_search_results.result_clicked.connect(
            self.on_global_search_result_clicked
        )

        search_layout.addWidget(
            self.global_search_results
        )

        header.addWidget(
            title
        )

        header.addStretch()

        header.addWidget(
            search_container
        )

        content_layout.addLayout(
            header
        )

        # ============================================================
        # BIENVENIDA
        # ============================================================

        welcome = QLabel(
            "Bienvenido a eShokFix"
        )

        welcome.setObjectName(
            "welcome"
        )

        content_layout.addWidget(
            welcome
        )

        description = QLabel(
            "Administra tus reparaciones, clientes y equipos "
            "desde un solo lugar."
        )

        description.setObjectName(
            "description"
        )

        content_layout.addWidget(
            description
        )

        content_layout.addSpacing(
            10
        )

        # ============================================================
        # TARJETAS
        # ============================================================

        cards_layout = QHBoxLayout()

        cards_layout.setSpacing(
            18
        )

        cards = [
            ("12", "Equipos recibidos"),
            ("4", "En reparación"),
            ("3", "Listos para entregar"),
        ]

        for number, text in cards:
            card = QFrame()

            card.setObjectName(
                "card"
            )

            card_layout = QVBoxLayout(
                card
            )

            card_layout.setContentsMargins(
                22,
                20,
                22,
                20,
            )

            number_label = QLabel(
                number
            )

            number_label.setObjectName(
                "cardNumber"
            )

            text_label = QLabel(
                text
            )

            text_label.setObjectName(
                "cardText"
            )

            card_layout.addWidget(
                number_label
            )

            card_layout.addWidget(
                text_label
            )

            cards_layout.addWidget(
                card
            )

        content_layout.addLayout(
            cards_layout
        )

        # ============================================================
        # ACTIVIDAD RECIENTE
        # ============================================================

        recent_title = QLabel(
            "Reparaciones recientes"
        )

        recent_title.setObjectName(
            "sectionTitle"
        )

        content_layout.addWidget(
            recent_title
        )

        recent = QFrame()

        recent.setObjectName(
            "recent"
        )

        recent_layout = QVBoxLayout(
            recent
        )

        recent_layout.setContentsMargins(
            20,
            15,
            20,
            15,
        )

        recent_layout.setSpacing(
            10
        )

        repairs = [
            "ORD-00031    iPhone 13          En reparación",
            "ORD-00030    Galaxy A16         Listo",
            "ORD-00029    Moto G             Diagnóstico",
        ]

        for repair in repairs:
            repair_label = QLabel(
                repair
            )

            repair_label.setObjectName(
                "repairItem"
            )

            recent_layout.addWidget(
                repair_label
            )

        content_layout.addWidget(
            recent
        )

        content_layout.addStretch()

        return page


    def on_global_search_changed(
        self,
        text,
    ):
        text = text.strip()

        if not text:
            self.global_search_results.clear_results()
            return

        results = search(
            text,
            include_clients=True,
            include_devices=True,
            include_service_orders=True,
        )

        self.global_search_results.show_results(
            results
        )


    def on_global_search_result_clicked(
        self,
        result,
    ):
        """Abre el módulo correspondiente al resultado seleccionado."""

        self.global_search_results.clear_results()

        self.global_search_input.clear()

        # ============================================================
        # CLIENTE
        # ============================================================

        if result.result_type == RESULT_CLIENT:
            self.change_page(1)

            self.clients_page.load_clients()

            for row in range(
                self.clients_page.table.rowCount()
            ):
                item = self.clients_page.table.item(
                    row,
                    0,
                )

                if item is None:
                    continue

                client_id = item.data(
                    Qt.ItemDataRole.UserRole
                )

                if client_id == result.record_id:
                    self.clients_page.table.selectRow(
                        row
                    )

                    self.clients_page.table.scrollToItem(
                        item
                    )

                    break

            return

        # ============================================================
        # EQUIPO
        # ============================================================

        if result.result_type == RESULT_DEVICE:
            self.change_page(1)

            self.clients_page.load_clients()

            client_id = result.metadata.get(
                "client_id"
            )

            if client_id is None:
                return

            for row in range(
                self.clients_page.table.rowCount()
            ):
                item = self.clients_page.table.item(
                    row,
                    0,
                )

                if item is None:
                    continue

                owner_client_id = item.data(
                    Qt.ItemDataRole.UserRole
                )

                if owner_client_id == client_id:
                    self.clients_page.table.selectRow(
                        row
                    )

                    self.clients_page.table.scrollToItem(
                        item
                    )

                    break

            return

        # ============================================================
        # ORDEN DE SERVICIO
        # ============================================================

        if result.result_type == RESULT_SERVICE_ORDER:
            self.change_page(2)

            self.services_page.selected_order_id = (
                result.record_id
            )

            self.services_page.open_expediente()

            return


    def enter_valora(self):
        self._animate_workspace(1)

    def exit_valora(self):
        self._animate_workspace(0)

    def _animate_workspace(self, target_index):
        if self.workspace_stack.currentIndex() == target_index:
            return

        if hasattr(self, "_workspace_animation"):
            self._workspace_animation.stop()

        effect = QGraphicsOpacityEffect(self.workspace_stack)
        effect.setOpacity(0.0)
        self.workspace_stack.setGraphicsEffect(effect)
        self.workspace_stack.setCurrentIndex(target_index)

        animation = QPropertyAnimation(effect, b"opacity", self)
        animation.setDuration(300)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.finished.connect(
            lambda: self.workspace_stack.setGraphicsEffect(None)
        )
        self._workspace_animation = animation
        animation.start()


    def change_page(
        self,
        index,
    ):
        """Cambia la página visible."""

        self.pages.setCurrentIndex(
            index
        )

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

    sys.exit(
        app.exec()
    )