import sys

from PySide6.QtCore import (
    QEvent,
    QTimer,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    QEasingCurve,
    QPropertyAnimation,
    Property,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QPainter,
    QPainterPath,
    QLinearGradient,
)
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.database.migrations import run_migrations
from app.services.setup_service import is_initial_setup_completed
from app.services.notification_service import (
    get_pending_popups,
    get_unread_count,
    mark_popup_shown,
    sync_system_notifications,
)
from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_header import GlassHeader
from app.ui.components.glass_message_box import GlassMessageBox
from app.ui.components.glass_startup import GlassStartup
from app.views.clients_view import ClientsView
from app.views.config_view import ConfigView
from app.views.home_view import HomeView
from app.views.login_view import LoginDialog
from app.ui.components.notification_dock import NotificationDock
from app.views.notification_popup import NotificationPopup
from app.views.warranty_detail_view import WarrantyDetailDialog
from app.views.services_view import ServicesView
from app.views.setup_view import SetupDialog


class NavigationTransition(QWidget):
    """Transición rápida: engrane -> barrido -> nueva sección."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._progress = 0.0
        self._source = QPointF()
        self._target = QPointF()
        self._midpoint_callback = None
        self._midpoint_fired = False
        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )
        self.hide()

        self._animation = QPropertyAnimation(
            self,
            b"progress",
        )
        self._animation.setDuration(285)
        self._animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )
        self._animation.finished.connect(self._finish)

    def get_progress(self):
        return self._progress

    def set_progress(self, value):
        self._progress = float(value)
        self.update()

    progress = Property(
        float,
        get_progress,
        set_progress,
    )

    def _gear_path(self, center, outer_radius, inner_radius, teeth=10):
        from math import cos, pi, sin

        path = QPainterPath()
        points = teeth * 4

        for index in range(points):
            angle = index * (2.0 * pi / points) - pi / 2.0
            radius = outer_radius if index % 4 in (0, 1) else inner_radius
            point = QPointF(
                center.x() + cos(angle) * radius,
                center.y() + sin(angle) * radius,
            )
            if index == 0:
                path.moveTo(point)
            else:
                path.lineTo(point)

        path.closeSubpath()
        return path

    def start(self, source_pos, target_pos, on_midpoint):
        self._source = QPointF(source_pos)
        self._target = QPointF(target_pos)
        self._midpoint_callback = on_midpoint
        self._midpoint_fired = False
        self._progress = 0.0

        old_timer = getattr(self, "_midpoint_timer", None)
        if old_timer is not None:
            old_timer.stop()

        self.show()
        self.raise_()

        self._midpoint_timer = QTimer(self)
        self._midpoint_timer.setSingleShot(True)
        self._midpoint_timer.setInterval(118)
        self._midpoint_timer.timeout.connect(self._fire_midpoint)
        self._midpoint_timer.start()

        self._animation.stop()
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.start()

    def _fire_midpoint(self):
        if self._midpoint_fired:
            return
        self._midpoint_fired = True
        if self._midpoint_callback is not None:
            self._midpoint_callback()

    def _finish(self):
        self._fire_midpoint()
        self.hide()

    def paintEvent(self, event):
        del event

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        t = self._progress
        move_t = min(1.0, t / 0.42)
        move_t = 1.0 - (1.0 - move_t) ** 3

        center = QPointF(
            self._source.x() + (self._target.x() - self._source.x()) * move_t,
            self._source.y() + (self._target.y() - self._source.y()) * move_t,
        )

        morph = max(0.0, min(1.0, (t - 0.30) / 0.38))
        morph = morph * morph * (3.0 - 2.0 * morph)

        panel_width = 34.0 + max(420.0, self.width() * 0.72) * morph
        panel_height = 34.0 + max(260.0, self.height() * 0.62) * morph
        panel_rect = QRectF(
            center.x() - panel_width / 2.0,
            center.y() - panel_height / 2.0,
            panel_width,
            panel_height,
        )
        panel_radius = 18.0 + 12.0 * morph

        if morph > 0.0:
            shadow = QPainterPath()
            shadow.addRoundedRect(
                panel_rect.adjusted(3, 6, -3, -1),
                panel_radius,
                panel_radius,
            )
            painter.fillPath(
                shadow,
                QColor(57, 39, 75, int(26 * morph)),
            )

            glass = QLinearGradient(
                panel_rect.topLeft(),
                panel_rect.bottomLeft(),
            )
            glass.setColorAt(0.0, QColor(255, 255, 255, int(212 * morph)))
            glass.setColorAt(0.48, QColor(249, 246, 253, int(190 * morph)))
            glass.setColorAt(1.0, QColor(231, 222, 242, int(178 * morph)))

            panel = QPainterPath()
            panel.addRoundedRect(
                panel_rect,
                panel_radius,
                panel_radius,
            )
            painter.fillPath(panel, glass)
            painter.setPen(QColor(181, 143, 219, int(125 * morph)))
            painter.drawPath(panel)

        gear_alpha = int(255 * (1.0 - max(0.0, (morph - 0.35) / 0.65)))
        if gear_alpha > 0:
            painter.save()
            painter.translate(center)
            painter.rotate(760.0 * t)
            painter.translate(-center)

            gear_radius = 18.0 - 5.0 * morph
            gear = self._gear_path(
                center,
                gear_radius,
                gear_radius * 0.72,
            )
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(111, 73, 174, gear_alpha))
            painter.drawPath(gear)
            painter.setBrush(QColor(247, 244, 250, gear_alpha))
            painter.drawEllipse(
                center,
                max(2.2, gear_radius * 0.30),
                max(2.2, gear_radius * 0.30),
            )
            painter.restore()

        sweep = max(0.0, min(1.0, (t - 0.52) / 0.48))
        if sweep > 0.0:
            painter.fillRect(
                QRectF(0, 0, self.width() * sweep, self.height()),
                QColor(255, 255, 255, int(34 * (1.0 - sweep))),
            )

        painter.end()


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

        self._notification_popups = []
        self.notification_dock = None
        self.build_ui()

        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

        self._sync_notifications()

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
        main_layout.addWidget(self.glass_header)

        self.stack = QStackedWidget()
        self.stack.setObjectName("mainStack")
        self.stack.setStyleSheet(
            "QStackedWidget#mainStack { background: transparent; border: none; }"
        )

        main_layout.addWidget(self.stack, 1)

        self.navigation_transition = NavigationTransition(self.stack)
        self.navigation_transition.setGeometry(self.stack.rect())

        self.home_page = HomeView()
        self.clients_page = ClientsView()
        self.services_page = ServicesView()
        self.services_page.user = self.user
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

        for index, item in enumerate(self.glass_header.nav_items):
            item.clicked.connect(
                lambda checked=False, i=index, button=item: self.change_page(
                    i,
                    button,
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
        self.notification_dock.hide()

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
            pending = get_pending_popups()
            if not pending:
                return
            notification = pending[0]
            popup = NotificationPopup(notification, self)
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

    def toggle_notifications(self):
        if self.notification_dock is None:
            return
        if self.notification_dock.isVisible():
            self.notification_dock.close_dock()
            return

        self.notification_dock.refresh()

        target_rect, anchor_rect = self._notification_dock_geometry()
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

        # El borde derecho queda anclado a la campana. La superficie
        # se despliega hacia abajo y hacia la izquierda desde ese punto.
        x = anchor_rect.right() - self.notification_dock.width() + 8
        x = max(12, x)
        y = anchor_rect.bottom() + 2

        target_rect = QRect(
            x,
            y,
            self.notification_dock.width(),
            self.notification_dock.height(),
        )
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
        if destination == "WARRANTY" and destination_id:
            dialog = WarrantyDetailDialog(
                int(destination_id),
                self,
            )
            dialog.exec()
            if self.notification_dock is not None:
                self.notification_dock.hide()

    def open_expediente_from_clients(self, order_id):
        self.change_page(2)
        self.services_page.open_expediente_by_id(order_id)

    def eventFilter(self, watched, event):
        if (
            self.notification_dock is not None
            and self.notification_dock.isVisible()
            and event.type() == QEvent.Type.MouseButtonPress
        ):
            position = event.globalPosition().toPoint()

            dock_top_left = self.notification_dock.mapToGlobal(
                QPoint(0, 0)
            )
            dock_rect = QRect(
                dock_top_left,
                self.notification_dock.size(),
            )

            button_top_left = self.glass_header.notification_button.mapToGlobal(
                QPoint(0, 0)
            )
            button_rect = QRect(
                button_top_left,
                self.glass_header.notification_button.size(),
            )

            if not dock_rect.contains(position) and not button_rect.contains(position):
                self.notification_dock.close_dock()

        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_notification_dock()

        if self.navigation_transition is not None:
            self.navigation_transition.setGeometry(self.stack.rect())

    def change_page(self, index: int, source_widget=None):
        if index < 0 or index >= self.stack.count():
            return

        if index == self.stack.currentIndex():
            return

        def apply_page():
            self.stack.setCurrentIndex(index)

            for item_index, item in enumerate(self.glass_header.nav_items):
                item.set_active(item_index == index)

            if index == 0:
                self.home_page.refresh_data()
            elif index == 2:
                self.services_page.load_orders()

        if source_widget is None or self.navigation_transition is None:
            apply_page()
            return

        self.navigation_transition.setGeometry(self.stack.rect())

        source_center = source_widget.mapToGlobal(
            source_widget.rect().center()
        )
        stack_top_left = self.stack.mapToGlobal(QPoint(0, 0))

        source_in_stack = QPointF(
            source_center.x() - stack_top_left.x(),
            source_center.y() - stack_top_left.y(),
        )
        target_in_stack = QPointF(
            self.stack.width() * 0.50,
            self.stack.height() * 0.48,
        )

        self.navigation_transition.start(
            source_in_stack,
            target_in_stack,
            apply_page,
        )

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
            app = QApplication.instance()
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

        QAbstractItemView::item {
            min-height: 40px;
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

        window = MainWindow(
            user=getattr(
                login_dialog,
                "authenticated_user",
                None,
            )
        )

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
