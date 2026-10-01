from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)

from app.services.client_fidelity_service import get_client_promotion_history
from app.services.promotion_service import (
    get_client_behavior,
    get_eligible_promotions,
)
from app.ui.components.glass_dialog import GlassDialog


class ClientFidelityDialog(GlassDialog):
    """Resumen informativo de comportamiento, beneficios y promociones."""

    def __init__(self, client, parent=None):
        super().__init__(parent=parent, title=f"Fidelidad · {client.name}")
        self.client = client
        self.setWindowTitle(f"Fidelidad · {client.name}")
        self.setMinimumSize(700, 560)
        self.resize(820, 650)
        self.build_ui()
        self.load_data()

    def _card(self):
        frame = QFrame()
        frame.setObjectName("fidelityCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)
        return frame, layout

    def _title(self, text):
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    def build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 26, 30, 26)
        layout.setSpacing(14)

        heading = QLabel(self.client.name)
        heading.setObjectName("dialogTitle")
        layout.addWidget(heading)

        subtitle = QLabel("Resumen de la relación del cliente con el taller")
        subtitle.setObjectName("subtitle")
        layout.addWidget(subtitle)

        behavior_card, behavior_layout = self._card()
        behavior_layout.addWidget(self._title("Comportamiento"))

        metrics = QHBoxLayout()
        metrics.setSpacing(10)
        self.operations_label = self._metric("Operaciones")
        self.spend_label = self._metric("Gasto acumulado")
        self.repairs_label = self._metric("Reparaciones")
        self.sales_label = self._metric("Ventas")

        for label in (
            self.operations_label,
            self.spend_label,
            self.repairs_label,
            self.sales_label,
        ):
            metrics.addWidget(label)

        behavior_layout.addLayout(metrics)

        self.last_operation_label = QLabel()
        self.last_operation_label.setObjectName("muted")
        behavior_layout.addWidget(self.last_operation_label)
        layout.addWidget(behavior_card)

        self.promotions_card, promotions_layout = self._card()
        promotions_layout.addWidget(self._title("Beneficios disponibles"))
        self.promotions_list = QListWidget()
        self.promotions_list.setObjectName("fidelityList")
        self.promotions_list.setMinimumHeight(90)
        promotions_layout.addWidget(self.promotions_list)
        layout.addWidget(self.promotions_card)

        self.history_card, history_layout = self._card()
        history_layout.addWidget(self._title("Beneficios aplicados"))
        self.history_list = QListWidget()
        self.history_list.setObjectName("fidelityList")
        self.history_list.setMinimumHeight(110)
        history_layout.addWidget(self.history_list)
        layout.addWidget(self.history_card)

        layout.addStretch()

        self.setStyleSheet("""
            #dialogTitle { color: #292631; font-size: 22px; font-weight: 800; }
            #subtitle, #muted { color: #77717F; font-size: 13px; }
            #fidelityCard {
                background: rgba(255, 255, 255, 170);
                border: 1px solid rgba(255, 255, 255, 205);
                border-radius: 18px;
            }
            #sectionTitle { color: #292631; font-size: 16px; font-weight: 750; }
            #metricValue { color: #292631; font-size: 19px; font-weight: 800; }
            #metricCaption { color: #77717F; font-size: 11px; font-weight: 650; }
            #metricFrame {
                background: rgba(248, 245, 251, 175);
                border: 1px solid rgba(220, 214, 230, 120);
                border-radius: 13px;
            }
            #fidelityList {
                background: rgba(250, 248, 253, 150);
                border: 1px solid rgba(220, 214, 230, 130);
                border-radius: 12px;
                color: #4F4A58;
                padding: 5px;
                outline: none;
            }
            #fidelityList::item { padding: 9px 10px; border-radius: 8px; }
        """)

    def _metric(self, caption):
        frame = QFrame()
        frame.setObjectName("metricFrame")
        frame.setMinimumHeight(68)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(1)

        value = QLabel("0")
        value.setObjectName("metricValue")
        text = QLabel(caption)
        text.setObjectName("metricCaption")
        layout.addWidget(value)
        layout.addWidget(text)
        value._metric_frame = frame
        return value

    @staticmethod
    def _format_money(value):
        return f"$ {float(value or 0):,.2f}"

    @staticmethod
    def _format_benefit(promotion):
        if promotion.benefit_type == "PERCENTAGE":
            return f"{promotion.benefit_value:g}%"
        return f"$ {promotion.benefit_value:,.2f}"

    @staticmethod
    def _format_date(value):
        if not value:
            return "Sin operaciones registradas"
        return value.replace("T", " ")[:16]

    def load_data(self):
        behavior = get_client_behavior(self.client.id)
        self.operations_label.setText(str(behavior.completed_operations))
        self.spend_label.setText(self._format_money(behavior.total_spend))
        self.repairs_label.setText(str(behavior.repair_operations))
        self.sales_label.setText(str(behavior.normal_sales))
        self.last_operation_label.setText(
            f"Última operación: {self._format_date(behavior.last_operation_at)}"
        )

        eligible = get_eligible_promotions(self.client.id)
        history = get_client_promotion_history(self.client.id)

        self.promotions_card.setVisible(bool(eligible))
        self.history_card.setVisible(bool(history))

        if eligible:
            self.promotions_list.clear()
            for promotion in eligible:
                minimum = (
                    f" · mínimo $ {promotion.min_purchase_amount:,.2f}"
                    if promotion.min_purchase_amount
                    else ""
                )
                item = QListWidgetItem(
                    f"{promotion.name} · {self._format_benefit(promotion)}{minimum}"
                )
                item.setToolTip(
                    promotion.description
                    or "Beneficio disponible según las reglas configuradas."
                )
                self.promotions_list.addItem(item)

        if history:
            self.history_list.clear()
            for item in history:
                benefit = (
                    f"{item.benefit_value:g}%"
                    if item.benefit_type == "PERCENTAGE"
                    else f"$ {item.benefit_value:,.2f}"
                )
                self.history_list.addItem(
                    QListWidgetItem(
                        f"{item.promotion_name} · {benefit} · "
                        f"descuento {self._format_money(item.discount_amount)} · "
                        f"op. #{item.financial_operation_id} · "
                        f"{self._format_date(item.applied_at)}"
                    )
                )
