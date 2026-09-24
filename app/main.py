import sys

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QTimer, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsOpacityEffect,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.database.migrations import run_migrations
from app.services.setup_service import is_initial_setup_completed
from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_header import GlassHeader
from app.ui.components.glass_message_box import GlassMessageBox
from app.ui.components.glass_startup import GlassStartup
from app.views.clients_view import ClientsView
from app.views.config_view import ConfigView
from app.views.home_view import HomeView
from app.views.login_view import LoginDialog
from app.views.services_view import ServicesView
from app.views.setup_view import SetupDialog
from app.services.valora_bridge import ValoraWorkspace


class PlaceholderView(QWidget):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)

        self.setObjectName("placeholderView")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)

        label = QWidget()
        label.setObjectName("placeholderContent")

        layout.addWidget(label)


class MainWindow(QMainWindow):
    def __init__(self, user=None, parent=None):
        super().__init__(parent)

        self.user = user

        self.setWindowTitle("eShokFix")
        self._configure_window_geometry()

        self.build_ui()

    def _configure_window_geometry(self):
        """Ajusta tamaño y posición inicial según el monitor disponible."""

        screen = QGuiApplication.primaryScreen()

        if screen is None:
            self.resize(1280, 760)
            self.setMinimumSize(1000, 650)
            return

        available = screen.availableGeometry()

        target_width = min(1280, int(available.width() * 0.90))
        target_height = min(760, int(available.height() * 0.88))

        minimum_width = min(1000, max(860, int(available.width() * 0.82)))
        minimum_height = min(650, max(560, int(available.height() * 0.78)))

        target_width = max(target_width, minimum_width)
        target_height = max(target_height, minimum_height)

        target_width = min(target_width, available.width())
        target_height = min(target_height, available.height())

        self.setMinimumSize(minimum_width, minimum_height)
        self.resize(target_width, target_height)

        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())

    def build_ui(self):
        central_widget = AppCanvas()
        central_widget.setObjectName("centralWidget")
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ============================================================
        # WORKSPACES
        # ============================================================
        # eShokFix conserva su shell Glass completo.
        # Valora entra como un segundo workspace dentro de la misma
        # ventana y nunca reemplaza ni reconstruye el shell de Fix.

        self.fix_workspace = QWidget()
        fix_layout = QVBoxLayout(self.fix_workspace)
        fix_layout.setContentsMargins(0, 0, 0, 0)
        fix_layout.setSpacing(0)

        self.glass_header = GlassHeader(self.fix_workspace)
        fix_layout.addWidget(self.glass_header)

        self.stack = QStackedWidget()
        self.stack.setObjectName("mainStack")
        self.stack.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        fix_layout.addWidget(self.stack, 1)

        self.home_page = HomeView()
        self.clients_page = ClientsView()
        self.services_page = ServicesView()
        self.inventory_page = PlaceholderView("Inventario")
        self.cash_page = PlaceholderView("Caja")
        self.reports_page = PlaceholderView("Reportes")
        self.settings_page = ConfigView()

        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.clients_page)
        self.stack.addWidget(self.services_page)
        self.stack.addWidget(self.inventory_page)
        self.stack.addWidget(self.cash_page)
        self.stack.addWidget(self.reports_page)
        self.stack.addWidget(self.settings_page)

        self.workspace_stack = QStackedWidget()
        self.workspace_stack.setObjectName("workspaceStack")
        self.workspace_stack.setFrameShape(
            QFrame.Shape.NoFrame
        )
        self.workspace_stack.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )
        self.workspace_stack.addWidget(
            self.fix_workspace
        )

        self.valora_workspace = ValoraWorkspace()
        self.valora_workspace.exit_requested.connect(
            self.exit_valora
        )
        self.workspace_stack.addWidget(
            self.valora_workspace
        )

        main_layout.addWidget(
            self.workspace_stack,
            1,
        )

        for index, item in enumerate(self.glass_header.nav_items):
            item.clicked.connect(
                lambda checked=False, i=index: self.change_page(i)
            )

        self.glass_header.valora_requested.connect(
            self.enter_valora
        )

        self.services_page.clients_requested.connect(
            lambda: self.change_page(1)
        )

        self.clients_page.back_requested.connect(
            lambda: self.change_page(2)
        )

        self.clients_page.expediente_requested.connect(
            self.open_expediente_from_clients
        )

        self.stack.setCurrentIndex(0)

    def open_expediente_from_clients(self, order_id):
        self.change_page(2)
        self.services_page.open_expediente_by_id(order_id)

    def change_page(self, index: int):
        if index < 0 or index >= self.stack.count():
            return

        self.stack.setCurrentIndex(index)

        for item_index, item in enumerate(self.glass_header.nav_items):
            item.set_active(item_index == index)

        if index == 0:
            self.home_page.refresh_data()

        elif index == 2:
            self.services_page.load_orders()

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

        animation = QPropertyAnimation(
            effect,
            b"opacity",
            self,
        )
        animation.setDuration(320)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        def finish():
            self.workspace_stack.setGraphicsEffect(None)

        animation.finished.connect(finish)
        self._workspace_animation = animation
        animation.start()

    def closeEvent(self, event):
        result = GlassMessageBox.question(
            self,
            "Cerrar eShokFix",
            "¿Seguro que deseas cerrar eShokFix?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if result == QMessageBox.Yes:
            event.accept()
        else:
            event.ignore()


def create_app():
    app = QApplication(sys.argv)

    app.setApplicationName("eShokFix")

    return app


def run_startup():
    app = create_app()

    startup = GlassStartup()

    def continue_startup():
        try:
            run_migrations()
        except Exception as exc:
            startup.show_error(
                f"No se pudieron aplicar las migraciones:\n{exc}"
            )
            return

        setup_complete = is_initial_setup_completed()

        if not setup_complete:
            setup_dialog = SetupDialog()
            result = setup_dialog.exec()

            if result != SetupDialog.DialogCode.Accepted:
                app.quit()
                return

        login_dialog = LoginDialog()
        result = login_dialog.exec()

        if result != LoginDialog.DialogCode.Accepted:
            app.quit()
            return

        window = MainWindow(
            user=getattr(
                login_dialog,
                "authenticated_user",
                None,
            )
        )

        window.showMaximized()
        app._main_window = window

    startup.finished.connect(
        lambda: QTimer.singleShot(0, continue_startup)
    )

    startup.show()
    startup.start()

    return app.exec()


if __name__ == "__main__":
    sys.exit(run_startup())