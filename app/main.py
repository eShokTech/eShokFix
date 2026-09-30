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
    QPen,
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
    """Barrido rápido tipo tumbleweed: la bola rueda sobre la vista y revela la nueva sección."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._progress = 0.0
        self._midpoint_callback = None
        self._midpoint_fired = False
        self._ball_radius = 82.0
        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )
        self.hide()

        self._animation = QPropertyAnimation(self, b"progress")
        self._animation.setDuration(520)
        self._animation.setEasingCurve(
            QEasingCurve.Type.InOutCubic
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

    def start(self, source_pos, target_pos, on_midpoint):
        del source_pos, target_pos

        self._midpoint_callback = on_midpoint
        self._midpoint_fired = False
        self._progress = 0.0
        self.show()
        self.raise_()

        self._midpoint_timer = QTimer(self)
        self._midpoint_timer.setSingleShot(True)
        self._midpoint_timer.setInterval(255)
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

    def _draw_tumbleweed(self, painter, center, radius, rotation):
        from math import cos, pi, sin

        painter.save()
        painter.translate(center)
        painter.rotate(rotation)

        # Sombra: hace que el engrane parezca rodar físicamente sobre la vista.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(48, 35, 62, 65))
        painter.drawEllipse(
            QPointF(8.0, radius * 0.88),
            radius * 0.78,
            radius * 0.14,
        )

        # Engrane mecánico real, con dientes claramente definidos.
        teeth = 12
        outer = radius
        root = radius * 0.78
        inner = radius * 0.48
        path = QPainterPath()

        for index in range(teeth * 4):
            angle = (2.0 * pi * index) / (teeth * 4)
            slot = index % 4
            tooth_radius = (
                outer if slot in (1, 2) else
                root
            )
            point = QPointF(
                cos(angle) * tooth_radius,
                sin(angle) * tooth_radius,
            )
            if index == 0:
                path.moveTo(point)
            else:
                path.lineTo(point)
        path.closeSubpath()

        # Borde exterior y cuerpo metálico.
        painter.setPen(QColor(91, 61, 124, 245))
        painter.setBrush(QColor(126, 86, 163, 245))
        painter.drawPath(path)

        # Anillo interior.
        painter.setPen(QColor(197, 166, 220, 220))
        painter.setBrush(QColor(170, 132, 198, 235))
        painter.drawEllipse(
            QPointF(0, 0),
            radius * 0.62,
            radius * 0.62,
        )

        # Hueco central, inequívocamente de engrane.
        painter.setPen(QColor(105, 72, 137, 230))
        painter.setBrush(QColor(244, 240, 248, 235))
        painter.drawEllipse(
            QPointF(0, 0),
            inner,
            inner,
        )

        # Seis perforaciones alrededor del núcleo.
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(112, 77, 142, 220))
        for index in range(6):
            angle = (2.0 * pi * index) / 6.0
            hole_radius = radius * 0.34
            painter.drawEllipse(
                QPointF(
                    cos(angle) * hole_radius,
                    sin(angle) * hole_radius,
                ),
                radius * 0.075,
                radius * 0.075,
            )

        # Brillo corto sobre el borde para mantener el lenguaje GlassUI.
        highlight = QPainterPath()
        highlight.arcMoveTo(
            QRectF(
                -radius * 0.82,
                -radius * 0.82,
                radius * 1.64,
                radius * 1.64,
            ),
            155,
        )
        highlight.arcTo(
            QRectF(
                -radius * 0.82,
                -radius * 0.82,
                radius * 1.64,
                radius * 1.64,
            ),
            155,
            72,
        )
        painter.setPen(
            QPen(
                QColor(255, 255, 255, 145),
                max(1.5, radius * 0.025),
            )
        )
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(highlight)

        painter.restore()


    def _draw_dust(self, painter, x, y, radius, progress):
        from math import sin

        # Polvo muy corto y sutil, solo detrás de la bola.
        for index in range(9):
            phase = index * 0.73
            particle_t = max(0.0, min(1.0, progress * 1.15 - index * 0.045))
            if particle_t <= 0.0:
                continue

            px = x - radius * (0.65 + index * 0.20)
            py = y + sin(phase + progress * 8.0) * radius * 0.35
            size = max(2.0, radius * (0.035 - index * 0.002))
            alpha = int(70 * (1.0 - index / 10.0) * particle_t)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(170, 139, 112, alpha))
            painter.drawEllipse(
                QPointF(px, py),
                size,
                size,
            )

    def paintEvent(self, event):
        del event

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        t = self._progress
        width = float(self.width())
        height = float(self.height())
        radius = self._ball_radius

        # La bola cruza TODO el ancho. No viaja hacia el centro de la ventana:
        # literalmente pasa por encima de la sección actual.
        x = -radius * 1.35 + (width + radius * 2.70) * t

        # Una ligera ondulación vertical hace que parezca una bola que rueda,
        # no un círculo que simplemente se desliza.
        from math import sin, pi

        y = height * 0.50 + sin(t * pi) * height * 0.035

        # Barrido luminoso pegado a la trayectoria.
        trail = max(0.0, min(1.0, t / 0.55))
        if trail > 0.0:
            gradient = QLinearGradient(
                max(0.0, x - radius * 2.8),
                0,
                x + radius * 0.25,
                0,
            )
            gradient.setColorAt(0.0, QColor(235, 222, 246, 0))
            gradient.setColorAt(0.55, QColor(235, 222, 246, 34))
            gradient.setColorAt(1.0, QColor(255, 255, 255, 72))
            painter.fillRect(
                QRectF(
                    max(0.0, x - radius * 2.8),
                    0,
                    min(width, radius * 3.05),
                    height,
                ),
                gradient,
            )

        self._draw_dust(
            painter,
            x,
            y + radius * 0.68,
            radius,
            t,
        )

        # Dos vueltas perceptibles: debe leerse como una rueda mecánica.
        rotation = 720.0 * t

        self._draw_tumbleweed(
            painter,
            QPointF(x, y),
            radius,
            rotation,
        )

        # Un destello corto cuando la bola cruza el centro.
        flash = max(0.0, 1.0 - abs(t - 0.5) / 0.11)
        if flash > 0.0:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, int(34 * flash)))
            painter.drawEllipse(
                QPointF(x, y),
                radius * (1.0 + flash * 0.10),
                radius * (1.0 + flash * 0.10),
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

        # La transicion de engrane es exclusiva de Configuracion.
        # El resto de la navegacion conserva el cambio de pagina normal.
        use_configuration_transition = (
            index == 6
            and source_widget is self.glass_header.settings_button
        )

        if (
            not use_configuration_transition
            or self.navigation_transition is None
        ):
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
