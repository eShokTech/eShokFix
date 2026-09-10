from PySide6.QtCore import QDate
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_date_picker import GlassDatePicker


class GlassDatePickerTest(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("eShokFix • Glass Date Picker")
        self.resize(760, 560)

        self.setStyleSheet(
            """
            QMainWindow {
                background: #FAF9FC;
            }

            QLabel {
                color: #292532;
                background: transparent;
                border: none;
                padding: 0px;
                margin: 0px;
            }

            QLabel:focus {
                outline: none;
                border: none;
                background: transparent;
            }
            """
        )

        central = QWidget()
        self.setCentralWidget(central)

        layout = QVBoxLayout(central)
        layout.setContentsMargins(48, 42, 48, 42)
        layout.setSpacing(24)

        # ---------------------------------------------
        # Title
        # ---------------------------------------------

        title = QLabel("Special Controls")

        title_font = QFont()
        title_font.setPixelSize(25)
        title_font.setWeight(QFont.Weight.DemiBold)
        title.setFont(title_font)

        layout.addWidget(title)

        # ---------------------------------------------
        # Subtitle
        # ---------------------------------------------

        subtitle = QLabel(
            "Glass Date Picker • laboratorio visual"
        )

        subtitle_font = QFont()
        subtitle_font.setPixelSize(13)
        subtitle.setFont(subtitle_font)

        subtitle.setStyleSheet(
            """
            QLabel {
                color: #958E9F;
                background: transparent;
                border: none;
                padding: 0px;
            }
            """
        )

        layout.addWidget(subtitle)

        # ---------------------------------------------
        # Card
        # ---------------------------------------------

        card = QFrame()
        card.setStyleSheet(
            """
            QFrame {
                background: rgba(255,255,255,235);
                border: 1px solid rgba(218,210,224,180);
                border-radius: 22px;
            }
            """
        )

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(
            28, 28, 28, 28
        )
        card_layout.setSpacing(12)

        # ---------------------------------------------
        # Fecha de recepción
        # ---------------------------------------------

        label = QLabel("Fecha de recepción")

        label_font = QFont()
        label_font.setPixelSize(13)
        label_font.setWeight(
            QFont.Weight.DemiBold
        )

        label.setFont(label_font)

        label.setStyleSheet(
            """
            QLabel {
                color: #292532;
                background: transparent;
                border: none;
                padding: 0px;
                margin: 0px;
            }
            """
        )

        picker = GlassDatePicker()
        picker.setPlaceholderText(
            "Seleccionar fecha"
        )

        # ---------------------------------------------
        # Fecha de entrega
        # ---------------------------------------------

        label2 = QLabel("Fecha de entrega")
        label2.setFont(label_font)

        label2.setStyleSheet(
            """
            QLabel {
                color: #292532;
                background: transparent;
                border: none;
                padding: 0px;
                margin: 0px;
            }
            """
        )

        picker2 = GlassDatePicker()
        picker2.setDate(
            QDate.currentDate().addDays(3)
        )

        # ---------------------------------------------
        # Estado
        # ---------------------------------------------

        status = QLabel(
            "Selecciona una fecha..."
        )

        status.setStyleSheet(
            """
            QLabel {
                color: #958E9F;
                background: transparent;
                border: none;
                padding: 6px 0px 0px 0px;
                margin: 0px;
            }
            """
        )

        picker.dateChanged.connect(
            lambda date: status.setText(
                "Recepción: "
                + date.toString("dd/MM/yyyy")
            )
        )

        picker2.dateChanged.connect(
            lambda date: status.setText(
                "Entrega: "
                + date.toString("dd/MM/yyyy")
            )
        )

        card_layout.addWidget(label)
        card_layout.addWidget(picker)

        card_layout.addSpacing(8)

        card_layout.addWidget(label2)
        card_layout.addWidget(picker2)

        card_layout.addWidget(status)

        layout.addWidget(card)

        layout.addStretch()

        # ---------------------------------------------
        # Información
        # ---------------------------------------------

        info = QLabel(
            "Prueba: hover • click • navegación de mes "
            "• selección • focus"
        )

        info.setStyleSheet(
            """
            QLabel {
                color: #958E9F;
                background: transparent;
                border: none;
                padding: 0px;
                margin: 0px;
            }
            """
        )

        layout.addWidget(info)


if __name__ == "__main__":
    app = QApplication.instance()

    if app is None:
        app = QApplication([])

    window = GlassDatePickerTest()
    window.show()

    app.exec()