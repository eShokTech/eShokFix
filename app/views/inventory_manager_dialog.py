from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractSpinBox, QCheckBox, QDoubleSpinBox, QGraphicsOpacityEffect,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QVBoxLayout, QWidget,
)

from app.services.permission_service import has_permission
from app.services.inventory_service import (
    create_inventory_category,
    create_inventory_item,
    get_inventory_categories,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


def _field(label_text, widget):
    host = QWidget()
    layout = QVBoxLayout(host)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(5)
    label = QLabel(label_text)
    label.setStyleSheet("color:#756A85;font-size:11px;font-weight:700;background:transparent;")
    layout.addWidget(label)
    layout.addWidget(widget)
    return host


def _prepare_money_field(field):
    field.setRange(0, 999999999)
    field.setDecimals(2)
    field.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
    field.setKeyboardTracking(False)
    field.setGroupSeparatorShown(False)
    field.setAlignment(Qt.AlignmentFlag.AlignLeft)


class InventoryCategoriesDialog(GlassDialog):
    """Administración de categorías del catálogo. El control de permisos se conectará al módulo de usuarios."""

    def __init__(self, parent=None, user=None):
        super().__init__(parent, "Categorías de productos")
        self.user = user or getattr(parent, "user", None) or {}
        self.setMinimumSize(520, 440)
        self.resize(600, 500)
        self.setStyleSheet("""
            QLabel { color:#292532; font-family:"Segoe UI"; }
            QLineEdit, QListWidget {
                background:rgba(255,255,255,220);
                color:#292532;
                border:1px solid rgba(210,195,229,225);
                border-radius:12px;
                padding:9px 11px;
                min-height:36px;
                selection-background-color:#E8D9F7;
            }
            QLineEdit:focus { border:1px solid #9568C9; }
            QListWidget::item { padding:8px 10px; border-radius:8px; }
            QListWidget::item:selected, QListWidget::item:selected:!active {
                background:#E5D5F6; color:#30263A; border:1px solid #C6A8E8;
            }
            QListWidget::item:focus { outline:none; border:none; }
        """)
        self._build_ui()
        self.refresh_categories()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(12)

        title = QLabel("Categorías")
        title.setStyleSheet("color:#292532;font-size:23px;font-weight:800;")
        subtitle = QLabel("Crea categorías para mantener organizado el catálogo. Después aparecerán como opciones al agregar o editar productos.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#756A85;font-size:12px;")
        root.addWidget(title)
        root.addWidget(subtitle)

        form = GlassCard(radius=18, shadow=True, tint="soft")
        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(16, 14, 16, 14)
        form_layout.setSpacing(8)
        self.name = QLineEdit()
        self.name.setPlaceholderText("Nombre de la categoría")
        self.name.returnPressed.connect(self.add_category)
        form_layout.addWidget(_field("NOMBRE DE CATEGORÍA", self.name))
        add = GlassButton("＋ Crear categoría", variant=GlassButton.PRIMARY)
        add.setMinimumHeight(42)
        add.clicked.connect(self.add_category)
        form_layout.addWidget(add, 0, Qt.AlignmentFlag.AlignRight)
        root.addWidget(form)

        caption = QLabel("CATEGORÍAS DISPONIBLES")
        caption.setStyleSheet("color:#6C4AB6;font-size:11px;font-weight:800;")
        root.addWidget(caption)
        self.categories = QListWidget()
        root.addWidget(self.categories, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        close = GlassButton("Cerrar", variant=GlassButton.SECONDARY)
        close.setMinimumHeight(42)
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        root.addLayout(footer)

    def refresh_categories(self):
        self.categories.clear()
        for category in get_inventory_categories():
            self.categories.addItem(category)

    def add_category(self):
        if not has_permission(self.user, "inventory.category.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para administrar categorías.")
            return

        name = self.name.text().strip()
        try:
            user_id = self.user.get("id") if isinstance(self.user, dict) else getattr(self.user, "id", None)
            create_inventory_category(name, created_by=user_id)
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo crear la categoría", str(exc))
            return
        self.name.clear()
        self.refresh_categories()
        self.name.setFocus()


class InventoryManagerDialog(GlassDialog):
    """Alta de productos y servicios para venta rápida."""

    def __init__(self, parent=None):
        super().__init__(parent, "Catálogo de productos")
        self.user = getattr(parent, "user", None) or {}
        self.setMinimumSize(760, 700)
        self.resize(900, 790)
        self._apply_style()
        self._build_ui()

    def _apply_style(self):
        self.setStyleSheet("""
            QLabel { color:#292532; font-family:"Segoe UI"; }
            QLineEdit, QDoubleSpinBox {
                background:rgba(255,255,255,218);
                color:#27202F;
                border:1px solid rgba(220,207,234,225);
                border-radius:12px;
                padding:8px 11px;
                min-height:38px;
                font-size:13px;
                selection-background-color:#8B58C7;
            }
            QLineEdit:focus, QDoubleSpinBox:focus {
                background:rgba(255,255,255,248);
                border:1px solid #9568C9;
            }
            QCheckBox { color:#463753; font-size:12px; font-weight:650; spacing:9px; }
            QCheckBox::indicator { width:20px; height:20px; }
            QCheckBox::indicator:unchecked {
                border:1px solid #BBAACF; border-radius:6px; background:rgba(255,255,255,220);
            }
            QCheckBox::indicator:checked {
                border:1px solid #8B58C7; border-radius:6px; background:#8B58C7;
            }
        """)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(12)

        title = QLabel("Agregar producto")
        title.setStyleSheet("color:#292532;font-size:24px;font-weight:800;")
        subtitle = QLabel("Registra productos físicos o conceptos de servicio para la venta rápida. El SKU queda primero para poder escanearlo al abrir esta ventana.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#756A85;font-size:12px;")
        root.addWidget(title)
        root.addWidget(subtitle)

        form = GlassCard(radius=20, shadow=True, tint="soft")
        fl = QVBoxLayout(form)
        fl.setContentsMargins(18, 16, 18, 16)
        fl.setSpacing(12)

        section = QLabel("DATOS DEL PRODUCTO")
        section.setStyleSheet("color:#6C4AB6;font-size:11px;font-weight:800;")
        fl.addWidget(section)

        # El SKU es el primer control del formulario para permitir escaneo inmediato.
        self.sku = QLineEdit()
        self.sku.setPlaceholderText("Escanea o escribe el SKU / código")
        fl.addWidget(_field("SKU / CÓDIGO", self.sku))

        self.name = QLineEdit()
        self.name.setPlaceholderText("Nombre del producto o servicio")
        fl.addWidget(_field("NOMBRE DEL PRODUCTO", self.name))

        self.description = QLineEdit()
        self.description.setPlaceholderText("Descripción opcional")
        fl.addWidget(_field("DESCRIPCIÓN", self.description))

        category_unit = QHBoxLayout()
        category_unit.setSpacing(12)
        self.category = GlassComboBox()
        self.category.setPlaceholderText("Seleccionar categoría")
        for category in get_inventory_categories():
            self.category.addItem(category, category)
        if self.category.count() == 0:
            self.category.addItem("GENERAL", "GENERAL")
        general_index = self.category.findData("GENERAL")
        self.category.setCurrentIndex(general_index if general_index >= 0 else 0)
        self.sale_unit = GlassComboBox()
        self.sale_unit.setPlaceholderText("Unidad o paquete")
        self.sale_unit.addItem("Por unidad", "UNIDAD")
        self.sale_unit.addItem("Por paquete", "PAQUETE")
        self.sale_unit.setCurrentIndex(0)
        category_unit.addWidget(_field("CATEGORÍA", self.category), 3)
        category_unit.addWidget(_field("SE VENDE POR", self.sale_unit), 2)
        fl.addLayout(category_unit)

        self.requires_inventory = QCheckBox("Este producto requiere control de inventario")
        self.requires_inventory.setChecked(True)
        self.requires_inventory.setToolTip("Desmárcalo para servicios o conceptos que se venden sin descontar existencias.")
        fl.addWidget(self.requires_inventory)

        stock_options = QHBoxLayout()
        stock_options.setSpacing(12)

        self.initial_stock = QDoubleSpinBox()
        self.initial_stock.setRange(0, 999999999)
        self.initial_stock.setDecimals(0)
        self.initial_stock.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.initial_stock.setKeyboardTracking(False)
        self.initial_stock.setGroupSeparatorShown(False)
        self.initial_stock.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.stock_field = _field("EXISTENCIA INICIAL", self.initial_stock)

        self.minimum = QDoubleSpinBox()
        self.minimum.setRange(0, 999999)
        self.minimum.setDecimals(0)
        self.minimum.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.minimum.setKeyboardTracking(False)
        self.minimum_field = _field("STOCK MÍNIMO", self.minimum)

        self.stock_opacity = QGraphicsOpacityEffect(self.stock_field)
        self.stock_opacity.setOpacity(1.0)
        self.stock_field.setGraphicsEffect(self.stock_opacity)
        self.minimum_opacity = QGraphicsOpacityEffect(self.minimum_field)
        self.minimum_opacity.setOpacity(1.0)
        self.minimum_field.setGraphicsEffect(self.minimum_opacity)

        stock_options.addWidget(self.stock_field, 1)
        stock_options.addWidget(self.minimum_field, 1)
        fl.addLayout(stock_options)

        prices = QHBoxLayout()
        prices.setSpacing(12)
        self.cost = QDoubleSpinBox()
        _prepare_money_field(self.cost)
        self.sale_price = QDoubleSpinBox()
        _prepare_money_field(self.sale_price)
        prices.addWidget(_field("PRECIO DE COSTO ($)", self.cost), 1)
        prices.addWidget(_field("PRECIO DE VENTA ($)", self.sale_price), 1)
        fl.addLayout(prices)

        self.requires_inventory.toggled.connect(self._set_inventory_controls_enabled)
        self._set_inventory_controls_enabled(self.requires_inventory.isChecked())

        price_hint = QLabel("Los importes no llevan prefijos dentro del campo: selecciona el número completo y escribe el nuevo valor para reemplazarlo normalmente.")
        price_hint.setWordWrap(True)
        price_hint.setStyleSheet("color:#81748E;font-size:11px;")
        fl.addWidget(price_hint)

        add = GlassButton("＋ Agregar producto", variant=GlassButton.PRIMARY)
        add.setMinimumHeight(46)
        add.setMinimumWidth(190)
        add.setAutoDefault(False)
        add.setDefault(False)
        add.clicked.connect(self._add_item)
        fl.addWidget(add, 0, Qt.AlignmentFlag.AlignRight)
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color:#5D8A64;font-size:12px;font-weight:700;")
        fl.addWidget(self.status_label)
        root.addWidget(form, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        close = GlassButton("Cerrar", variant=GlassButton.SECONDARY)
        close.setMinimumHeight(42)
        close.setMinimumWidth(110)
        close.setAutoDefault(False)
        close.setDefault(False)
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        root.addLayout(footer)
        self.sku.setFocus()

    def _set_inventory_controls_enabled(self, enabled):
        enabled = bool(enabled)
        for widget in (self.stock_field, self.minimum_field):
            widget.setEnabled(enabled)
        self.stock_opacity.setOpacity(1.0 if enabled else 0.38)
        self.minimum_opacity.setOpacity(1.0 if enabled else 0.38)

    def _add_item(self):
        try:
            category = self.category.currentData() or self.category.currentText() or "GENERAL"
            create_inventory_item(
                name=self.name.text(),
                sku=self.sku.text(),
                description=self.description.text(),
                category=category,
                sale_unit=self.sale_unit.currentData() or "UNIDAD",
                requires_inventory=self.requires_inventory.isChecked(),
                stock=self.initial_stock.value() if self.requires_inventory.isChecked() else 0,
                minimum_stock=self.minimum.value() if self.requires_inventory.isChecked() else 0,
                unit_cost=self.cost.value(),
                sale_price=self.sale_price.value(),
                changed_by=(self.user.get("id") if isinstance(self.user, dict) else getattr(self.user, "id", None)),
            )
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo agregar", str(exc))
            return

        self.sku.clear()
        self.name.clear()
        self.description.clear()
        self.initial_stock.setValue(0)
        self.minimum.setValue(0)
        self.cost.setValue(0)
        self.sale_price.setValue(0)
        self.status_label.setText("Producto agregado. Puedes escanear el siguiente SKU.")
        self.sku.setFocus()
