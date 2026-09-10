import sys

from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_list import GlassList


class GlassListTest(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • Glass List"
        )

        self.resize(
            760,
            620,
        )

        canvas = AppCanvas(self)

        self.setCentralWidget(canvas)

        root = QVBoxLayout(canvas)

        root.setContentsMargins(
            58,
            48,
            58,
            52,
        )

        root.setSpacing(20)

        eyebrow = QLabel(
            "SPECIAL CONTROLS"
        )

        eyebrow.setStyleSheet(
            """
            QLabel {
                color: #8C65B5;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1px;
            }
            """
        )

        root.addWidget(eyebrow)

        title = QLabel(
            "Glass List"
        )

        title.setStyleSheet(
            """
            QLabel {
                color: #30263A;
                font-size: 26px;
                font-weight: 700;
            }
            """
        )

        root.addWidget(title)

        description = QLabel(
            "Lista limpia con iluminación Glass, "
            "hover dinámico y selección suave."
        )

        description.setStyleSheet(
            """
            QLabel {
                color: #766B80;
                font-size: 12px;
            }
            """
        )

        root.addWidget(description)

        card = GlassCard(
            tint="soft",
            radius=26,
            shadow=True,
        )

        root.addWidget(card, 1)

        card_layout = QVBoxLayout(card)

        card_layout.setContentsMargins(
            24,
            22,
            24,
            24,
        )

        card_layout.setSpacing(14)

        label = QLabel(
            "Servicios recientes"
        )

        label.setStyleSheet(
            """
            QLabel {
                color: #332D38;
                font-size: 15px;
                font-weight: 650;
            }
            """
        )

        card_layout.addWidget(label)

        self.list = GlassList()

        items = [
            "Samsung Galaxy A16 5G",
            "iPhone 13",
            "Motorola Moto G54",
            "Xiaomi Redmi Note 13",
            "Honor 400 Pro",
            "OnePlus Nord N200 5G",
        ]

        for text in items:
            self.list.addItem(text)

        card_layout.addWidget(
            self.list,
            1,
        )

        status = QLabel(
            "Hover sobre una fila • "
            "haz clic para seleccionar"
        )

        status.setStyleSheet(
            """
            QLabel {
                color: #8A8090;
                font-size: 11px;
            }
            """
        )

        card_layout.addWidget(status)


def main():

    app = QApplication(sys.argv)

    window = GlassListTest()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()