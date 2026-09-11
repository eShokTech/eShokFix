from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_nav_item import GlassNavItem
from app.ui.components.glass_notification_button import (
    GlassNotificationButton,
)
from app.ui.components.glass_session_button import (
    GlassSessionButton,
)
from app.ui.components.glass_header import SettingsButton
from app.ui.components.search_control import SearchControl


class GlassNavigationShell(QWidget):
    """
    Composición visual de la navegación principal de eShokFix.

    Este componente NO contiene lógica de navegación.
    Su responsabilidad es organizar los controles aprobados
    dentro del shell superior de la aplicación.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setMinimumHeight(64)
        self.setMaximumHeight(72)

        self._build_ui()

    # -------------------------------------------------------------
    # UI
    # -------------------------------------------------------------

    def _build_ui(self):
        root = QHBoxLayout(self)

        root.setContentsMargins(
            18,
            10,
            18,
            10,
        )

        root.setSpacing(0)

        # ---------------------------------------------------------
        # Logo
        # ---------------------------------------------------------

        self.logo = QLabel("eShokFix")

        self.logo.setFont(
            QFont(
                "Segoe UI",
                15,
                QFont.Weight.DemiBold,
            )
        )

        self.logo.setStyleSheet(
            """
            QLabel {
                color: rgb(92, 63, 125);
                background: transparent;
                padding: 0;
            }
            """
        )

        self.logo.setAlignment(
            Qt.AlignmentFlag.AlignVCenter
            | Qt.AlignmentFlag.AlignLeft
        )

        self.logo.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed,
        )

        root.addWidget(self.logo)

        # ---------------------------------------------------------
        # Flexible space after logo
        # ---------------------------------------------------------

        root.addStretch(1)

        # ---------------------------------------------------------
        # Main navigation group
        # ---------------------------------------------------------

        self.nav_inicio = GlassNavItem(
            "⌂  Inicio",
            active=True,
        )

        self.nav_clientes = GlassNavItem(
            "Clientes",
        )

        self.nav_servicios = GlassNavItem(
            "Servicios",
        )

        self.nav_caja = GlassNavItem(
            "Caja",
        )

        self.nav_inicio.setMinimumWidth(88)
        self.nav_clientes.setMinimumWidth(82)
        self.nav_servicios.setMinimumWidth(88)
        self.nav_caja.setMinimumWidth(64)

        root.addWidget(self.nav_inicio)

        root.addSpacing(6)

        root.addWidget(self.nav_clientes)

        root.addSpacing(6)

        root.addWidget(self.nav_servicios)

        root.addSpacing(6)

        root.addWidget(self.nav_caja)

        # ---------------------------------------------------------
        # Space between navigation and Emme
        # ---------------------------------------------------------

        root.addSpacing(28)

        # ---------------------------------------------------------
        # Emme / Search
        # ---------------------------------------------------------

        self.search_control = SearchControl()

        self.search_control.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed,
        )

        self.search_control.setMinimumWidth(300)
        self.search_control.setMaximumWidth(520)

        root.addWidget(self.search_control)

        # ---------------------------------------------------------
        # Flexible space before right controls
        # ---------------------------------------------------------

        root.addStretch(1)

        # ---------------------------------------------------------
        # Notifications
        # ---------------------------------------------------------

        self.notification_button = (
            GlassNotificationButton()
        )

        self.notification_button.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed,
        )

        root.addWidget(
            self.notification_button
        )

        root.addSpacing(6)

        # ---------------------------------------------------------
        # Settings
        # ---------------------------------------------------------

        self.settings_button = SettingsButton()

        self.settings_button.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed,
        )

        root.addWidget(
            self.settings_button
        )

        root.addSpacing(6)

        # ---------------------------------------------------------
        # Session
        # ---------------------------------------------------------

        self.session_button = GlassSessionButton()

        self.session_button.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Fixed,
        )

        root.addWidget(
            self.session_button
        )

    # -------------------------------------------------------------
    # Public access
    # -------------------------------------------------------------

    def navigation_items(self):
        return {
            "inicio": self.nav_inicio,
            "clientes": self.nav_clientes,
            "servicios": self.nav_servicios,
            "caja": self.nav_caja,
        }

    def notification(self):
        return self.notification_button

    def settings(self):
        return self.settings_button

    def session(self):
        return self.session_button

    def search(self):
        return self.search_control


# -----------------------------------------------------------------
# Visual laboratory
# -----------------------------------------------------------------

if __name__ == "__main__":
    import sys

    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)

    window = QWidget()

    window.setWindowTitle(
        "eShokFix • Glass Navigation Shell"
    )

    window.resize(
        1280,
        180,
    )

    window.setStyleSheet(
        """
        QWidget {
            background: rgb(247, 244, 250);
        }
        """
    )

    layout = QVBoxLayout(window)

    layout.setContentsMargins(
        0,
        24,
        0,
        24,
    )

    shell = GlassNavigationShell()

    layout.addWidget(shell)

    window.show()

    sys.exit(app.exec())