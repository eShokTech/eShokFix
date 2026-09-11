from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_card import GlassCard
from app.ui.components.status_pill import StatusPill


class StatusPillTest(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • Status Pill"
        )

        self.resize(860, 620)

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
            "BADGES • STATUS"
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
            "Status Pill"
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
            "Estados de servicio • finanzas • garantía"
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

        layout = QVBoxLayout(card)

        layout.setContentsMargins(
            28,
            26,
            28,
            26,
        )

        layout.setSpacing(20)

        service_title = QLabel(
            "Estados de servicio"
        )

        service_title.setStyleSheet(
            """
            QLabel {
                color: #51465A;
                font-size: 13px;
                font-weight: 600;
            }
            """
        )

        layout.addWidget(service_title)

        service_grid = QGridLayout()

        service_grid.setHorizontalSpacing(14)
        service_grid.setVerticalSpacing(12)

        service_states = [
            StatusPill(StatusPill.REGISTERED),
            StatusPill(StatusPill.IN_PROGRESS),
            StatusPill(StatusPill.DELIVERED),
        ]

        service_labels = [
            "Recepción",
            "Proceso",
            "Entrega",
        ]

        for column, (
            label_text,
            pill,
        ) in enumerate(
            zip(
                service_labels,
                service_states,
            )
        ):

            container = QWidget()

            container_layout = QVBoxLayout(
                container
            )

            container_layout.setContentsMargins(
                0,
                0,
                0,
                0,
            )

            container_layout.setSpacing(7)

            label = QLabel(
                label_text
            )

            label.setStyleSheet(
                """
                QLabel {
                    color: #766B80;
                    font-size: 11px;
                }
                """
            )

            container_layout.addWidget(
                label
            )

            container_layout.addWidget(
                pill
            )

            service_grid.addWidget(
                container,
                0,
                column,
            )

        layout.addLayout(
            service_grid
        )

        finance_title = QLabel(
            "Finanzas"
        )

        finance_title.setStyleSheet(
            """
            QLabel {
                color: #51465A;
                font-size: 13px;
                font-weight: 600;
            }
            """
        )

        layout.addWidget(
            finance_title
        )

        finance_grid = QGridLayout()

        finance_grid.setHorizontalSpacing(14)
        finance_grid.setVerticalSpacing(12)

        finance_states = [
            StatusPill(StatusPill.QUOTE),
            StatusPill(StatusPill.PENDING),
            StatusPill(StatusPill.PAID),
        ]

        finance_labels = [
            "Cotización",
            "Pendiente",
            "Liquidado",
        ]

        for column, (
            label_text,
            pill,
        ) in enumerate(
            zip(
                finance_labels,
                finance_states,
            )
        ):

            container = QWidget()

            container_layout = QVBoxLayout(
                container
            )

            container_layout.setContentsMargins(
                0,
                0,
                0,
                0,
            )

            container_layout.setSpacing(7)

            label = QLabel(
                label_text
            )

            label.setStyleSheet(
                """
                QLabel {
                    color: #766B80;
                    font-size: 11px;
                }
                """
            )

            container_layout.addWidget(
                label
            )

            container_layout.addWidget(
                pill
            )

            finance_grid.addWidget(
                container,
                0,
                column,
            )

        layout.addLayout(
            finance_grid
        )

        warranty_title = QLabel(
            "Garantía"
        )

        warranty_title.setStyleSheet(
            """
            QLabel {
                color: #51465A;
                font-size: 13px;
                font-weight: 600;
            }
            """
        )

        layout.addWidget(
            warranty_title
        )

        warranty_grid = QGridLayout()

        warranty_grid.setHorizontalSpacing(14)
        warranty_grid.setVerticalSpacing(12)

        warranty_states = [
            StatusPill(
                StatusPill.WARRANTY_ACTIVE
            ),
            StatusPill(
                StatusPill.WARRANTY_EXPIRED
            ),
        ]

        warranty_labels = [
            "Vigente",
            "Vencida",
        ]

        for column, (
            label_text,
            pill,
        ) in enumerate(
            zip(
                warranty_labels,
                warranty_states,
            )
        ):

            container = QWidget()

            container_layout = QVBoxLayout(
                container
            )

            container_layout.setContentsMargins(
                0,
                0,
                0,
                0,
            )

            container_layout.setSpacing(7)

            label = QLabel(
                label_text
            )

            label.setStyleSheet(
                """
                QLabel {
                    color: #766B80;
                    font-size: 11px;
                }
                """
            )

            container_layout.addWidget(
                label
            )

            container_layout.addWidget(
                pill
            )

            warranty_grid.addWidget(
                container,
                0,
                column,
            )

        layout.addLayout(
            warranty_grid
        )

        footer = QLabel(
            "Información semántica • visual limpia • sin interacción"
        )

        footer.setStyleSheet(
            """
            QLabel {
                color: #8A8190;
                font-size: 11px;
            }
            """
        )

        layout.addStretch()

        layout.addWidget(
            footer
        )


if __name__ == "__main__":

    app = QApplication([])

    window = StatusPillTest()

    window.show()

    app.exec()