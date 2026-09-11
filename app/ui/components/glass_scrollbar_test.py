from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QScrollArea,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_scrollbar import GlassScrollBar


class GlassScrollBarTest(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • Glass ScrollBar"
        )

        self.resize(860, 650)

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
            "FOUNDATIONS"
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
            "Glass ScrollBar"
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
            "Vertical + horizontal • hover • press • profundidad Glass"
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
            24,
            24,
            24,
        )

        card_layout.setSpacing(14)

        label = QLabel(
            "Área desplazable"
        )

        label.setStyleSheet(
            """
            QLabel {
                color: #51465A;
                font-size: 13px;
                font-weight: 600;
            }
            """
        )

        card_layout.addWidget(label)

        scroll = QScrollArea()

        scroll.setWidgetResizable(True)

        scroll.setFrameShape(
            QScrollArea.Shape.NoFrame
        )

        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOn
        )

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOn
        )

        scroll.setStyleSheet(
            """
            QScrollArea {
                background: transparent;
                border: none;
            }

            QWidget {
                background: transparent;
            }
            """
        )

        scroll.setVerticalScrollBar(
            GlassScrollBar(
                Qt.Orientation.Vertical,
                scroll,
            )
        )

        scroll.setHorizontalScrollBar(
            GlassScrollBar(
                Qt.Orientation.Horizontal,
                scroll,
            )
        )

        content = QWidget()

        content.setMinimumSize(
            980,
            820,
        )

        content_layout = QVBoxLayout(content)

        content_layout.setContentsMargins(
            10,
            10,
            10,
            10,
        )

        content_layout.setSpacing(10)

        for number in range(1, 21):

            row = QHBoxLayout()

            row.setSpacing(10)

            for column in range(1, 5):

                item = QLabel(
                    f"Elemento {number:02d}-{column}"
                )

                item.setFixedSize(
                    210,
                    38,
                )

                item.setStyleSheet(
                    """
                    QLabel {
                        background: rgba(255, 255, 255, 145);
                        border: 1px solid rgba(214, 204, 220, 110);
                        border-radius: 10px;
                        padding-left: 12px;
                        color: #51465A;
                        font-size: 12px;
                    }
                    """
                )

                row.addWidget(item)

            content_layout.addLayout(row)

        content_layout.addStretch()

        scroll.setWidget(content)

        card_layout.addWidget(
            scroll,
            1,
        )

        status = QLabel(
            "Prueba ambas barras • mueve • pasa el cursor • presiona"
        )

        status.setStyleSheet(
            """
            QLabel {
                color: #766B80;
                font-size: 11px;
            }
            """
        )

        card_layout.addWidget(status)


if __name__ == "__main__":

    app = QApplication([])

    window = GlassScrollBarTest()

    window.show()

    app.exec()