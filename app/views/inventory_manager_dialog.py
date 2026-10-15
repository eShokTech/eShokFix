from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDoubleSpinBox, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout

from app.services.inventory_service import adjust_inventory_stock, create_inventory_item, get_inventory_items, MOVEMENT_IN
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


class InventoryManagerDialog(GlassDialog):
    """Alta rápida de productos para venta, accesorios, consumibles y piezas de reparación."""

    def __init__(self, parent=None):
        super().__init__(parent, "Catálogo de productos")
        self.user = getattr(parent, "user", None) or {}
        self.setMinimumSize(560, 420)
        self.resize(640, 470)
        self._apply_style()
        self._build_ui()

    def _apply_style(self):
        self.setStyleSheet("""
            QLabel { color:#292532; font-family:"Segoe UI"; }
            QLineEdit, QDoubleSpinBox {
                background:rgba(255,255,255,205);
                color:#27202F;
                border:1px solid rgba(220,207,234,225);
                border-radius:11px;
                padding:7px 10px;
                min-height:36px;
                font-size:12px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus {
                background:rgba(255,255,255,238);
                border:1px solid #9568C9;
            }
        """)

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

        section = QLabel("NUEVO PRODUCTO")
        section.setStyleSheet("color:#6C4AB6;font-size:11px;font-weight:800;")
        fl.addWidget(section)

        self.name = QLineEdit()
        self.name.setPlaceholderText("Nombre del producto, por ejemplo: Cable USB-C, mica o pantalla OLED")
        self.sku = QLineEdit()
        self.sku.setPlaceholderText("SKU opcional")
        self.category = QLineEdit()
        self.category.setPlaceholderText("Categoría: ACCESORIOS, CONSUMIBLES, PANTALLAS, SERVICIO…")

        for field in (self.name, self.sku, self.category):
            fl.addWidget(field)

        numbers = QHBoxLayout()
        numbers.setSpacing(8)
        self.stock = QDoubleSpinBox()
        self.stock.setRange(0, 999999)
        self.stock.setDecimals(0)
        self.stock.setSuffix(" unid.")
        self.stock.setValue(1)
        self.minimum = QDoubleSpinBox()
        self.minimum.setRange(0, 999999)
        self.minimum.setDecimals(0)
        self.minimum.setSuffix(" mín.")
        self.cost = QDoubleSpinBox()
        self.cost.setRange(0, 999999999)
        self.cost.setDecimals(2)
        self.cost.setPrefix("$ costo ")
        self.sale_price = QDoubleSpinBox()
        self.sale_price.setRange(0, 999999999)
        self.sale_price.setDecimals(2)
        self.sale_price.setPrefix("$ venta ")
        numbers.addWidget(self.stock)
        numbers.addWidget(self.minimum)
        numbers.addWidget(self.cost)
        numbers.addWidget(self.sale_price)
        fl.addLayout(numbers)

        add = GlassButton("Agregar producto", variant=GlassButton.PRIMARY)
        add.setMinimumWidth(135)
        add.setAutoDefault(False)
        add.setDefault(False)
        add.clicked.connect(self._add_item)
        fl.addWidget(add, 0, Qt.AlignmentFlag.AlignRight)
        root.addWidget(form)

        footer = QHBoxLayout()
        footer.addStretch()
        close = GlassButton("Cerrar", variant=GlassButton.SECONDARY)
        close.setMinimumWidth(100)
        close.setAutoDefault(False)
        close.setDefault(False)
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        root.addLayout(footer)

    def _add_item(self):
        try:
            create_inventory_item(
                name=self.name.text(),
                sku=self.sku.text(),
                category=self.category.text() or "GENERAL",
                stock=self.stock.value(),
                minimum_stock=self.minimum.value(),
                unit_cost=self.cost.value(),
                sale_price=self.sale_price.value(),
                changed_by=(self.user.get("id") if isinstance(self.user, dict) else getattr(self.user, "id", None)),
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
        self.sale_price.setValue(0)
