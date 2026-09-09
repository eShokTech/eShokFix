import sys

from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.status_pill import StatusPill


class StatusTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix - Status Pill Lab"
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

        layout.setSpacing(12)

        title = QLabel(
            "Status Pill"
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
            "Semantic states · UIGlass"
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
            24
        )

        grid = QGridLayout()

        grid.setHorizontalSpacing(
            40
        )

        grid.setVerticalSpacing(
            18
        )

        statuses = [
            StatusPill.REGISTERED,
            StatusPill.IN_PROGRESS,
            StatusPill.DELIVERED,
            StatusPill.QUOTE,
            StatusPill.PENDING,
            StatusPill.PAID,
            StatusPill.WARRANTY_ACTIVE,
            StatusPill.WARRANTY_EXPIRED,
        ]

        for index, status in enumerate(
            statuses
        ):
            row = index // 2
            column = index % 2

            label = QLabel(
                status.title()
            )

            label.setStyleSheet(
                """
                QLabel {
                    color: #6F6879;
                    font-size: 11px;
                    background: transparent;
                }
                """
            )

            pill = StatusPill(
                status
            )

            cell = QWidget()

            cell_layout = QVBoxLayout(
                cell
            )

            cell_layout.setContentsMargins(
                0,
                0,
                0,
                0,
            )

            cell_layout.setSpacing(
                6
            )

            cell_layout.addWidget(
                label
            )

            cell_layout.addWidget(
                pill
            )

            grid.addWidget(
                cell,
                row,
                column,
            )

        layout.addLayout(
            grid
        )

        layout.addStretch()

        info = QLabel(
            "Estados informativos · compactos · reutilizables"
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

        layout.addWidget(
            info
        )


if __name__ == "__main__":
    app = QApplication(
        sys.argv
    )

    window = StatusTest()

    window.show()

    sys.exit(
        app.exec()
    )