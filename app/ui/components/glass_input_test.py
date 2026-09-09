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
from app.ui.components.glass_input import GlassInput


class GlassInputTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix - Glass Input Lab"
        )

        self.resize(
            1100,
            620,
        )

        canvas = AppCanvas(self)

        layout = QVBoxLayout(
            canvas
        )

        layout.setContentsMargins(
            70,
            60,
            70,
            60,
        )

        layout.setSpacing(
            14
        )

        title = QLabel(
            "Glass Input"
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
            "BurbujasGlass · Entrada de texto"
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

        layout.addWidget(
            title
        )

        layout.addWidget(
            subtitle
        )

        layout.addSpacing(
            28
        )

        row = QHBoxLayout()

        row.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        row.setSpacing(
            12
        )

        client = GlassInput()

        client.setPlaceholderText(
            "Nombre del cliente"
        )

        phone = GlassInput()

        phone.setPlaceholderText(
            "Teléfono"
        )

        folio = GlassInput()

        folio.setPlaceholderText(
            "Folio del servicio"
        )

        row.addWidget(
            client
        )

        row.addWidget(
            phone
        )

        row.addWidget(
            folio
        )

        layout.addLayout(
            row
        )

        layout.addSpacing(
            24
        )

        label = QLabel(
            "Haz clic en cada campo para comprobar el estado Focus."
        )

        label.setStyleSheet(
            """
            QLabel {
                color: #958E9F;
                font-size: 11px;
                background: transparent;
            }
            """
        )

        layout.addWidget(
            label
        )

        layout.addStretch()


if __name__ == "__main__":
    app = QApplication(
        sys.argv
    )

    window = GlassInputTest()

    window.show()

    sys.exit(
        app.exec()
    )