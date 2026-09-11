import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_section_header import GlassSectionHeader


class GlassSectionHeaderTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("eShokFix • GlassSectionHeader Lab")
        self.resize(720, 420)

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
            60,
            70,
            60,
        )

        layout.setSpacing(26)

        title = QLabel(
            "GlassSectionHeader"
        )

        title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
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
            "Quiet Glass hierarchy"
        )

        subtitle.setAlignment(
            Qt.AlignmentFlag.AlignCenter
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

        header = GlassSectionHeader(
            "Clientes",
            "Personas registradas y datos de contacto",
        )

        header2 = GlassSectionHeader(
            "Servicios",
            "Órdenes de servicio activas",
        )

        header3 = GlassSectionHeader(
            "Expediente",
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(10)
        layout.addWidget(header)
        layout.addWidget(header2)
        layout.addWidget(header3)
        layout.addStretch()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = GlassSectionHeaderTest()
    window.show()

    sys.exit(app.exec())