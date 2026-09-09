import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_nav_item import GlassNavItem


class NavTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix - Navigation Lab"
        )

        self.resize(
            1100,
            620,
        )

        canvas = AppCanvas(self)

        layout = QVBoxLayout(canvas)

        layout.setContentsMargins(
            70,
            70,
            70,
            70,
        )

        layout.setSpacing(28)

        title = QLabel(
            "eShokFix"
        )

        title.setStyleSheet(
            """
            QLabel {
                color: #292532;
                font-size: 28px;
                font-weight: 700;
                background: transparent;
            }
            """
        )

        subtitle = QLabel(
            "Navigation · Liquid Glass Lab"
        )

        subtitle.setStyleSheet(
            """
            QLabel {
                color: #6F6879;
                font-size: 12px;
                background: transparent;
            }
            """
        )

        navigation = QWidget()

        navigation.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        nav_layout = QHBoxLayout(
            navigation
        )

        nav_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        nav_layout.setSpacing(6)

        items = [
            ("Inicio", True),
            ("Clientes", False),
            ("Servicios", False),
            ("Inventario", False),
            ("Caja", False),
            ("Reportes", False),
        ]

        for text, active in items:
            button = GlassNavItem(
                text,
                navigation,
                active=active,
            )

            button.setMinimumWidth(
                92
            )

            nav_layout.addWidget(
                button
            )

        nav_layout.addStretch()

        info = QLabel(
            "Pasa el cursor · haz click · observa la iluminación"
        )

        info.setStyleSheet(
            """
            QLabel {
                color: #958E9F;
                font-size: 11px;
                background: transparent;
            }
            """
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(8)
        layout.addWidget(navigation)
        layout.addSpacing(20)
        layout.addWidget(info)

        layout.addStretch()

        self.canvas = canvas


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = NavTest()
    window.show()

    sys.exit(
        app.exec()
    )