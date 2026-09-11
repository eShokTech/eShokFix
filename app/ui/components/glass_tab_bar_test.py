import sys

from PySide6.QtWidgets import (
    QApplication,
    QVBoxLayout,
    QLabel,
    QWidget,
)

from app.ui.components.glass_tab_bar import GlassTabBar


class GlassTabBarTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • GlassTabBar Lab"
        )

        self.resize(
            760,
            430,
        )

        self.setStyleSheet(
            """
            QWidget {
                background: #F7F4FB;
            }
            """
        )

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            70,
            65,
            70,
            65,
        )

        layout.setSpacing(24)

        title = QLabel(
            "GlassTabBar"
        )

        title.setStyleSheet(
            """
            QLabel {
                color: #633FA0;
                background: transparent;
                font-family: "Segoe UI";
                font-size: 20px;
                font-weight: 600;
            }
            """
        )

        subtitle = QLabel(
            "Selección de sección"
        )

        subtitle.setStyleSheet(
            """
            QLabel {
                color: rgba(99, 63, 160, 145);
                background: transparent;
                font-family: "Segoe UI";
                font-size: 12px;
            }
            """
        )

        tabs = GlassTabBar(
            [
                "General",
                "Diagnóstico",
                "Evidencia",
                "Garantía",
            ]
        )

        tabs_2 = GlassTabBar(
            [
                "Información",
                "Servicios",
                "Historial",
            ]
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)

        layout.addSpacing(14)

        layout.addWidget(tabs)

        layout.addWidget(tabs_2)

        layout.addStretch()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = GlassTabBarTest()
    window.show()

    sys.exit(app.exec())