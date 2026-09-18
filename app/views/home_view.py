from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.services.service_order_service import get_service_orders


class StatCard(QFrame):
    def __init__(self, title: str, value: str, subtitle: str, parent=None):
        super().__init__(parent)

        self.setObjectName("statCard")
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        self.setMinimumHeight(118)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(4)

        title_label = QLabel(title)
        title_label.setObjectName("statTitle")

        value_label = QLabel(value)
        value_label.setObjectName("statValue")

        subtitle_label = QLabel(subtitle)
        subtitle_label.setObjectName("statSubtitle")

        layout.addWidget(title_label)
        layout.addWidget(value_label)
        layout.addWidget(subtitle_label)

        self.setStyleSheet(
            """
            #statCard {
                background: rgba(255, 255, 255, 175);
                border: 1px solid rgba(145, 110, 190, 55);
                border-radius: 18px;
            }

            #statTitle {
                color: #746783;
                font-size: 13px;
                font-weight: 600;
            }

            #statValue {
                color: #4d3b61;
                font-size: 30px;
                font-weight: 700;
            }

            #statSubtitle {
                color: #91879c;
                font-size: 11px;
            }
            """
        )


class HomeView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("homeView")
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(28, 22, 28, 28)
        self.main_layout.setSpacing(18)

        self.build_ui()
        self.refresh_data()

    def build_ui(self):
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title = QLabel("Resumen del taller")
        title.setObjectName("homeTitle")

        subtitle = QLabel(
            "Todo lo importante de eShokFix, de un vistazo."
        )
        subtitle.setObjectName("homeSubtitle")

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        self.date_label = QLabel()
        self.date_label.setObjectName("homeDate")
        self.date_label.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        header_layout.addLayout(title_box)
        header_layout.addStretch()
        header_layout.addWidget(self.date_label)

        self.main_layout.addLayout(header_layout)

        self.stats_layout = QGridLayout()
        self.stats_layout.setHorizontalSpacing(14)
        self.stats_layout.setVerticalSpacing(14)

        self.main_layout.addLayout(self.stats_layout)

        lower_layout = QHBoxLayout()
        lower_layout.setSpacing(14)

        self.recent_frame = self.create_panel(
            "Servicios recientes",
        )

        self.alerts_frame = self.create_panel(
            "Atención",
        )

        lower_layout.addWidget(self.recent_frame, 2)
        lower_layout.addWidget(self.alerts_frame, 1)

        self.main_layout.addLayout(lower_layout, 1)

        self.setStyleSheet(
            """
            #homeTitle {
                color: #49375b;
                font-size: 27px;
                font-weight: 700;
            }

            #homeSubtitle {
                color: #81768e;
                font-size: 13px;
            }

            #homeDate {
                color: #8b7d99;
                font-size: 12px;
                padding-right: 4px;
            }

            #homePanel {
                background: rgba(255, 255, 255, 145);
                border: 1px solid rgba(145, 110, 190, 45);
                border-radius: 18px;
            }

            #panelTitle {
                color: #5b466e;
                font-size: 15px;
                font-weight: 700;
            }

            #panelItem {
                color: #6f6478;
                font-size: 12px;
                padding: 7px 0;
            }

            #emptyItem {
                color: #9b91a3;
                font-size: 12px;
                padding: 12px 0;
            }
            """
        )

    def create_panel(self, title_text: str):
        frame = QFrame()
        frame.setObjectName("homePanel")

        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 17, 20, 17)
        layout.setSpacing(7)

        title = QLabel(title_text)
        title.setObjectName("panelTitle")

        layout.addWidget(title)

        if title_text == "Servicios recientes":
            self.recent_layout = layout
        else:
            self.alerts_layout = layout

        return frame

    def refresh_data(self):
        from datetime import datetime

        now = datetime.now()

        self.date_label.setText(
            now.strftime("%d/%m/%Y")
        )

        try:
            orders = get_service_orders()
        except Exception as exc:
            self.populate_error(exc)
            return

        registered = 0
        repairing = 0
        ready = 0

        for order in orders:
            if order.status in {
                "REGISTRADO",
                "DIAGNÓSTICO",
                "ESPERANDO AUTORIZACIÓN",
            }:
                registered += 1

            elif order.status == "EN REPARACIÓN":
                repairing += 1

            elif order.status == "LISTO":
                ready += 1

        self.clear_layout(self.stats_layout)

        self.stats_layout.addWidget(
            StatCard(
                "RECIBIDOS",
                str(registered),
                "Pendientes de atención",
            ),
            0,
            0,
        )

        self.stats_layout.addWidget(
            StatCard(
                "EN REPARACIÓN",
                str(repairing),
                "Trabajo activo",
            ),
            0,
            1,
        )

        self.stats_layout.addWidget(
            StatCard(
                "LISTOS",
                str(ready),
                "Esperando entrega",
            ),
            0,
            2,
        )

        self.populate_recent(orders[:5])
        self.populate_alerts(orders)

    def populate_recent(self, orders):
        self.clear_layout(
            self.recent_layout,
            keep_first=True,
        )

        if not orders:
            label = QLabel("Todavía no hay servicios registrados.")
            label.setObjectName("emptyItem")
            self.recent_layout.addWidget(label)
            return

        for order in orders:
            customer = order.customer_name or "Cliente sin nombre"

            device_text = (
                order.failure_description
                or "Servicio sin descripción"
            )

            text = (
                f"{order.folio}   ·   "
                f"{customer}   ·   "
                f"{device_text}"
            )

            label = QLabel(text)
            label.setObjectName("panelItem")
            label.setWordWrap(True)

            self.recent_layout.addWidget(label)

    def populate_alerts(self, orders):
        self.clear_layout(
            self.alerts_layout,
            keep_first=True,
        )

        alerts = []

        for order in orders:
            if order.status == "LISTO":
                alerts.append(
                    f"• {order.folio} está listo para entrega."
                )

            elif order.balance > 0 and order.status == "LISTO":
                alerts.append(
                    f"• {order.folio} tiene saldo pendiente."
                )

        if not alerts:
            label = QLabel(
                "No hay alertas operativas."
            )
            label.setObjectName("emptyItem")
            label.setWordWrap(True)
            self.alerts_layout.addWidget(label)
            return

        for alert in alerts[:6]:
            label = QLabel(alert)
            label.setObjectName("panelItem")
            label.setWordWrap(True)

            self.alerts_layout.addWidget(label)

    def populate_error(self, exc):
        self.clear_layout(self.stats_layout)

        self.stats_layout.addWidget(
            StatCard(
                "SERVICIOS",
                "—",
                "No se pudo consultar la información",
            ),
            0,
            0,
            1,
            3,
        )

        self.clear_layout(
            self.recent_layout,
            keep_first=True,
        )

        label = QLabel(
            f"No se pudieron cargar los servicios: {exc}"
        )
        label.setObjectName("emptyItem")
        label.setWordWrap(True)

        self.recent_layout.addWidget(label)

    @staticmethod
    def clear_layout(layout, keep_first=False):
        start_index = 1 if keep_first else 0

        while layout.count() > start_index:
            item = layout.takeAt(start_index)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()