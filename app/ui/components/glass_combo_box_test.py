import sys

from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_combo_box import GlassComboBox


class GlassComboBoxTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix - Glass ComboBox Lab"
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
            "Glass ComboBox"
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
            "BurbujasGlass · Selección"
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

        technician = GlassComboBox()

        technician.setPlaceholderText(
            "Seleccionar técnico"
        )

        technician.addItems(
            [
                "Alexis",
                "Técnico 2",
                "Técnico 3",
            ]
        )

        brand = GlassComboBox()

        brand.setPlaceholderText(
            "Seleccionar marca"
        )

        brand.addItems(
            [
                "Apple",
                "Samsung",
                "Motorola",
                "Xiaomi",
            ]
        )

        status = GlassComboBox()

        status.setPlaceholderText(
            "Seleccionar estado"
        )

        status.addItems(
            [
                "REGISTRADO",
                "EN PROCESO",
                "ENTREGADO",
            ]
        )

        row.addWidget(
            technician
        )

        row.addWidget(
            brand
        )

        row.addWidget(
            status
        )

        layout.addLayout(
            row
        )

        layout.addSpacing(
            24
        )

        hint = QLabel(
            "Prueba hover, focus y despliega cada selección."
        )

        hint.setStyleSheet(
            """
            QLabel {
                color: #958E9F;
                font-size: 11px;
                background: transparent;
            }
            """
        )

        layout.addWidget(
            hint
        )

        layout.addStretch()


if __name__ == "__main__":
    app = QApplication(
        sys.argv
    )

    window = GlassComboBoxTest()

    window.show()

    sys.exit(
        app.exec()
    )