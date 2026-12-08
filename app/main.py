import logging
import sys

from PySide6.QtCore import (
    QEvent,
    QTimer,
    QPoint,
    QRect,
    Qt,
    QPropertyAnimation,
    QEasingCurve,
)
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
)
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QGraphicsOpacityEffect,
    QVBoxLayout,
    QWidget,
)

from app.database.migrations import run_migrations
from app.services.setup_service import is_initial_setup_completed
from app.services.session_security import (
    ProtectedOperationRegistry,
    get_app_operation_registry,
    invalidate_app_session,
    remember_last_user,
)
from app.services.permission_service import has_permission
from app.services.notification_service import (
    get_pending_popups,
    get_unread_count,
    mark_popup_shown,
    sync_system_notifications,
)
from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_header import GlassHeader
from app.ui.components.account_menu_popup import AccountMenuPopup
from app.ui.components.glass_message_box import GlassMessageBox
from app.ui.components.glass_startup import GlassStartup
from app.views.clients_view import ClientsView
from app.views.cash_cut_view import CashCutView
from app.views.config_view import ConfigView
from app.views.home_view import HomeView
from app.views.inventory_view import InventoryView
from app.views.login_view import LoginDialog
from app.views.normal_pos_view import NormalPOSView
from app.ui.components.notification_dock import NotificationDock
from app.views.notification_popup import NotificationPopup
from app.views.reports_view import ReportsView
from app.views.warranty_detail_view import WarrantyDetailDialog
from app.views.warranty_center_view import WarrantyCenterView
from app.views.services_view import ServicesView
from app.views.setup_view import SetupDialog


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
        app = QApplication.instance()
        self._protected_operations = (
            get_app_operation_registry(app)
            if app is not None
            else ProtectedOperationRegistry()
        )

        self.setWindowTitle("eShokFix")
        self._configure_window_geometry()

        self._notification_popups = []
        self.notification_dock = None
        self.build_ui()

        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

        self._sync_notifications()
        self._start_mobile_api_server()

    def _start_mobile_api_server(self):
        app = QApplication.instance()
        if app is None:
            return
        try:
            server = getattr(app, "_eshokfix_mobile_api_server", None)
            if server is None:
                from app.api.server_manager import MobileApiServer
                server = MobileApiServer()
                setattr(app, "_eshokfix_mobile_api_server", server)
            self._mobile_api_server = server
            server.start()
        except Exception:
            logging.getLogger(__name__).exception(
                "No se pudo iniciar la API local para eShokFix Mobile."
            )

    def _stop_mobile_api_server(self):
        app = QApplication.instance()
        if app is None:
            return
        server = getattr(app, "_eshokfix_mobile_api_server", None)
        if server is not None:
            try:
                server.stop()
            finally:
                delattr(app, "_eshokfix_mobile_api_server")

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

        self.glass_header = GlassHeader(central_widget)
        self.glass_header.set_user_identity(self.user)
        self.glass_header.avatar_button.clicked.connect(
            self.open_account_menu
        )
        main_layout.addWidget(self.glass_header)

        self.stack = QStackedWidget()
        self.stack.setObjectName("mainStack")
        self.stack.setStyleSheet(
            "QStackedWidget#mainStack { background: transparent; border: none; }"
        )

        main_layout.addWidget(self.stack, 1)

        self.home_page = HomeView()
        self.clients_page = ClientsView(self, user=self.user)
        self.services_page = ServicesView(self, user=self.user)
        self.services_page.user = self.user
        self.products_page = InventoryView(self, user=self.user)
        self.pos_page = NormalPOSView(self, user=self.user)
        self.cash_page = CashCutView(self, user=self.user)
        self.reports_page = ReportsView(self, user=self.user)
        self.settings_page = ConfigView(self, user=self.user)
        self.warranty_page = WarrantyCenterView(self, user=self.user)

        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.clients_page)
        self.stack.addWidget(self.services_page)
        self.stack.addWidget(self.products_page)
        self.stack.addWidget(self.pos_page)
        self.stack.addWidget(self.reports_page)
        self.stack.addWidget(self.settings_page)
        self.stack.addWidget(self.warranty_page)
        self.stack.addWidget(self.cash_page)

        for index, item in enumerate(self.glass_header.nav_items):
            item.clicked.connect(
                lambda checked=False, i=index, button=item: self.change_page(
                    i,
                    button,
                )
            )

        self.glass_header.cut_button.clicked.connect(
            lambda: self.change_page(
                8,
                self.glass_header.cut_button,
            )
        )

        self.glass_header.settings_button.clicked.connect(
            lambda: self.change_page(
                6,
                self.glass_header.settings_button,
            )
        )

        self.glass_header.notification_button.clicked.connect(
            self.toggle_notifications
        )

        self.notification_dock = NotificationDock(central_widget)
        self.notification_dock.notification_open_requested.connect(
            self._open_notification_destination
        )
        self.notification_dock.unread_count_changed.connect(
            self.glass_header.notification_button.set_unread_count
        )
        self.notification_dock.hide()

        self.account_menu_popup = AccountMenuPopup(
            can_manage_users=has_permission(self.user, "users.manage"),
            parent=central_widget,
        )
        self.account_menu_popup.manage_users_requested.connect(
            self.open_user_management
        )
        self.account_menu_popup.switch_user_requested.connect(
            self.switch_user
        )
        self.account_menu_popup.hide()

        self.services_page.clients_requested.connect(
            lambda: self.change_page(1)
        )

        self.services_page.warranty_requested.connect(
            lambda: self.change_page(7)
        )

        self.warranty_page.back_requested.connect(
            lambda: self.change_page(2)
        )

        self.clients_page.back_requested.connect(
            lambda: self.change_page(2)
        )

        self.clients_page.expediente_requested.connect(
            self.open_expediente_from_clients
        )

        self.stack.setCurrentIndex(0)

    def open_account_menu(self):
        popup = self.account_menu_popup
        if popup.isVisible():
            popup.dismiss()
            return
        popup.show_animated(self.glass_header.avatar_button)

    def open_user_management(self):
        if not has_permission(self.user, "users.manage"):
            GlassMessageBox.warning(
                self,
                "Acceso restringido",
                "Solo acceso con permiso de administrador.",
            )
            return
        self.change_page(6)
        self.settings_page.open_section(
            "Usuarios y permisos",
            "Administra las cuentas y sus acciones permitidas.",
        )

    def switch_user(self):
        active_operations = self._protected_operations.active_labels()
        if active_operations:
            details = "\\n".join(f"• {label}" for label in active_operations)
            GlassMessageBox.warning(
                self,
                "Operación en curso",
                "No se puede cambiar de usuario mientras haya una operación protegida:\\n\\n" + details,
            )
            return

        dialog = LoginDialog(self)
        dialog.setWindowTitle("Cambiar de usuario")
        if dialog.exec() != LoginDialog.DialogCode.Accepted:
            return

        authenticated_user = getattr(dialog, "authenticated_user", None)
        if not authenticated_user:
            return

        app = QApplication.instance()
        remember_last_user(authenticated_user)
        if app is not None:
            app._authenticated_user = authenticated_user
            app._session_active = True
        new_window = MainWindow(user=authenticated_user)
        new_window.showMaximized()
        if app is not None:
            app._main_window = new_window
        self._switching_user = True
        self.close()

    def _sync_notifications(self):
        try:
            sync_system_notifications()
            self.glass_header.notification_button.set_unread_count(
                get_unread_count()
            )
            QTimer.singleShot(
                250,
                self._show_pending_notification_popups,
            )
        except Exception:
            self.glass_header.notification_button.set_unread_count(0)

    def _show_pending_notification_popups(self):
        try:
            if any(popup.isVisible() for popup in self._notification_popups):
                return
            pending = get_pending_popups()
            if not pending:
                return
            notification = pending[0]
            popup = NotificationPopup(notification, self.centralWidget())
            popup.finished.connect(self._notification_popup_closed)
            popup.notification_open_requested.connect(
                self._open_notification_destination
            )
            self._notification_popups.append(popup)
            popup.show()
        except Exception:
            return

    def _notification_popup_closed(self, _result):
        self._notification_popups = [
            popup for popup in self._notification_popups
            if popup.isVisible()
        ]
        self.glass_header.notification_button.set_unread_count(
            get_unread_count()
        )
        QTimer.singleShot(300, self._show_pending_notification_popups)

    def toggle_notifications(self):
        if self.notification_dock is None:
            return
        if self.notification_dock.isVisible():
            self.notification_dock.close_dock()
            return

        # Primero fijamos la geometría con el espacio real de la ventana;
        # después construimos las filas usando el ancho ya definitivo del panel.
        target_rect, anchor_rect = self._notification_dock_geometry()
        self.notification_dock.refresh()
        self.notification_dock.set_pointer_x(
            anchor_rect.center().x()
        )
        self.notification_dock.open_animated(
            target_rect,
            anchor_rect,
        )

        self.glass_header.notification_button.set_unread_count(
            get_unread_count()
        )

    def _notification_dock_geometry(self):
        central = self.centralWidget()
        button = self.glass_header.notification_button

        button_top_left = button.mapTo(central, QPoint(0, 0))
        anchor_rect = QRect(
            button_top_left,
            button.size(),
        )

        # Calculamos el panel con las dimensiones reales del área central.
        # Así no se desborda por la derecha ni por la parte inferior en ventanas
        # pequeñas, y conserva un margen visible alrededor.
        margin = 12
        y = min(central.height() - margin - 1, anchor_rect.bottom() + 2)
        available_width = max(1, central.width() - margin * 2)
        available_height = max(1, central.height() - y - margin)
        dock_width = min(365, available_width)
        dock_height = min(520, available_height)
        self.notification_dock.setFixedSize(dock_width, dock_height)

        # Conserva el anclaje visual a la campana, pero limita la posición al
        # área central de la ventana.
        x = anchor_rect.right() - dock_width + 8
        x = max(margin, min(x, central.width() - dock_width - margin))

        target_rect = QRect(x, y, dock_width, dock_height)
        return target_rect, anchor_rect

    def _position_notification_dock(self):
        if self.notification_dock is None:
            return

        target_rect, anchor_rect = self._notification_dock_geometry()
        self.notification_dock.set_pointer_x(
            anchor_rect.center().x()
        )

        if not self.notification_dock.isVisible():
            self.notification_dock.setGeometry(target_rect)


    def _open_notification_destination(self, destination, payload):
        destination_id = payload.get("destination_id")
        action = str(payload.get("action") or "").upper()
        destination = str(destination or "").upper()
        handled = False

        if destination == "WARRANTY" and destination_id:
            dialog = WarrantyDetailDialog(int(destination_id), self)
            dialog.exec()
            handled = True
        elif destination == "INVENTARIO" or action == "OPEN_INVENTARIO":
            self.change_page(3)
            handled = True
        elif destination == "EXPEDIENTE" and destination_id:
            self.change_page(2)
            self.services_page.open_expediente_by_id(int(destination_id))
            handled = True
        elif destination == "SERVICIOS" or action == "OPEN_SERVICIOS":
            self.change_page(2)
            handled = True
        elif destination == "CAJA" or action == "OPEN_CAJA":
            self.change_page(8)
            handled = True
        elif destination == "CLIENTE" or action == "OPEN_CLIENTE":
            self.change_page(1)
            handled = True

        if handled and self.notification_dock is not None:
            self.notification_dock.hide()
        elif not handled:
            title = payload.get("title") or "Notificación"
            message = payload.get("message") or "No hay información adicional."
            GlassMessageBox.information(self, title, message)

    def open_expediente_from_clients(self, order_id):
        self.change_page(2)
        self.services_page.open_expediente_by_id(order_id)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.MouseButtonPress:
            position = event.globalPosition().toPoint()

            if (
                self.notification_dock is not None
                and self.notification_dock.isVisible()
            ):
                dock_top_left = self.notification_dock.mapToGlobal(QPoint(0, 0))
                dock_rect = QRect(dock_top_left, self.notification_dock.size())
                button_top_left = self.glass_header.notification_button.mapToGlobal(QPoint(0, 0))
                button_rect = QRect(
                    button_top_left,
                    self.glass_header.notification_button.size(),
                )
                if not dock_rect.contains(position) and not button_rect.contains(position):
                    self.notification_dock.close_dock()

            popup = getattr(self, "account_menu_popup", None)
            if popup is not None and popup.isVisible():
                popup_top_left = popup.mapToGlobal(QPoint(0, 0))
                popup_rect = QRect(popup_top_left, popup.size())
                avatar_top_left = self.glass_header.avatar_button.mapToGlobal(QPoint(0, 0))
                avatar_rect = QRect(
                    avatar_top_left,
                    self.glass_header.avatar_button.size(),
                )
                if not popup_rect.contains(position) and not avatar_rect.contains(position):
                    popup.dismiss()

        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_notification_dock()


    def change_page(self, index: int, source_widget=None):
        if index < 0 or index >= self.stack.count():
            return

        if index == self.stack.currentIndex():
            return

        def apply_page():
            self.stack.setCurrentIndex(index)
            if index == 6:
                self._fade_settings_in()

            for item_index, item in enumerate(self.glass_header.nav_items):
                item.set_active(item_index == index)

            if index == 0:
                self.home_page.refresh_data()
            elif index == 2:
                self.services_page.load_orders()
            elif index == 3:
                self.products_page._has_been_opened = True
                self.products_page.refresh_data()
            elif index == 4:
                self.pos_page.refresh_products()
            elif index == 5:
                self.reports_page.refresh_data()
            elif index == 7:
                self.warranty_page.refresh_data()
            elif index == 8:
                self.cash_page.refresh_data()

        apply_page()


    def _fade_settings_in(self):
        effect = QGraphicsOpacityEffect(self.settings_page)
        effect.setOpacity(0.0)
        self.settings_page.setGraphicsEffect(effect)

        animation = QPropertyAnimation(effect, b"opacity", self)
        animation.setDuration(180)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.finished.connect(
            lambda: self.settings_page.setGraphicsEffect(None)
        )
        self._settings_fade_animation = animation
        animation.start()

    def closeEvent(self, event):
        if getattr(self, "_switching_user", False):
            app = QApplication.instance()
            if app is not None:
                app.removeEventFilter(self)
            event.accept()
            return

        active_operations = self._protected_operations.active_labels()
        if active_operations:
            details = "\\n".join(f"• {label}" for label in active_operations)
            GlassMessageBox.warning(
                self,
                "Operación en curso",
                "eShokFix no se cerrará hasta terminar estas operaciones protegidas:\\n\\n" + details,
            )
            event.ignore()
            return

        result = GlassMessageBox.question(
            self,
            "Cerrar eShokFix",
            "¿Seguro que deseas cerrar eShokFix?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if result == QMessageBox.Yes:
            self._stop_mobile_api_server()
            app = QApplication.instance()
            invalidate_app_session(app)
            self.user = None
            event.accept()
            if app is not None:
                app.quit()
        else:
            event.ignore()


def create_app():
    # eShokFix is designed for touch, mouse and keyboard from the
    # application level. Qt can synthesize mouse interaction from
    # unhandled touch events so existing controls remain usable.
    QApplication.setAttribute(
        Qt.ApplicationAttribute.AA_SynthesizeMouseForUnhandledTouchEvents,
        True,
    )

    app = QApplication(sys.argv)

    app.setApplicationName("eShokFix")
    app._authenticated_user = None
    app._session_active = False
    app.aboutToQuit.connect(lambda: invalidate_app_session(app))

    # El login es un QDialog modal. Al aceptarlo se cierra la última
    # ventana visible durante un instante antes de crear MainWindow.
    # Evitamos que Qt interprete ese momento como cierre de la aplicación.
    app.setQuitOnLastWindowClosed(False)

    app.setStyleSheet(
        """
        QWidget {
            font-family: "Segoe UI";
        }

        QPushButton {
            min-height: 42px;
        }

        QLineEdit,
        QAbstractSpinBox,
        QComboBox {
            min-height: 40px;
        }

        /* GlassUI: cheurones SVG nítidos, visibles y compactos. */
        QAbstractSpinBox::up-button,
        QAbstractSpinBox::down-button {
            subcontrol-origin: border;
            subcontrol-position: right;
            width: 18px;
            background: transparent;
            border: none;
            border-radius: 5px;
            margin-right: 3px;
        }

        QAbstractSpinBox::up-button {
            subcontrol-position: right top;
            margin-top: 3px;
        }

        QAbstractSpinBox::down-button {
            subcontrol-position: right bottom;
            margin-bottom: 3px;
        }

        QAbstractSpinBox::up-arrow {
            image: url(app/ui/assets/icons/spin-chevron-up.svg);
            width: 8px;
            height: 5px;
        }

        QAbstractSpinBox::down-arrow {
            image: url(app/ui/assets/icons/spin-chevron-down.svg);
            width: 8px;
            height: 5px;
        }

        QAbstractSpinBox::up-button:hover,
        QAbstractSpinBox::down-button:hover {
            background-color: rgba(124, 92, 230, 24);
        }

        QAbstractSpinBox::up-button:pressed,
        QAbstractSpinBox::down-button:pressed {
            background-color: rgba(124, 92, 230, 48);
        }

        QAbstractItemView {
            selection-background-color: #E5D5F6;
            selection-color: #30263A;
            outline: none;
        }

        QAbstractItemView::item {
            min-height: 40px;
        }

        QAbstractItemView::item:selected,
        QAbstractItemView::item:selected:active,
        QAbstractItemView::item:selected:!active,
        QListWidget::item:selected,
        QListWidget::item:selected:!active,
        QTableWidget::item:selected,
        QTableWidget::item:selected:!active,
        QTreeWidget::item:selected,
        QTreeWidget::item:selected:!active {
            background-color: #E5D5F6;
            color: #30263A;
            border: 1px solid #C6A8E8;
            border-radius: 6px;
            outline: none;
        }

        QListWidget::item:focus,
        QTableWidget::item:focus,
        QTreeWidget::item:focus {
            outline: none;
            border: none;
        }
        """
    )

    return app


def run_startup():
    app = create_app()

    # Las migraciones terminan antes de que el acabado platino
    # pueda revelar el login.
    try:
        run_migrations()
    except Exception as exc:
        startup = GlassStartup()
        startup.show_error(
            f"No se pudieron aplicar las migraciones:\\n{exc}"
        )
        return app.exec()

    setup_complete = is_initial_setup_completed()

    if not setup_complete:
        setup_dialog = SetupDialog()
        result = setup_dialog.exec()

        if result != SetupDialog.DialogCode.Accepted:
            app.quit()
            return app.exec()

    login_dialog = LoginDialog()
    startup = GlassStartup()

    def open_login():
        result = login_dialog.exec()

        if result != LoginDialog.DialogCode.Accepted:
            app.quit()
            return

        authenticated_user = getattr(login_dialog, "authenticated_user", None)
        if not authenticated_user:
            app.quit()
            return

        remember_last_user(authenticated_user)
        app._authenticated_user = authenticated_user
        app._session_active = True
        window = MainWindow(user=authenticated_user)
        window.showMaximized()
        app._main_window = window

    if setup_complete:
        # El ultimo barrido platino es el disparador visual.
        # No hay zoom ni movimiento de geometria en el login.
        startup.platinum_finished.connect(
            lambda: startup.transition_to_login(login_dialog)
        )
        startup.transition_finished.connect(
            open_login
        )
    else:
        QTimer.singleShot(0, open_login)

    startup.show()
    startup.start()

    return app.exec()


if __name__ == "__main__":
    sys.exit(run_startup())
