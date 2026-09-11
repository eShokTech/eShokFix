import sys

from PySide6.QtWidgets import (
    QApplication,
    QVBoxLayout,
    QLabel,
    QWidget,
)

from app.ui.components.glass_breadcrumb import GlassBreadcrumb


class GlassBreadcrumbTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • GlassBreadcrumb Lab"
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
            60,
            55,
            60,
            55,
        )

        layout.setSpacing(28)

        title = QLabel(
            "GlassBreadcrumb"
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
            "Navigation hierarchy"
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

        breadcrumb_1 = GlassBreadcrumb(
            [
                "Clientes",
                "Juan Pérez",
                "iPhone 13",
                "Expediente",
            ]
        )

        breadcrumb_2 = GlassBreadcrumb(
            [
                "Servicios",
                "#ES-1042",
                "Expediente",
            ]
        )

        breadcrumb_3 = GlassBreadcrumb(
            [
                "Inicio",
            ]
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)

        layout.addSpacing(10)

        layout.addWidget(
            breadcrumb_1
        )

        layout.addWidget(
            breadcrumb_2
        )

        layout.addWidget(
            breadcrumb_3
        )

        layout.addStretch()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = GlassBreadcrumbTest()
    window.show()

    sys.exit(app.exec())