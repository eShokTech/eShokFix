from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDoubleSpinBox, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout

from app.services.inventory_service import create_inventory_item, get_inventory_items
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


class InventoryManagerDialog(GlassDialog):
    """Panel Glass mínimo de C4 para preparar y revisar existencias de piezas."""

    def __init__(self, parent=None):
        super().__init__(parent, "Inventario técnico")
        self.setMinimumSize(620, 520)
        self.resize(720, 600)
        self._build_ui()
        self._refresh_items()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 30, 32, 28)
        root.setSpacing(12)

        title = QLabel("Inventario técnico")
        title.setStyleSheet("color:#292532;font-size:22px;font-weight:800;")
        subtitle = QLabel(
            "Alta rápida de piezas para probar el circuito C4. La existencia solo se descuenta al cobrar."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#756A85;font-size:12px;")
        root.addWidget(title)
        root.addWidget(subtitle)

        form = GlassCard(radius=18, shadow=True, tint="soft")
        fl = QVBoxLayout(form)
        fl.setContentsMargins(16, 14, 16, 14)
        fl.setSpacing(8)

        section = QLabel("NUEVA PIEZA")
        section.setStyleSheet("color:#6C4AB6;font-size:11px;font-weight:800;")
        fl.addWidget(section)

        self.name = QLineEdit()
        self.name.setPlaceholderText("Nombre de la pieza, por ejemplo: Pantalla OLED iPhone 13")
        self.sku = QLineEdit()
        self.sku.setPlaceholderText("SKU opcional")
        self.category = QLineEdit()
        self.category.setPlaceholderText("Categoría, por ejemplo: PANTALLAS")

        for field in (self.name, self.sku, self.category):
            fl.addWidget(field)

        numbers = QHBoxLayout()
        numbers.setSpacing(8)
        self.stock = QDoubleSpinBox()
        self.stock.setRange(0, 999999)
        self.stock.setDecimals(0)
        self.stock.setSuffix(" pzas")
        self.stock.setValue(1)
        self.minimum = QDoubleSpinBox()
        self.minimum.setRange(0, 999999)
        self.minimum.setDecimals(0)
        self.minimum.setSuffix(" mín")
        self.cost = QDoubleSpinBox()
        self.cost.setRange(0, 999999999)
        self.cost.setDecimals(2)
        self.cost.setPrefix("$ ")
        numbers.addWidget(self.stock)
        numbers.addWidget(self.minimum)
        numbers.addWidget(self.cost)
        fl.addLayout(numbers)

        add = GlassButton("Agregar pieza", variant=GlassButton.PRIMARY)
        add.setMinimumWidth(135)
        add.setAutoDefault(False)
        add.setDefault(False)
        add.clicked.connect(self._add_item)
        fl.addWidget(add, 0, Qt.AlignmentFlag.AlignRight)
        root.addWidget(form)

        inventory_card = GlassCard(radius=18, shadow=True, tint="clear")
        il = QVBoxLayout(inventory_card)
        il.setContentsMargins(16, 14, 16, 14)
        il.setSpacing(6)
        heading = QLabel("EXISTENCIAS DISPONIBLES")
        heading.setStyleSheet("color:#6C4AB6;font-size:11px;font-weight:800;")
        il.addWidget(heading)
        self.items_host = QVBoxLayout()
        self.items_host.setSpacing(4)
        il.addLayout(self.items_host)
        root.addWidget(inventory_card, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        close = GlassButton("Cerrar", variant=GlassButton.SECONDARY)
        close.setMinimumWidth(100)
        close.setAutoDefault(False)
        close.setDefault(False)
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        root.addLayout(footer)

    def _clear_items(self):
        while self.items_host.count():
            item = self.items_host.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _refresh_items(self):
        self._clear_items()
        items = get_inventory_items()
        if not items:
            empty = QLabel("No hay piezas todavía. Agrega una arriba para preparar la prueba.")
            empty.setStyleSheet("color:#887C94;font-size:12px;")
            self.items_host.addWidget(empty)
            return
        for item in items:
            row = QLabel(
                "{}{}  ·  {}  ·  {} pzas".format(
                    f"[{item.sku}] " if item.sku else "",
                    item.name,
                    item.category,
                    int(item.stock) if item.stock.is_integer() else item.stock,
                )
            )
            row.setStyleSheet(
                "color:#4F4659;background:rgba(255,255,255,120);border:1px solid rgba(220,207,234,150);border-radius:10px;padding:8px 10px;font-size:12px;"
            )
            self.items_host.addWidget(row)

    def _add_item(self):
        try:
            create_inventory_item(
                name=self.name.text(),
                sku=self.sku.text(),
                category=self.category.text() or "GENERAL",
                stock=self.stock.value(),
                minimum_stock=self.minimum.value(),
                unit_cost=self.cost.value(),
            )
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo agregar", str(exc))
            return

        self.name.clear()
        self.sku.clear()
        self.category.clear()
        self.stock.setValue(1)
        self.minimum.setValue(0)
        self.cost.setValue(0)
        self._refresh_items()
