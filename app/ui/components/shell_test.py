import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_header import SettingsButton
from app.ui.components.glass_nav_item import GlassNavItem
from app.ui.components.search_control import SearchControl


class NotificationButton(QWidget):
    """
    Placeholder visual para el futuro control de notificaciones.

    No es el componente definitivo.
    Existe únicamente para probar la distribución del shell.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFixedSize(40, 40)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)

        layout.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        icon = QLabel("•")

        icon.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        icon.setFixedSize(40, 40)

        icon.setStyleSheet(
            """
            QLabel {
                background: rgba(255, 255, 255, 150);
                color: rgba(99, 63, 160, 190);
                border: 1px solid rgba(180, 165, 195, 100);
                border-radius: 20px;
                font-family: "Segoe UI";
                font-size: 22px;
                font-weight: 700;
            }
            """
        )

        layout.addWidget(icon)


class SessionButton(QLabel):
    """
    Placeholder visual del control de sesión.

    Futuramente:
        - Cambiar usuario
        - Salir de la aplicación
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFixedSize(40, 40)

        self.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setStyleSheet(
            """
            QLabel {
                background: rgba(255, 255, 255, 150);
                color: #633FA0;
                border: 1px solid rgba(180, 165, 195, 100);
                border-radius: 20px;
                font-family: "Segoe UI";
                font-size: 12px;
                font-weight: 700;
            }
            """
        )

        self.setText("A")


class ShellTest(QWidget):
    """
    eShokFix Shell Visual Lab.

    Este laboratorio prueba únicamente la composición
    del encabezado final utilizando componentes reales.

    Componentes utilizados:
        - AppCanvas
        - GlassNavItem
        - SearchControl
        - SettingsButton

    Los controles de notificaciones y sesión son placeholders
    exclusivamente para probar distribución.
    """

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix - Shell Visual Lab"
        )

        self.resize(
            1600,
            900,
        )

        self._build_ui()

    def _build_ui(self):
        canvas = AppCanvas(self)

        root = QVBoxLayout(canvas)

        root.setContentsMargins(
            42,
            26,
            42,
            36,
        )

        root.setSpacing(
            0
        )

        # ==========================================================
        # HEADER
        # ==========================================================

        header = QWidget(canvas)

        header.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        header.setFixedHeight(
            72
        )

        header_layout = QHBoxLayout(header)

        header_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        header_layout.setSpacing(
            0
        )

        # ----------------------------------------------------------
        # LOGO
        # ----------------------------------------------------------

        logo = QLabel(
            "eShokFix"
        )

        logo.setMinimumWidth(
            180
        )

        logo.setSizePolicy(
            QSizePolicy.Policy.Fixed,
            QSizePolicy.Policy.Preferred,
        )

        logo.setStyleSheet(
            """
            QLabel {
                background: transparent;
                color: #342B3D;
                font-family: "Segoe UI";
                font-size: 22px;
                font-weight: 700;
            }
            """
        )

        header_layout.addWidget(
            logo,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # ----------------------------------------------------------
        # CENTRO
        # ----------------------------------------------------------

        center = QWidget(header)

        center.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        center_layout = QHBoxLayout(center)

        center_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        center_layout.setSpacing(
            9
        )

        center_layout.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.nav_items = []

        items = [
            ("Inicio", True),
            ("Clientes", False),
            ("Servicios", False),
            ("Caja", False),
        ]

        for text, active in items:
            button = GlassNavItem(
                text,
                center,
                active=active,
            )

            button.setFixedHeight(
                40
            )

            if text == "Inicio":
                button.setFixedWidth(
                    92
                )
            elif text == "Clientes":
                button.setFixedWidth(
                    94
                )
            elif text == "Servicios":
                button.setFixedWidth(
                    104
                )
            else:
                button.setFixedWidth(
                    78
                )

            button.clicked.connect(
                lambda checked=False,
                current=button:
                self._set_active(current)
            )

            self.nav_items.append(
                button
            )

            center_layout.addWidget(
                button
            )

        header_layout.addStretch(
            1
        )

        header_layout.addWidget(
            center,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        header_layout.addStretch(
            1
        )

        # ----------------------------------------------------------
        # SEARCH + EMME
        # ----------------------------------------------------------

        search = SearchControl(
            header
        )

        search.setFixedHeight(
            42
        )

        search.setMinimumWidth(
            330
        )

        search.setMaximumWidth(
            420
        )

        header_layout.addWidget(
            search,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        self.search = search

        # ----------------------------------------------------------
        # ACCIONES DERECHA
        # ----------------------------------------------------------

        actions = QWidget(header)

        actions.setFixedWidth(
            142
        )

        actions.setFixedHeight(
            72
        )

        actions.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        actions_layout = QHBoxLayout(actions)

        actions_layout.setContentsMargins(
            18,
            0,
            0,
            0,
        )

        actions_layout.setSpacing(
            8
        )

        actions_layout.setAlignment(
            Qt.AlignmentFlag.AlignVCenter
        )

        # Notificaciones
        notifications = NotificationButton(
            actions
        )

        actions_layout.addWidget(
            notifications
        )

        self.notifications = notifications

        # Configuración
        settings = SettingsButton(
            actions
        )

        actions_layout.addWidget(
            settings
        )

        self.settings = settings

        # Sesión
        session = SessionButton(
            actions
        )

        actions_layout.addWidget(
            session
        )

        self.session = session

        header_layout.addWidget(
            actions,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        root.addWidget(
            header,
            0,
        )

        # ==========================================================
        # WORKSPACE
        # ==========================================================

        workspace = QWidget(canvas)

        workspace.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        workspace_layout = QVBoxLayout(
            workspace
        )

        workspace_layout.setContentsMargins(
            8,
            54,
            8,
            0,
        )

        workspace_layout.setSpacing(
            8
        )

        title = QLabel(
            "Shell de eShokFix"
        )

        title.setStyleSheet(
            """
            QLabel {
                background: transparent;
                color: #292532;
                font-family: "Segoe UI";
                font-size: 30px;
                font-weight: 700;
            }
            """
        )

        subtitle = QLabel(
            "Laboratorio de composición visual del espacio principal."
        )

        subtitle.setStyleSheet(
            """
            QLabel {
                background: transparent;
                color: #6F6879;
                font-family: "Segoe UI";
                font-size: 12px;
                font-weight: 400;
            }
            """
        )

        workspace_layout.addWidget(
            title
        )

        workspace_layout.addWidget(
            subtitle
        )

        workspace_layout.addStretch(
            1
        )

        root.addWidget(
            workspace,
            1,
        )

        self.canvas = canvas

    def _set_active(self, current):
        for item in self.nav_items:
            item.set_active(
                item is current
            )


if __name__ == "__main__":
    app = QApplication(
        sys.argv
    )

    window = ShellTest()

    window.showMaximized()

    sys.exit(
        app.exec()
    )