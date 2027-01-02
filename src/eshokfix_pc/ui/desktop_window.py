from __future__ import annotations

import csv
import html
import sqlite3
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextDocument
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from eshokfix_pc.auth import AuthError, DesktopAuthService
from eshokfix_pc.enterprise_licensing import EnterpriseLicenseManager
from eshokfix_pc.services.desktop import DesktopService
from eshokfix_pc.storage.backup import DatabaseBackup
from eshokfix_pc.storage.database import Database
from eshokfix_pc.sync.service import LecturaSyncService

PURPLE = "#6C4AB6"
LIGHT = "#CBB9E8"
MODULES = [
    ("Inicio", "dashboard"), ("Órdenes de servicio", "service_orders"),
    ("Clientes", "clients"), ("Equipos", "devices"), ("Proveedores", "suppliers"),
    ("Inventario y refacciones", "inventory_items"), ("Punto de venta", "pos"),
    ("Compras", "purchases"), ("Caja y movimientos", "cash_movements"),
    ("Cotizaciones", "quotations"), ("Cortes de caja", "cash_cuts"),
    ("Garantías", "warranties"), ("Consulta de precios", "price_checker"),
    ("Búsqueda global", "global_search"), ("Alertas operativas", "alerts"), ("Reportes", "reports"),
    ("Usuarios y permisos", "users"), ("Configuración", "settings"),
    ("Licencia y sincronización", "sync"),
]
FIELDS = {
    "clients": [("name","Nombre completo","text"),("phone","Teléfono","text"),("whatsapp","WhatsApp","text"),("email","Correo","text"),("address","Dirección","text"),("notes","Notas","memo")],
    "suppliers": [("name","Nombre / razón social","text"),("phone","Teléfono","text"),("whatsapp","WhatsApp","text"),("email","Correo","text"),("address","Dirección","text"),("notes","Notas","memo")],
    "devices": [("client_id","Cliente","client"),("device_type","Tipo de equipo","choice:Teléfono|Tablet|Laptop|PC|Consola|Otro"),("brand","Marca","text"),("model","Modelo","text"),("color","Color","text"),("imei","IMEI","text"),("serial","Número de serie","text"),("accessories","Accesorios recibidos","memo"),("condition_note","Condición física","memo"),("notes","Notas","memo")],
    "inventory_items": [("sku","SKU","text"),("barcode","Código de barras","text"),("name","Nombre del producto / refacción","text"),("category","Categoría","text"),("stock","Existencia","number"),("min_stock","Stock mínimo","number"),("cost","Costo","number"),("price","Precio público","number"),("wholesale_price","Precio mayoreo","number"),("location","Ubicación","text")],
    "users": [("username","Usuario","text"),("display_name","Nombre","text"),("role","Rol","choice:ADMIN|MANAGER|TECHNICIAN|CASHIER|VIEWER"),("active","Activo","check")],
    "settings": [("key","Clave","text"),("value","Valor","memo")],
}
HEADERS = {
    "clients":[("name","Nombre"),("phone","Teléfono"),("whatsapp","WhatsApp"),("email","Correo"),("address","Dirección")],
    "devices":[("client_name","Cliente"),("device_type","Tipo"),("brand","Marca"),("model","Modelo"),("imei","IMEI"),("serial","Serie")],
    "suppliers":[("name","Proveedor"),("phone","Teléfono"),("email","Correo"),("address","Dirección")],
    "inventory_items":[("sku","SKU"),("barcode","Código"),("name","Producto"),("category","Categoría"),("stock","Existencia"),("min_stock","Mínimo"),("cost","Costo"),("price","Precio"),("wholesale_price","Mayoreo"),("location","Ubicación")],
    "service_orders":[("folio","Folio"),("client_name","Cliente"),("device_label","Equipo"),("status","Estado"),("failure_description","Falla reportada"),("technician","Técnico"),("total","Total"),("paid","Pagado"),("balance","Saldo"),("received_at","Ingreso")],
    "sales":[("folio","Folio"),("client_name","Cliente"),("subtotal","Subtotal"),("discount","Descuento"),("total","Total"),("payment_method","Pago"),("created_at","Fecha")],
    "purchases":[("folio","Folio"),("supplier_name","Proveedor"),("status","Estado"),("total","Total"),("amount_paid","Pagado"),("payment_method","Método"),("created_at","Fecha")],
    "cash_movements":[("movement_type","Tipo"),("concept","Concepto"),("amount","Importe"),("reference","Referencia"),("created_at","Fecha")],
    "warranties":[("order_folio","Orden"),("status","Estado"),("starts_at","Inicio"),("ends_at","Vence"),("days","Días"),("terms","Condiciones")],
    "users":[("username","Usuario"),("display_name","Nombre"),("role","Rol"),("active","Activo")],
    "settings":[("key","Clave"),("value","Valor")],
    "cash_cuts":[("opened_at","Inicio"),("closed_at","Cierre"),("expected","Esperado"),("counted","Contado"),("difference","Diferencia"),("notes","Notas")],
    "quotations":[("folio","Folio"),("client_name","Cliente"),("status","Estado"),("subtotal","Subtotal"),("discount","Descuento"),("total","Total"),("valid_until","Vigencia"),("created_at","Fecha")],
}
ORDER_STATES = ["REGISTRADO","DIAGNOSTICO","ESPERANDO_AUTORIZACION","EN_REPARACION","LISTO","NO_REPARABLE","ENTREGADO","CANCELADO"]


class EditDialog(QDialog):
    def __init__(self, title: str, fields: list[tuple[str,str,str]], service: DesktopService, values: dict[str,Any] | None = None, parent=None):
        super().__init__(parent); self.setWindowTitle(title); self.setMinimumWidth(540); self.widgets={}
        layout=QVBoxLayout(self); form=QFormLayout(); values=values or {}
        for key,caption,kind in fields:
            if kind=="memo":
                w=QTextEdit(); w.setFixedHeight(78); w.setPlainText(str(values.get(key) or ""))
            elif kind=="number":
                w=QDoubleSpinBox(); w.setRange(0,999999999); w.setDecimals(2); w.setValue(float(values.get(key) or 0))
            elif kind=="check":
                w=QCheckBox(); w.setChecked(bool(values.get(key,1)))
            elif kind=="client":
                w=QComboBox()
                for row in service.list_rows("clients"): w.addItem(row["name"],row["id"])
                self._select(w,values.get(key))
            elif kind.startswith("choice:"):
                w=QComboBox()
                for option in kind.split(":",1)[1].split("|"): w.addItem(option,option)
                self._select(w,values.get(key))
            else:
                w=QLineEdit(str(values.get(key) or ""))
            self.widgets[key]=w; form.addRow(caption,w)
        layout.addLayout(form)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.Save)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); layout.addWidget(buttons)
    @staticmethod
    def _select(combo, value):
        index=combo.findData(value)
        if index>=0: combo.setCurrentIndex(index)
    def data(self):
        result={}
        for key,w in self.widgets.items():
            if isinstance(w,QTextEdit): result[key]=w.toPlainText().strip()
            elif isinstance(w,QDoubleSpinBox): result[key]=w.value()
            elif isinstance(w,QCheckBox): result[key]=int(w.isChecked())
            elif isinstance(w,QComboBox): result[key]=w.currentData()
            else: result[key]=w.text().strip()
        return result


class OrderDialog(QDialog):
    def __init__(self, service: DesktopService, parent=None):
        super().__init__(parent); self.setWindowTitle("Nueva orden de servicio"); self.setMinimumWidth(620)
        form=QFormLayout(self); self.client=QComboBox(); self.device=QComboBox(); self.device.addItem("Sin equipo registrado",None)
        self.failure=QTextEdit(); self.failure.setFixedHeight(90); self.diagnosis=QTextEdit(); self.diagnosis.setFixedHeight(65)
        self.technician=QLineEdit(); self.labor=QDoubleSpinBox(); self.labor.setMaximum(99999999); self.labor.setDecimals(2)
        self.discount=QDoubleSpinBox(); self.discount.setMaximum(99999999); self.discount.setDecimals(2)
        self.warranty=QSpinBox(); self.warranty.setRange(0,3650); self.warranty.setValue(30); self.notes=QTextEdit(); self.notes.setFixedHeight(60)
        try:
            settings={row["key"]:row["value"] for row in service.list_rows("settings")}
            self.warranty.setValue(max(0,min(3650,int(settings.get("warranty.default_days") or 30))))
        except (ValueError,TypeError):
            pass
        clients=service.list_rows("clients")
        for c in clients:self.client.addItem(f'{c["name"]} · {c.get("phone") or "Sin teléfono"}',c["id"])
        self.client.currentIndexChanged.connect(lambda _i:self._load_devices(service))
        form.addRow("Cliente",self.client); form.addRow("Equipo",self.device); form.addRow("Falla reportada",self.failure)
        form.addRow("Diagnóstico inicial",self.diagnosis); form.addRow("Técnico",self.technician); form.addRow("Mano de obra",self.labor)
        form.addRow("Descuento",self.discount); form.addRow("Garantía (días)",self.warranty); form.addRow("Notas",self.notes)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.Save)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)
        self._service=service; self._load_devices(service)
    def _load_devices(self,service):
        selected=self.client.currentData(); self.device.clear(); self.device.addItem("Sin equipo registrado",None)
        for d in service.list_rows("devices"):
            if str(d.get("client_id"))==str(selected): self.device.addItem(f'{d.get("brand","")} {d.get("model","")} · {d.get("imei") or d.get("serial") or ""}',d["id"])
    def data(self):
        labor=self.labor.value()
        return {"client_id":self.client.currentData(),"device_id":self.device.currentData(),"failure_description":self.failure.toPlainText().strip(),"diagnosis":self.diagnosis.toPlainText().strip(),"technician":self.technician.text().strip(),"labor":labor,"discount":self.discount.value(),"total":max(0,labor-self.discount.value()),"warranty_days":self.warranty.value(),"notes":self.notes.toPlainText().strip()}


class CartDialog(QDialog):
    def __init__(self, service: DesktopService, parent=None):
        super().__init__(parent); self.service=service; self.setWindowTitle("Punto de venta · Carrito"); self.resize(900,620)
        self.products=service.list_rows("inventory_items"); self.lines=[]
        root=QVBoxLayout(self); bar=QHBoxLayout(); self.search=QLineEdit(); self.search.setPlaceholderText("Buscar por nombre, SKU o código de barras (lector USB)")
        self.product=QComboBox(); self.qty=QDoubleSpinBox(); self.qty.setRange(.01,999999); self.qty.setValue(1); self.qty.setDecimals(2)
        self.price=QDoubleSpinBox(); self.price.setRange(0,99999999); self.price.setDecimals(2)
        self.wholesale=QCheckBox("Precio mayoreo")
        self.add=QPushButton("Agregar al carrito"); self.add.setObjectName("primary")
        bar.addWidget(self.search,2); bar.addWidget(self.product,2); bar.addWidget(QLabel("Cantidad")); bar.addWidget(self.qty); bar.addWidget(QLabel("Precio")); bar.addWidget(self.price); bar.addWidget(self.wholesale); bar.addWidget(self.add); root.addLayout(bar)
        self.table=QTableWidget(0,5); self.table.setHorizontalHeaderLabels(["Producto","Cantidad","Precio unitario","Importe","ID"]); self.table.setColumnHidden(4,True); self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch); root.addWidget(self.table)
        bottom=QHBoxLayout(); self.discount=QDoubleSpinBox(); self.discount.setMaximum(99999999); self.discount.setDecimals(2); self.payment=QComboBox(); self.payment.addItems(["EFECTIVO","TARJETA","TRANSFERENCIA","OTRO"])
        self.client=QComboBox(); self.client.addItem("Venta mostrador",None)
        for c in service.list_rows("clients"):self.client.addItem(c["name"],c["id"])
        self.notes=QLineEdit(); self.total=QLabel("$0.00"); self.total.setStyleSheet("font-size:24px;font-weight:800;color:"+PURPLE)
        bottom.addWidget(QLabel("Cliente")); bottom.addWidget(self.client); bottom.addWidget(QLabel("Descuento")); bottom.addWidget(self.discount); bottom.addWidget(QLabel("Pago")); bottom.addWidget(self.payment); bottom.addWidget(self.notes,1); bottom.addWidget(self.total); root.addLayout(bottom)
        actions=QHBoxLayout(); remove=QPushButton("Quitar línea"); remove.clicked.connect(self.remove_line); actions.addWidget(remove); actions.addStretch(1)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.Save); buttons.button(QDialogButtonBox.StandardButton.Save).setText("Cobrar y registrar venta"); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); actions.addWidget(buttons); root.addLayout(actions)
        self.search.textChanged.connect(self.refresh_products); self.search.returnPressed.connect(self.scan_enter); self.product.currentIndexChanged.connect(self.select_product); self.add.clicked.connect(self.add_line); self.wholesale.toggled.connect(self.select_product); self.discount.valueChanged.connect(self.recalculate); self.refresh_products()
    def scan_enter(self):
        code=self.search.text().strip().casefold()
        if not code:return
        item=next((p for p in self.products if code in {str(p.get("barcode") or "").casefold(),str(p.get("sku") or "").casefold()}),None)
        if item is None:
            QMessageBox.information(self,"Código no encontrado","No existe un producto con ese código. Puedes buscarlo por nombre.")
            return
        index=self.product.findData(item["id"])
        if index>=0:
            self.product.setCurrentIndex(index)
            self.add_line()
            self.search.clear()
            self.search.setFocus()
    def refresh_products(self):
        query=self.search.text().strip().lower(); current=self.product.currentData(); self.product.clear()
        for p in self.products:
            if float(p.get("stock") or 0)<=0:continue
            if query and not any(query in str(p.get(k) or "").lower() for k in ("name","sku","barcode")):continue
            self.product.addItem(f'{p["name"]} · {p.get("sku") or p.get("barcode") or "Sin código"} · Stock {p["stock"]}',p["id"])
        index=self.product.findData(current)
        if index>=0:self.product.setCurrentIndex(index)
        self.select_product()
    def select_product(self,*_):
        item=next((p for p in self.products if p["id"]==self.product.currentData()),None)
        if item:self.price.setValue(float(item.get("wholesale_price") if self.wholesale.isChecked() and item.get("wholesale_price") is not None else item.get("price") or 0))
    def add_line(self):
        item=next((p for p in self.products if p["id"]==self.product.currentData()),None)
        if not item:return
        qty=self.qty.value()
        existing=next((x for x in self.lines if x["item_id"]==item["id"] and x["unit_price"]==self.price.value()),None)
        if existing:existing["quantity"]+=qty
        else:self.lines.append({"item_id":item["id"],"name":item["name"],"quantity":qty,"unit_price":self.price.value()})
        self.render_lines()
    def render_lines(self):
        self.table.setRowCount(len(self.lines))
        for i,line in enumerate(self.lines):
            values=[line["name"],line["quantity"],f'$ {line["unit_price"]:,.2f}',f'$ {line["quantity"]*line["unit_price"]:,.2f}',line["item_id"]]
            for j,value in enumerate(values):self.table.setItem(i,j,QTableWidgetItem(str(value)))
        self.recalculate()
    def recalculate(self):
        subtotal=sum(x["quantity"]*x["unit_price"] for x in self.lines)
        self.total.setText(f'$ {max(0,subtotal-self.discount.value()):,.2f}')
    def remove_line(self):
        row=self.table.currentRow()
        if 0<=row<len(self.lines):self.lines.pop(row);self.render_lines()
    def data(self):
        if not self.lines:raise ValueError("Agrega productos al carrito.")
        return self.service.create_sale_cart(self.lines,self.payment.currentText(),self.discount.value(),self.client.currentData(),self.notes.text().strip())


class SupplierCatalogDialog(QDialog):
    def __init__(self, service: DesktopService, supplier: dict[str, Any], parent=None):
        super().__init__(parent)
        self.service=service
        self.supplier=supplier
        self.setWindowTitle("Catálogo · "+str(supplier.get("name") or "Proveedor"))
        self.resize(850,520)
        root=QVBoxLayout(self)
        header=QLabel("Artículos y precios informados por el proveedor")
        header.setStyleSheet("font-size:18px;font-weight:800;color:"+PURPLE)
        root.addWidget(header)
        actions=QHBoxLayout()
        add=QPushButton("Agregar artículo")
        add.setObjectName("primary")
        actions.addWidget(add)
        actions.addStretch(1)
        root.addLayout(actions)
        self.table=QTableWidget(0,7)
        self.table.setHorizontalHeaderLabels(["Artículo","SKU","Código de barras","Categoría","Existencia proveedor","Costo","Precio sugerido"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        root.addWidget(self.table,1)
        close=QPushButton("Cerrar")
        close.clicked.connect(self.accept)
        root.addWidget(close,alignment=Qt.AlignmentFlag.AlignRight)
        add.clicked.connect(self.add_item)
        self.refresh()

    def refresh(self):
        rows=self.service.supplier_catalog_items(str(self.supplier["id"]))
        self.table.setRowCount(len(rows))
        for index,row in enumerate(rows):
            cost=float(row.get("cost") or 0)
            markup=float(row.get("markup_value") or 0)
            price=cost+markup if row.get("markup_type")=="FIXED" else cost*(1+markup/100)
            values=[row.get("name",""),row.get("sku",""),row.get("barcode",""),row.get("category",""),
                    f'{float(row.get("stock") or 0):g}',f"$ {cost:,.2f}",f"$ {price:,.2f}"]
            for column,value in enumerate(values):
                self.table.setItem(index,column,QTableWidgetItem(str(value)))

    def add_item(self):
        fields=[
            ("name","Nombre del artículo","text"),
            ("barcode","Código de barras","text"),
            ("sku","SKU / código proveedor","text"),
            ("category","Categoría","choice:Refacciones|Pantallas|Baterías|Centros de carga|Accesorios|Otros"),
            ("stock","Existencia disponible del proveedor","number"),
            ("cost","Costo del proveedor","number"),
            ("markup_type","Tipo de incremento","choice:PERCENT|FIXED"),
            ("markup_value","Incremento (%) o MXN","number"),
        ]
        dialog=EditDialog("Agregar artículo al catálogo",fields,self.service,parent=self)
        if dialog.exec()!=QDialog.DialogCode.Accepted:
            return
        try:
            self.service.save_supplier_catalog_item(str(self.supplier["id"]),dialog.data())
            self.refresh()
        except (ValueError,RuntimeError,KeyError,TypeError,OSError,sqlite3.Error) as error:
            QMessageBox.warning(self,"Catálogo de proveedor",str(error))


class PurchaseDialog(QDialog):
    def __init__(self, service: DesktopService, parent=None):
        super().__init__(parent); self.service=service; self.lines=[]; self.setWindowTitle("Registrar compra · recepción de inventario"); self.resize(860,560)
        root=QVBoxLayout(self); form=QFormLayout(); self.supplier=QComboBox()
        for supplier in service.list_rows("suppliers"):self.supplier.addItem(supplier["name"],supplier["id"])
        self.product=QComboBox()
        for item in service.list_rows("inventory_items"):self.product.addItem(f'{item["name"]} · Stock {item["stock"]}',item["id"])
        self.quantity=QDoubleSpinBox(); self.quantity.setRange(.01,999999); self.quantity.setValue(1); self.quantity.setDecimals(2)
        self.cost=QDoubleSpinBox(); self.cost.setMaximum(99999999); self.cost.setDecimals(2)
        add=QPushButton("Agregar partida"); add.setObjectName("primary")
        form.addRow("Proveedor",self.supplier);form.addRow("Producto",self.product);form.addRow("Cantidad",self.quantity);form.addRow("Costo unitario",self.cost);form.addRow("",add);root.addLayout(form)
        self.table=QTableWidget(0,4);self.table.setHorizontalHeaderLabels(["Producto","Cantidad","Costo unitario","Importe"]);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(self.table)
        bottom=QHBoxLayout();self.payment=QComboBox();self.payment.addItems(["PENDIENTE","EFECTIVO","TARJETA","TRANSFERENCIA"]);self.notes=QLineEdit();self.receive_now=QCheckBox("Recibir al registrar");self.receive_now.setChecked(True);self.total=QLabel("$0.00");self.total.setStyleSheet("font-size:22px;font-weight:900;color:"+PURPLE)
        bottom.addWidget(QLabel("Pago"));bottom.addWidget(self.payment);bottom.addWidget(self.receive_now);bottom.addWidget(self.notes,1);bottom.addWidget(self.total);root.addLayout(bottom)
        actions=QHBoxLayout();remove=QPushButton("Quitar partida");remove.clicked.connect(self.remove_line);actions.addWidget(remove);actions.addStretch(1)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.Save);buttons.button(QDialogButtonBox.StandardButton.Save).setText("Registrar compra");buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);actions.addWidget(buttons);root.addLayout(actions)
        add.clicked.connect(self.add_line)
    def add_line(self):
        if self.product.currentData() is None:return
        item_id=self.product.currentData();name=self.product.currentText().split(" · Stock ")[0]
        self.lines.append({"item_id":item_id,"name":name,"quantity":self.quantity.value(),"unit_cost":self.cost.value()})
        self.render_lines()
    def render_lines(self):
        self.table.setRowCount(len(self.lines))
        for i,line in enumerate(self.lines):
            for j,value in enumerate([line["name"],line["quantity"],f'$ {line["unit_cost"]:,.2f}',f'$ {line["quantity"]*line["unit_cost"]:,.2f}']):
                self.table.setItem(i,j,QTableWidgetItem(str(value)))
        self.total.setText(f'$ {sum(x["quantity"]*x["unit_cost"] for x in self.lines):,.2f}')
    def remove_line(self):
        row=self.table.currentRow()
        if 0<=row<len(self.lines):self.lines.pop(row);self.render_lines()
    def data(self):
        return self.service.create_purchase_cart(str(self.supplier.currentData()),self.lines,self.payment.currentText(),self.notes.text().strip(),self.receive_now.isChecked())


class QuoteDialog(QDialog):
    def __init__(self, service: DesktopService, parent=None):
        super().__init__(parent);self.service=service;self.lines=[];self.setWindowTitle("Nueva cotización");self.resize(820,540)
        root=QVBoxLayout(self);form=QFormLayout();self.client=QComboBox();self.client.addItem("Sin cliente asignado",None)
        for row in service.list_rows("clients"):self.client.addItem(row["name"],row["id"])
        self.product=QComboBox();self.product.addItem("Concepto / servicio manual",None)
        for item in service.list_rows("inventory_items"):self.product.addItem(item["name"],item["id"])
        self.description=QLineEdit();self.description.setPlaceholderText("Mano de obra, servicio o concepto")
        self.quantity=QDoubleSpinBox();self.quantity.setRange(.01,999999);self.quantity.setValue(1);self.quantity.setDecimals(2)
        self.price=QDoubleSpinBox();self.price.setMaximum(99999999);self.price.setDecimals(2)
        add=QPushButton("Agregar concepto");add.setObjectName("primary")
        form.addRow("Cliente",self.client);form.addRow("Producto de catálogo",self.product);form.addRow("Descripción",self.description);form.addRow("Cantidad",self.quantity);form.addRow("Precio unitario",self.price);form.addRow("",add);root.addLayout(form)
        self.table=QTableWidget(0,4);self.table.setHorizontalHeaderLabels(["Concepto","Cantidad","Precio","Importe"]);self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(self.table)
        bottom=QHBoxLayout();self.discount=QDoubleSpinBox();self.discount.setMaximum(99999999);self.discount.setDecimals(2);self.days=QSpinBox();self.days.setRange(1,365);self.days.setValue(15);self.notes=QLineEdit();self.total=QLabel("$0.00");self.total.setStyleSheet("font-size:22px;font-weight:900;color:"+PURPLE)
        bottom.addWidget(QLabel("Descuento"));bottom.addWidget(self.discount);bottom.addWidget(QLabel("Vigencia (días)"));bottom.addWidget(self.days);bottom.addWidget(self.notes,1);bottom.addWidget(self.total);root.addLayout(bottom)
        actions=QHBoxLayout();remove=QPushButton("Quitar concepto");remove.clicked.connect(self.remove_line);actions.addWidget(remove);actions.addStretch(1)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel|QDialogButtonBox.StandardButton.Save);buttons.button(QDialogButtonBox.StandardButton.Save).setText("Guardar cotización");buttons.accepted.connect(self.accept);buttons.rejected.connect(self.reject);actions.addWidget(buttons);root.addLayout(actions)
        add.clicked.connect(self.add_line);self.discount.valueChanged.connect(self.recalculate);self.product.currentIndexChanged.connect(self.select_product)
    def select_product(self,*_):
        item=next((x for x in self.service.list_rows("inventory_items") if x["id"]==self.product.currentData()),None)
        if item:self.description.setText(item["name"]);self.price.setValue(float(item.get("price") or 0))
    def add_line(self):
        description=self.description.text().strip()
        if self.product.currentData() is not None:
            item=next((x for x in self.service.list_rows("inventory_items") if x["id"]==self.product.currentData()),None)
            if item:description=item["name"]
        if not description:return
        self.lines.append({"item_id":self.product.currentData(),"description":description,"quantity":self.quantity.value(),"unit_price":self.price.value()})
        self.render_lines()
    def render_lines(self):
        self.table.setRowCount(len(self.lines))
        for i,line in enumerate(self.lines):
            for j,value in enumerate([line["description"],line["quantity"],f'$ {line["unit_price"]:,.2f}',f'$ {line["quantity"]*line["unit_price"]:,.2f}']):self.table.setItem(i,j,QTableWidgetItem(str(value)))
        self.recalculate()
    def recalculate(self):
        subtotal=sum(x["quantity"]*x["unit_price"] for x in self.lines);self.total.setText(f'$ {max(0,subtotal-self.discount.value()):,.2f}')
    def remove_line(self):
        row=self.table.currentRow()
        if 0<=row<len(self.lines):self.lines.pop(row);self.render_lines()
    def data(self):
        return self.service.create_quotation(self.client.currentData(),self.lines,self.discount.value(),self.days.value(),self.notes.text().strip())


class CredentialsDialog(QDialog):
    def __init__(self, setup: bool, parent=None):
        super().__init__(parent)
        self.setup = setup
        self.setWindowTitle("Configuración inicial de eShokFix" if setup else "Iniciar sesión en eShokFix")
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        heading = QLabel("Crear administrador principal" if setup else "Acceso al taller")
        heading.setObjectName("title")
        layout.addWidget(heading)
        form = QFormLayout()
        self.username = QLineEdit()
        self.name = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm = QLineEdit()
        self.confirm.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Usuario", self.username)
        if setup:
            form.addRow("Nombre", self.name)
        form.addRow("Contraseña", self.password)
        if setup:
            form.addRow("Confirmar contraseña", self.confirm)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Crear administrador" if setup else "Entrar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def credentials(self):
        return self.username.text().strip(), self.name.text().strip(), self.password.text()


class DesktopUserDialog(QDialog):
    def __init__(self, user=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Usuario del taller")
        form = QFormLayout(self)
        self.username = QLineEdit(str((user or {}).get("username") or ""))
        self.name = QLineEdit(str((user or {}).get("display_name") or ""))
        self.role = QComboBox()
        self.role.addItems(["ADMIN", "MANAGER", "TECHNICIAN", "CASHIER", "VIEWER"])
        if user:
            self.role.setCurrentText(user.get("role", "VIEWER"))
        self.active = QCheckBox("Cuenta activa")
        self.active.setChecked(bool((user or {}).get("active", 1)))
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText("Dejar vacío para conservar la contraseña")
        form.addRow("Usuario", self.username)
        form.addRow("Nombre", self.name)
        form.addRow("Rol", self.role)
        form.addRow("", self.active)
        form.addRow("Nueva contraseña", self.password)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)


class DesktopMainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("eShokFix | Gestión integral de taller"); self.resize(1540,960); self.setMinimumSize(1180,760)
        # Licensing is intentionally deferred; local workshop operation is available for live acceptance testing.
        self.license_manager = EnterpriseLicenseManager()
        self.database = Database()
        self.service = DesktopService(self.database)
        self.auth=DesktopAuthService(self.database)
        if self.auth.needs_initial_setup():
            setup=CredentialsDialog(True,self)
            if setup.exec()!=QDialog.DialogCode.Accepted:
                self.license_manager.close()
                raise SystemExit(0)
            username,name,password=setup.credentials()
            if password!=setup.confirm.text():
                QMessageBox.critical(self,"Configuración","Las contraseñas no coinciden.")
                self.license_manager.close()
                raise SystemExit(1)
            try:
                self.auth.create_initial_admin(username,name,password)
            except AuthError as error:
                QMessageBox.critical(self,"Configuración",str(error))
                self.license_manager.close()
                raise SystemExit(1)
        self.current_user=self.auth.restore_session()
        while self.current_user is None:
            login=CredentialsDialog(False,self)
            if login.exec()!=QDialog.DialogCode.Accepted:
                self.license_manager.close()
                raise SystemExit(0)
            username,_name,password=login.credentials()
            try:
                self.current_user=self.auth.login(username,password)
            except AuthError as error:
                QMessageBox.warning(self,"Acceso",str(error))
        central=QWidget(); outer=QHBoxLayout(central); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        side=QFrame();side.setObjectName("sidebar");side.setFixedWidth(250);sl=QVBoxLayout(side);sl.setContentsMargins(18,24,18,20)
        brand=QLabel("eShokFix");brand.setObjectName("brand");sl.addWidget(brand);caption=QLabel("GESTIÓN INTEGRAL");caption.setObjectName("caption");sl.addWidget(caption);sl.addSpacing(18)
        self.stack=QStackedWidget();self.pages={};self.buttons={}
        module_permissions={"dashboard":"dashboard.view","global_search":"dashboard.view","alerts":"dashboard.view","price_checker":"inventory.view","service_orders":"orders.view","quotations":"quotations.view","clients":"clients.view","devices":"clients.view","suppliers":"purchases.view","inventory_items":"inventory.view","pos":"sales.view","purchases":"purchases.view","cash_movements":"cash.view","cash_cuts":"cash.view","warranties":"warranties.view","reports":"reports.view","users":"users.manage","settings":"settings.view","sync":"dashboard.view"}
        for label,key in MODULES:
            b=QPushButton(label);b.setObjectName("nav");b.setCursor(Qt.CursorShape.PointingHandCursor);b.clicked.connect(lambda _=False,k=key:self.open_page(k));b.setEnabled(self.auth.can(self.current_user,module_permissions.get(key,"dashboard.view")));sl.addWidget(b);self.buttons[key]=b
        sl.addStretch(1);sl.addWidget(QLabel("eShokTech · Windows"));outer.addWidget(side);outer.addWidget(self.stack,1);self.setCentralWidget(central)
        self.setStyleSheet("""
        QMainWindow,QWidget{background:#F7F5FA;color:#292432;font-family:'Segoe UI';}
        QFrame#sidebar{background:#fff;border-right:1px solid #E8E1F0;}
        QLabel#brand{font-size:29px;font-weight:900;color:#6C4AB6;} QLabel#caption{font-size:9px;letter-spacing:2px;color:#93889D;font-weight:800;}
        QPushButton#nav{text-align:left;border:0;border-radius:9px;padding:12px;color:#655B70;font-size:13px;}
        QPushButton#nav:hover{background:#F0EAF8;color:#6C4AB6;}
        QLabel#title{font-size:25px;font-weight:850;color:#30283A;}
        QLineEdit,QTextEdit,QComboBox,QSpinBox,QDoubleSpinBox{background:#fff;border:1px solid #DED6E8;border-radius:7px;padding:8px;}
        QTableWidget{background:#fff;border:1px solid #E8E1F0;border-radius:10px;gridline-color:#F0ECF4;}
        QHeaderView::section{background:#F0EAF8;color:#51445F;border:0;padding:9px;font-weight:700;}
        QPushButton#primary{background:#6C4AB6;color:#fff;border:0;border-radius:8px;padding:9px 16px;font-weight:700;}
        QPushButton#danger{background:#FCE8EA;color:#A22D3B;border:0;border-radius:8px;padding:8px 14px;}
        QFrame#metric{background:#fff;border:1px solid #E8E1F0;border-radius:13px;min-height:95px;}
        """)
        self.open_page("dashboard")
    def open_page(self,key):
        module_permissions={"dashboard":"dashboard.view","global_search":"dashboard.view","alerts":"dashboard.view","price_checker":"inventory.view","service_orders":"orders.view","quotations":"quotations.view","cash_cuts":"cash.view","clients":"clients.view","devices":"clients.view","suppliers":"purchases.view","inventory_items":"inventory.view","pos":"sales.view","purchases":"purchases.view","cash_movements":"cash.view","warranties":"warranties.view","reports":"reports.view","users":"users.manage","settings":"settings.view","sync":"dashboard.view"}
        if not self.auth.can(self.current_user,module_permissions.get(key,"dashboard.view")):
            QMessageBox.warning(self,"Permisos","Tu usuario no tiene permiso para abrir este módulo.")
            return
        if key not in self.pages:
            if key=="dashboard":page=self.dashboard_page()
            elif key=="pos":page=self.pos_page()
            elif key=="reports":page=self.reports_page()
            elif key=="global_search":page=self.global_search_page()
            elif key=="price_checker":page=self.price_checker_page()
            elif key=="alerts":page=self.alerts_page()
            elif key=="quotations":page=self.quotations_page()
            elif key=="sync":page=self.sync_page()
            elif key=="users":page=self.users_page()
            elif key=="settings":page=self.settings_page()
            else:page=self.data_page(key)
            self.pages[key]=page;self.stack.addWidget(page)
        page=self.pages[key]
        if hasattr(page,"refresh"):page.refresh()
        self.stack.setCurrentWidget(page)
        for k,b in self.buttons.items():b.setStyleSheet("background:#F0EAF8;color:#6C4AB6;font-weight:800;" if k==key else "")
    def header(self,title,subtitle):
        box=QVBoxLayout();t=QLabel(title);t.setObjectName("title");s=QLabel(subtitle);s.setStyleSheet("color:#93889D");box.addWidget(t);box.addWidget(s);return box
    def dashboard_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24);root.addLayout(self.header("Resumen del taller","Indicadores de operación local y actividad reciente"))
        metrics=QHBoxLayout();root.addLayout(metrics)
        root.addWidget(QLabel("Ventas de los últimos 7 días"))
        sales_chart=QHBoxLayout();root.addLayout(sales_chart)
        def refresh():
            data=self.service.dashboard()
            while metrics.count():
                it=metrics.takeAt(0)
                if it.widget():it.widget().deleteLater()
            for label,value in [("Órdenes activas",data["orders_active"]),("Listas para entregar",data["orders_ready"]),("Clientes",data["clients"]),("Stock bajo",data["low_stock"]),("Ventas de hoy",f'$ {data["sales_today"]:,.2f}'),("Saldo de caja",f'$ {data["cash_balance"]:,.2f}')]:
                card=QFrame();card.setObjectName("metric");lay=QVBoxLayout(card);num=QLabel(str(value));num.setStyleSheet("font-size:24px;font-weight:900;color:"+PURPLE);cap=QLabel(label);cap.setStyleSheet("color:#91879B");lay.addWidget(num);lay.addWidget(cap);metrics.addWidget(card)
            while sales_chart.count():
                item=sales_chart.takeAt(0)
                if item.widget():item.widget().deleteLater()
            with self.database.connect() as db:
                daily=[dict(row) for row in db.execute("SELECT date(created_at,'localtime') day,COALESCE(SUM(total),0) total FROM sales WHERE date(created_at,'localtime')>=date('now','localtime','-6 days') GROUP BY date(created_at,'localtime') ORDER BY day").fetchall()]
            peak=max((float(row["total"] or 0) for row in daily),default=0) or 1
            for row in daily:
                column=QVBoxLayout();day=QLabel(str(row["day"])[5:]);day.setStyleSheet("color:#91879B;font-size:10px")
                bar=QProgressBar();bar.setRange(0,100);bar.setValue(round(float(row["total"] or 0)/peak*100));bar.setFormat(f'$ {float(row["total"] or 0):,.0f}');bar.setTextVisible(True);bar.setMinimumWidth(125)
                column.addWidget(day);column.addWidget(bar);sales_chart.addLayout(column)
            sales_chart.addStretch(1)
            table.setRowCount(len(data["recent"]))
            for i,row in enumerate(data["recent"]):
                for j,key in enumerate(["folio","client","failure_description","status","total"]):table.setItem(i,j,QTableWidgetItem(str(row.get(key,""))))
        table=QTableWidget(0,5);table.setHorizontalHeaderLabels(["Folio","Cliente","Falla","Estado","Total"]);table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        root.addWidget(QLabel("Órdenes recientes"));root.addWidget(table);w.refresh=refresh;refresh();return w
    def data_page(self,key):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(26,22,26,22);title=dict(MODULES).get(key,key);root.addLayout(self.header(title,"Consulta, administra y actualiza los registros del negocio"))
        bar=QHBoxLayout();search=QLineEdit();search.setPlaceholderText("Buscar por nombre, folio, teléfono, SKU o código…");bar.addWidget(search,1)
        add=QPushButton("+ Nuevo");add.setObjectName("primary");bar.addWidget(add)
        edit=QPushButton("Editar");delete=QPushButton("Archivar / eliminar");delete.setObjectName("danger");bar.addWidget(edit);bar.addWidget(delete)
        manage_permissions={"clients":"clients.manage","devices":"devices.manage","suppliers":"purchases.manage","inventory_items":"inventory.manage","service_orders":"orders.manage","quotations":"quotations.manage","purchases":"purchases.manage","sales":"sales.manage","cash_movements":"cash.manage","warranties":"orders.manage","users":"users.manage","settings":"settings.manage"}
        can_manage=self.auth.can(self.current_user,manage_permissions.get(key,"settings.manage"))
        derived_view=key in {"sales","warranties","cash_cuts"}
        add.setEnabled(can_manage and not derived_view)
        edit.setEnabled(can_manage and not derived_view);delete.setEnabled(can_manage and not derived_view)
        if key=="service_orders":
            status=QPushButton("Cambiar estado");pay=QPushButton("Registrar pago");part=QPushButton("Agregar refacción");warranty=QPushButton("Crear garantía");printb=QPushButton("Imprimir orden");details=QPushButton("Ver expediente");evidence=QPushButton("Adjuntar evidencia")
            status.setEnabled(self.auth.can(self.current_user,"orders.manage"));part.setEnabled(self.auth.can(self.current_user,"orders.manage"));pay.setEnabled(self.auth.can(self.current_user,"orders.pay"));warranty.setEnabled(self.auth.can(self.current_user,"orders.manage"));evidence.setEnabled(self.auth.can(self.current_user,"orders.manage"))
            for b in (details,evidence,status,pay,part,warranty,printb):bar.addWidget(b)
        elif key=="inventory_items":
            adjust=QPushButton("Ajustar stock");history=QPushButton("Historial");adjust.setEnabled(self.auth.can(self.current_user,"inventory.manage"));bar.addWidget(adjust);bar.addWidget(history)
        elif key=="suppliers":
            catalog=QPushButton("Catálogo de productos")
            catalog.setEnabled(self.auth.can(self.current_user,"purchases.manage"))
            bar.addWidget(catalog)
        elif key=="purchases":
            pay=QPushButton("Registrar abono");receive=QPushButton("Recibir mercancía");return_purchase=QPushButton("Devolver proveedor")
            can_purchase_manage=self.auth.can(self.current_user,"purchases.manage")
            for action in (pay,receive,return_purchase):action.setEnabled(can_purchase_manage)
            bar.addWidget(pay);bar.addWidget(receive);bar.addWidget(return_purchase)
        elif key=="sales":
            printb=QPushButton("Imprimir ticket");return_sale=QPushButton("Devolver producto")
            return_sale.setEnabled(self.auth.can(self.current_user,"sales.manage"));bar.addWidget(printb);bar.addWidget(return_sale)
        elif key=="cash_movements":
            cut=QPushButton("Cerrar corte");cut.setEnabled(self.auth.can(self.current_user,"cash.manage"));bar.addWidget(cut)
        elif key=="settings":
            backup=QPushButton("Crear respaldo");restore=QPushButton("Restaurar respaldo")
            backup.setEnabled(self.auth.can(self.current_user,"settings.manage"))
            restore.setEnabled(self.auth.can(self.current_user,"settings.manage"))
            bar.addWidget(backup);bar.addWidget(restore)
        root.addLayout(bar);table=QTableWidget();table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows);table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);table.verticalHeader().setVisible(False);table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(table,1)
        def refresh():
            if key=="service_orders":
                rows=self.service.list_rows(key,search.text())
                with self.database.connect() as db:
                    for r in rows:
                        c=db.execute("SELECT name FROM clients WHERE id=?",(r["client_id"],)).fetchone();d=db.execute("SELECT brand,model FROM devices WHERE id=?",(r.get("device_id"),)).fetchone() if r.get("device_id") else None
                        r["client_name"]=c["name"] if c else "";r["device_label"]=(str(d["brand"] or "")+" "+str(d["model"] or "")).strip() if d else "";r["balance"]=float(r.get("total") or 0)-float(r.get("paid") or 0)
            elif key=="devices":
                rows=self.service.list_rows(key,search.text())
                with self.database.connect() as db:
                    for r in rows:
                        c=db.execute("SELECT name FROM clients WHERE id=?",(r["client_id"],)).fetchone();r["client_name"]=c["name"] if c else ""
            elif key=="sales":
                rows=self.service.list_rows(key,search.text())
                with self.database.connect() as db:
                    for r in rows:
                        c=db.execute("SELECT name FROM clients WHERE id=?",(r.get("client_id"),)).fetchone() if r.get("client_id") else None;r["client_name"]=c["name"] if c else "Mostrador"
            elif key=="purchases":
                rows=self.service.list_rows(key,search.text())
                with self.database.connect() as db:
                    for r in rows:
                        s=db.execute("SELECT name FROM suppliers WHERE id=?",(r.get("supplier_id"),)).fetchone() if r.get("supplier_id") else None;r["supplier_name"]=s["name"] if s else ""
            elif key=="warranties":
                rows=self.service.list_rows(key,search.text())
                with self.database.connect() as db:
                    for r in rows:
                        o=db.execute("SELECT folio FROM service_orders WHERE id=?",(r["order_id"],)).fetchone();r["order_folio"]=o["folio"] if o else ""
            else:rows=self.service.list_rows(key,search.text())
            columns=HEADERS.get(key,[])
            table.setColumnCount(len(columns));table.setHorizontalHeaderLabels([c for _,c in columns]);table.setRowCount(len(rows))
            for i,row in enumerate(rows):
                for j,(field,_) in enumerate(columns):
                    val=row.get(field,"")
                    if field=="active":val="Sí" if val else "No"
                    if isinstance(val,float):val=f"{val:,.2f}"
                    item=QTableWidgetItem("" if val is None else str(val));item.setData(Qt.ItemDataRole.UserRole,row.get("id"));table.setItem(i,j,item)
            table._rows=rows
        def selected():
            row=table.currentRow()
            return table._rows[row] if row>=0 and row<len(getattr(table,"_rows",[])) else None
        if key=="suppliers":
            def open_supplier_catalog():
                supplier=selected()
                if not supplier:
                    QMessageBox.information(self,"Catálogo","Selecciona primero un proveedor.")
                    return
                dialog=SupplierCatalogDialog(self.service,supplier,self)
                dialog.exec()
            catalog.clicked.connect(open_supplier_catalog)
        def create():
            try:
                if key=="service_orders":
                    dlg=OrderDialog(self.service,self)
                    if dlg.exec()==QDialog.DialogCode.Accepted:self.service.create_order(dlg.data())
                elif key=="purchases":
                    dlg=PurchaseDialog(self.service,self)
                    if dlg.exec()==QDialog.DialogCode.Accepted:dlg.data()
                elif key=="cash_movements":
                    dlg=EditDialog("Movimiento de caja",[("movement_type","Tipo","choice:IN|OUT"),("concept","Concepto","text"),("amount","Importe","number"),("reference","Referencia","text")],self.service,parent=self)
                    if dlg.exec()==QDialog.DialogCode.Accepted:
                        v=dlg.data();self.service.add_cash_movement(v["movement_type"]=="IN",v["amount"],v["concept"],v["reference"])
                else:
                    fields=FIELDS.get(key)
                    if not fields:return
                    dlg=EditDialog("Nuevo registro",fields,self.service,parent=self)
                    if dlg.exec()==QDialog.DialogCode.Accepted:self.service.save_record(key,dlg.data())
                refresh()
            except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as e:QMessageBox.warning(self,"No se pudo guardar",str(e))
        def update():
            row=selected()
            if not row:return
            if key=="service_orders":
                fields=[("diagnosis","Diagnóstico","memo"),("technician","Técnico","text"),("labor","Mano de obra","number"),("discount","Descuento","number"),("warranty_days","Garantía (días)","number"),("estimated_delivery_at","Entrega estimada","text"),("notes","Notas","memo")]
                dlg=EditDialog("Editar orden de servicio",fields,self.service,row,self)
                if dlg.exec()==QDialog.DialogCode.Accepted:
                    try:self.service.update_order(row["id"],dlg.data());refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as e:QMessageBox.warning(self,"Orden",str(e))
                return
            fields=FIELDS.get(key)
            if not fields:return
            dlg=EditDialog("Editar registro",fields,self.service,row,self)
            if dlg.exec()==QDialog.DialogCode.Accepted:
                try:self.service.save_record(key,dlg.data(),str(row["id"]));refresh()
                except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as e:QMessageBox.warning(self,"Edición",str(e))
        def remove():
            row=selected()
            if not row:return
            if QMessageBox.question(self,"Confirmar","¿Deseas archivar o eliminar este registro?")!=QMessageBox.StandardButton.Yes:return
            try:self.service.delete_record(key,str(row["id"]));refresh()
            except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as e:QMessageBox.warning(self,"Eliminación",str(e))
        add.clicked.connect(create);edit.clicked.connect(update);delete.clicked.connect(remove);search.textChanged.connect(refresh)
        if key=="service_orders":
            def change_status():
                r=selected()
                if not r:return
                target,ok=QInputDialog.getItem(self,"Estado de orden","Nuevo estado:",ORDER_STATES,ORDER_STATES.index(r["status"]) if r["status"] in ORDER_STATES else 0,False)
                if ok:
                    try:self.service.transition_order(r["id"],target);refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as error:QMessageBox.warning(self,"Estado",str(error))
            status.clicked.connect(change_status)
            def show_details():
                r=selected()
                if not r:return
                data=self.service.order_details(r["id"]);o=data["order"]
                text=f'Folio: {o["folio"]}\\nCliente: {o["client_name"]}\\nEquipo: {o.get("brand") or ""} {o.get("model") or ""}\\nEstado: {o["status"]}\\nFalla: {o["failure_description"]}\\nDiagnóstico: {o["diagnosis"]}\\nTotal: $ {o["total"]:.2f}\\nPagado: $ {o["paid"]:.2f}\\nSaldo: $ {float(o["total"])-float(o["paid"]):.2f}\\n\\nHISTORIAL\\n'
                text+="\\n".join(f'{e["created_at"]} · {e["to_status"]} · {e["description"]}' for e in data["events"])
                text+="\\n\\nPAGOS\\n"+"\\n".join(f'{p["created_at"]} · $ {p["amount"]:.2f} · {p["method"]}' for p in data["payments"])
                text+="\\n\\nREFACCIONES\\n"+"\\n".join(f'{p["description"]} · {p["quantity"]} · $ {p["line_total"]:.2f}' for p in data["parts"])
                text+="\\n\\nEVIDENCIAS\\n"+"\\n".join(f'{e["caption"]} · {e["file_path"]}' for e in data["evidence"])
                QMessageBox.information(self,"Expediente "+str(o["folio"]),text)
            details.clicked.connect(show_details)
            def attach_evidence():
                r=selected()
                if not r:return
                path,_=QFileDialog.getOpenFileName(self,"Adjuntar evidencia a la orden","","Imágenes y documentos (*.png *.jpg *.jpeg *.webp *.pdf *.doc *.docx);;Todos los archivos (*.*)")
                if not path:return
                caption,ok=QInputDialog.getText(self,"Evidencia","Descripción de la evidencia:")
                if ok:
                    try:self.service.add_evidence(r["id"],path,caption or "Evidencia de orden","photo" if path.lower().endswith((".png",".jpg",".jpeg",".webp")) else "document");refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as error:QMessageBox.warning(self,"Evidencia",str(error))
            evidence.clicked.connect(attach_evidence)
            def register_payment():
                r=selected()
                if not r:return
                amount,ok=QInputDialog.getDouble(self,"Pago de orden","Importe:",0,0,99999999,2)
                if not ok:return
                method,ok=QInputDialog.getItem(self,"Método de pago","Método:",["EFECTIVO","TARJETA","TRANSFERENCIA","OTRO"],0,False)
                if ok:
                    try:self.service.record_order_payment(r["id"],amount,method);refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as e:QMessageBox.warning(self,"Pago",str(e))
            pay.clicked.connect(register_payment)
            def add_part():
                r=selected()
                if not r:return
                products=self.service.list_rows("inventory_items")
                if not products:return
                names=[f'{p["name"]} · stock {p["stock"]} · $ {p["price"]}' for p in products]
                chosen,ok=QInputDialog.getItem(self,"Refacción","Artículo:",names,0,False)
                if not ok:return
                p=products[names.index(chosen)];qty,ok=QInputDialog.getDouble(self,"Cantidad","Cantidad:",1,.01,999999,2)
                if ok:
                    try:self.service.add_order_part(r["id"],p["id"],qty);refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as e:QMessageBox.warning(self,"Refacción",str(e))
            part.clicked.connect(add_part)
            def warranty_create():
                r=selected()
                if not r:return
                days,ok=QInputDialog.getInt(self,"Garantía","Días de garantía:",int(r.get("warranty_days") or 30),0,3650)
                if ok:
                    try:self.service.create_warranty(r["id"],days,"Garantía sobre el servicio realizado.");refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as e:QMessageBox.warning(self,"Garantía",str(e))
            warranty.clicked.connect(warranty_create)
            printb.clicked.connect(lambda:self.print_record(selected(),"Orden de servicio"))
        if key=="inventory_items":
            def stock_adjust():
                r=selected()
                if not r:return
                delta,ok=QInputDialog.getDouble(self,"Ajuste de inventario","Cantidad (positiva suma, negativa resta):",0,-999999,999999,2)
                if not ok:return
                reason,ok=QInputDialog.getText(self,"Motivo del ajuste","Motivo:")
                if not ok:return
                try:
                    self.service.adjust_inventory(r["id"],delta,reason)
                    refresh()
                except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as error:QMessageBox.warning(self,"Inventario",str(error))
            adjust.clicked.connect(stock_adjust)
            def show_inventory_history():
                r=selected()
                if not r:return
                prices=self.service.inventory_price_history(r["id"])
                with self.database.connect() as db:
                    movements=[dict(x) for x in db.execute("SELECT movement_type,quantity,reason,created_at FROM inventory_movements WHERE item_id=? ORDER BY created_at DESC LIMIT 50",(r["id"],)).fetchall()]
                lines=["HISTORIAL DE EXISTENCIAS"]+[f'{x["created_at"]} · {x["movement_type"]} {x["quantity"]} · {x["reason"]}' for x in movements]
                lines+=["","HISTORIAL DE PRECIOS"]+[f'{x["changed_at"]} · $ {x["old_price"]:.2f} → $ {x["new_price"]:.2f}' for x in prices]
                QMessageBox.information(self,"Historial de inventario","\\n".join(lines))
            history.clicked.connect(show_inventory_history)
        if key=="purchases":
            def purchase_payment():
                r=selected()
                if not r:return
                amount,ok=QInputDialog.getDouble(self,"Abono de compra","Importe:",0,0,99999999,2)
                if not ok:return
                method,ok=QInputDialog.getItem(self,"Método","Método:",["EFECTIVO","TARJETA","TRANSFERENCIA","OTRO"],0,False)
                if ok:
                    try:
                        self.service.record_purchase_payment(r["id"],amount,method)
                        refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as error:
                        QMessageBox.warning(self,"Pago",str(error))
            pay.clicked.connect(purchase_payment)
            def receive_purchase():
                r=selected()
                if not r:return
                lines=self.service.purchase_items(r["id"])
                pending=[line for line in lines if float(line.get("received_quantity") or 0)<float(line["quantity"])]
                if not pending:
                    QMessageBox.information(self,"Recepción","Esta compra ya está recibida.");return
                labels=[f'{line["description"]} · Pendiente {float(line["quantity"])-float(line.get("received_quantity") or 0):g}' for line in pending]
                chosen,ok=QInputDialog.getItem(self,"Recibir mercancía","Partida:",labels,0,False)
                if not ok:return
                line=pending[labels.index(chosen)];remaining=float(line["quantity"])-float(line.get("received_quantity") or 0)
                quantity,ok=QInputDialog.getDouble(self,"Cantidad recibida","Cantidad:",remaining,.01,remaining,2)
                if ok:
                    try:self.service.receive_purchase_item(r["id"],line["id"],quantity);refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as error:QMessageBox.warning(self,"Recepción",str(error))
            receive.clicked.connect(receive_purchase)
            def process_purchase_return():
                r=selected()
                if not r:return
                lines=self.service.purchase_items(r["id"])
                pending=[line for line in lines if float(line.get("received_quantity") or 0)>float(line.get("returned_quantity") or 0)]
                if not pending:
                    QMessageBox.information(self,"Devolución","No hay partidas recibidas disponibles para devolver.");return
                labels=[f'{line["description"]} · Disponible {float(line.get("received_quantity") or 0)-float(line.get("returned_quantity") or 0):g}' for line in pending]
                chosen,ok=QInputDialog.getItem(self,"Devolución a proveedor","Partida:",labels,0,False)
                if not ok:return
                line=pending[labels.index(chosen)];remaining=float(line.get("received_quantity") or 0)-float(line.get("returned_quantity") or 0)
                quantity,ok=QInputDialog.getDouble(self,"Cantidad","Cantidad a devolver:",remaining,.01,remaining,2)
                if not ok:return
                reason,ok=QInputDialog.getText(self,"Motivo","Motivo de devolución:")
                if ok:
                    try:self.service.return_purchase_item(r["id"],line["id"],quantity,reason);refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as error:QMessageBox.warning(self,"Devolución",str(error))
            return_purchase.clicked.connect(process_purchase_return)
        if key=="sales":
            def process_return():
                r=selected()
                if not r:return
                lines=self.service.sale_items(r["id"])
                pending=[line for line in lines if float(line.get("returned_quantity") or 0)<float(line["quantity"])]
                if not pending:
                    QMessageBox.information(self,"Devolución","Esta venta no tiene partidas disponibles para devolución.");return
                labels=[f'{line["description"]} · Disponible {float(line["quantity"])-float(line.get("returned_quantity") or 0):g}' for line in pending]
                chosen,ok=QInputDialog.getItem(self,"Devolución de venta","Producto:",labels,0,False)
                if not ok:return
                line=pending[labels.index(chosen)];remaining=float(line["quantity"])-float(line.get("returned_quantity") or 0)
                quantity,ok=QInputDialog.getDouble(self,"Cantidad","Cantidad a devolver:",remaining,.01,remaining,2)
                if not ok:return
                reason,ok=QInputDialog.getText(self,"Motivo","Motivo de devolución:")
                if not ok:return
                method,ok=QInputDialog.getItem(self,"Reembolso","Método:",["EFECTIVO","TARJETA","TRANSFERENCIA","OTRO"],0,False)
                if ok:
                    try:self.service.return_sale_item(r["id"],line["id"],quantity,reason,method);refresh()
                    except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as error:QMessageBox.warning(self,"Devolución",str(error))
            return_sale.clicked.connect(process_return)
        if key=="cash_movements":
            cut.clicked.connect(lambda:self.close_cut(refresh))
        if key=="settings":
            def create_backup():
                path,_=QFileDialog.getSaveFileName(self,"Guardar respaldo de eShokFix","eshokfix-respaldo.sqlite3","Base de datos SQLite (*.sqlite3 *.db)")
                if not path:return
                try:
                    saved=DatabaseBackup(self.database).create_backup(Path(path))
                    QMessageBox.information(self,"Respaldo creado",f"El respaldo se verificó correctamente:\\n{saved}")
                except (ValueError,RuntimeError,OSError,sqlite3.Error) as error:
                    QMessageBox.warning(self,"Respaldo",str(error))
            def restore_backup():
                path,_=QFileDialog.getOpenFileName(self,"Seleccionar respaldo de eShokFix","","Base de datos SQLite (*.sqlite3 *.db)")
                if not path:return
                answer=QMessageBox.warning(self,"Restaurar respaldo","Se reemplazarán los datos locales actuales por los del respaldo seleccionado. Esta acción no se puede deshacer.\\n\\n¿Continuar?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
                if answer!=QMessageBox.StandardButton.Yes:return
                try:
                    DatabaseBackup(self.database).restore_backup(Path(path))
                    for page in self.pages.values():
                        if hasattr(page,"refresh"):page.refresh()
                    QMessageBox.information(self,"Restauración completada","La base de datos fue restaurada y superó la comprobación de integridad.")
                except (ValueError,RuntimeError,OSError,sqlite3.Error) as error:
                    QMessageBox.warning(self,"Restauración",str(error))
            backup.clicked.connect(create_backup);restore.clicked.connect(restore_backup)
        if key=="sales":printb.clicked.connect(lambda:self.print_record(selected(),"Ticket de venta"))
        refresh();w.refresh=refresh;return w
    def settings_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24)
        root.addLayout(self.header("Configuración del establecimiento","Datos comerciales, preferencias operativas y protección de la información"))
        form=QFormLayout();fields=[
            ("shop_name","Nombre del establecimiento"),
            ("business.phone","Teléfono"),
            ("business.whatsapp","WhatsApp"),
            ("business.email","Correo"),
            ("business.rfc","RFC"),
            ("business.address","Dirección"),
            ("business.facebook","Facebook"),
            ("ticket.footer","Pie de ticket"),
        ]
        stored={row["key"]:row["value"] for row in self.service.list_rows("settings")}
        widgets={}
        for key,label in fields:
            widget=QLineEdit(str(stored.get(key) or ""));widgets[key]=widget;form.addRow(label,widget)
        warranty=QSpinBox();warranty.setRange(0,3650);warranty.setValue(int(stored.get("warranty.default_days") or 30))
        form.addRow("Garantía predeterminada (días)",warranty);root.addLayout(form)
        actions=QHBoxLayout();save=QPushButton("Guardar configuración");save.setObjectName("primary")
        backup=QPushButton("Crear respaldo");restore=QPushButton("Restaurar respaldo")
        can_manage=self.auth.can(self.current_user,"settings.manage")
        for button in (save,backup,restore):button.setEnabled(can_manage)
        actions.addWidget(save);actions.addStretch(1);actions.addWidget(backup);actions.addWidget(restore);root.addLayout(actions)
        note=QLabel("Los respaldos se validan antes de guardarse o restaurarse. La restauración sustituye los datos locales actuales.")
        note.setWordWrap(True);note.setStyleSheet("color:#93889D");root.addWidget(note);root.addStretch(1)
        def save_settings():
            try:
                for key,widget in widgets.items():
                    self.service.save_record("settings",{"key":key,"value":widget.text().strip()})
                self.service.save_record("settings",{"key":"warranty.default_days","value":str(warranty.value())})
                QMessageBox.information(self,"Configuración","Los datos del establecimiento se guardaron correctamente.")
            except (ValueError,RuntimeError,KeyError,TypeError,OSError,sqlite3.Error) as error:
                QMessageBox.warning(self,"Configuración",str(error))
        def create_backup():
            path,_=QFileDialog.getSaveFileName(self,"Guardar respaldo de eShokFix","eshokfix-respaldo.sqlite3","Base de datos SQLite (*.sqlite3 *.db)")
            if not path:return
            try:
                saved=DatabaseBackup(self.database).create_backup(Path(path))
                QMessageBox.information(self,"Respaldo creado",f"El respaldo se verificó correctamente:\\n{saved}")
            except (ValueError,RuntimeError,OSError,sqlite3.Error) as error:
                QMessageBox.warning(self,"Respaldo",str(error))
        def restore_backup():
            path,_=QFileDialog.getOpenFileName(self,"Seleccionar respaldo de eShokFix","","Base de datos SQLite (*.sqlite3 *.db)")
            if not path:return
            answer=QMessageBox.warning(self,"Restaurar respaldo","Se reemplazarán los datos locales actuales por los del respaldo seleccionado. Esta acción no se puede deshacer.\\n\\n¿Continuar?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
            if answer!=QMessageBox.StandardButton.Yes:return
            try:
                DatabaseBackup(self.database).restore_backup(Path(path))
                for page in self.pages.values():
                    if hasattr(page,"refresh"):page.refresh()
                QMessageBox.information(self,"Restauración completada","La base de datos fue restaurada y superó la comprobación de integridad.")
            except (ValueError,RuntimeError,OSError,sqlite3.Error) as error:
                QMessageBox.warning(self,"Restauración",str(error))
        save.clicked.connect(save_settings);backup.clicked.connect(create_backup);restore.clicked.connect(restore_backup)
        return w

    def global_search_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24)
        root.addLayout(self.header("Búsqueda global","Localiza clientes, equipos, órdenes, artículos, ventas, compras y garantías"))
        search=QLineEdit();search.setPlaceholderText("Nombre, teléfono, IMEI, serie, folio, SKU o código de barras…");root.addWidget(search)
        table=QTableWidget(0,4);table.setHorizontalHeaderLabels(["Módulo","Registro","Detalle","Identificador"]);table.setColumnHidden(3,True)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows);table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(table,1)
        sources=[
            ("Clientes","clients","name",("phone","whatsapp","email")),
            ("Equipos","devices","model",("brand","imei","serial","device_type")),
            ("Órdenes","service_orders","folio",("failure_description","diagnosis","status")),
            ("Inventario","inventory_items","name",("sku","barcode","category")),
            ("Proveedores","suppliers","name",("phone","email")),
            ("Compras","purchases","folio",("status","payment_method")),
            ("Ventas","sales","folio",("payment_method","notes")),
            ("Cotizaciones","quotations","folio",("status","notes")),
            ("Garantías","warranties","order_id",("status","terms")),
        ]
        def refresh():
            query=search.text().strip()
            rows=[]
            if len(query)>=2:
                for label,module,title_field,detail_fields in sources:
                    for item in self.service.list_rows(module,query,limit=40):
                        title=str(item.get(title_field) or item.get("name") or item.get("folio") or item.get("id") or "")
                        detail=" · ".join(str(item.get(field) or "") for field in detail_fields if item.get(field) not in (None,""))
                        rows.append((label,title,detail,str(item.get("id") or "")))
            table.setRowCount(len(rows))
            for i,row in enumerate(rows):
                for j,value in enumerate(row):table.setItem(i,j,QTableWidgetItem(value))
            table._rows=rows
        search.textChanged.connect(refresh);refresh();w.refresh=refresh;return w

    def price_checker_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24)
        root.addLayout(self.header("Consulta rápida de precios","Consulta precios público y mayoreo, costo y existencias sin modificar el catálogo"))
        search=QLineEdit();search.setPlaceholderText("Buscar por nombre, SKU o código de barras…");root.addWidget(search)
        table=QTableWidget(0,7);table.setHorizontalHeaderLabels(["Artículo","SKU","Código de barras","Existencia","Costo","Público","Mayoreo"])
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows);table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(table,1)
        def refresh():
            rows=self.service.list_rows("inventory_items",search.text())
            table.setRowCount(len(rows));table._rows=rows
            for i,item in enumerate(rows):
                values=[item.get("name",""),item.get("sku") or "",item.get("barcode") or "",f'{float(item.get("stock") or 0):g}',f'$ {float(item.get("cost") or 0):,.2f}',f'$ {float(item.get("price") or 0):,.2f}',f'$ {float(item.get("wholesale_price") or 0):,.2f}' if item.get("wholesale_price") is not None else "No definido"]
                for j,value in enumerate(values):table.setItem(i,j,QTableWidgetItem(str(value)))
        search.textChanged.connect(refresh);refresh();w.refresh=refresh;return w

    def pos_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24);root.addLayout(self.header("Punto de venta","Venta rápida con carrito, precios de mayoreo y lector USB"))
        row=QHBoxLayout();button=QPushButton("＋ Nueva venta / abrir carrito");button.setObjectName("primary");row.addWidget(button);row.addStretch(1);root.addLayout(row)
        table=QTableWidget(0,6);table.setHorizontalHeaderLabels(["Folio","Cliente","Subtotal","Descuento","Total","Fecha"]);table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(table)
        def refresh():
            rows=self.service.list_rows("sales");table.setRowCount(len(rows))
            with self.database.connect() as db:
                for i,r in enumerate(rows):
                    c=db.execute("SELECT name FROM clients WHERE id=?",(r.get("client_id"),)).fetchone() if r.get("client_id") else None
                    vals=[r["folio"],c["name"] if c else "Mostrador",r["subtotal"],r["discount"],r["total"],r["created_at"]]
                    for j,v in enumerate(vals):table.setItem(i,j,QTableWidgetItem(str(v)))
        def sell():
            dlg=CartDialog(self.service,self)
            if dlg.exec()==QDialog.DialogCode.Accepted:
                try:dlg.data();refresh();QMessageBox.information(self,"Venta registrada","La venta y los movimientos de inventario quedaron registrados.")
                except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as e:QMessageBox.warning(self,"Venta",str(e))
        button.clicked.connect(sell);refresh();w.refresh=refresh;return w

    def users_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24)
        root.addLayout(self.header("Usuarios y permisos","Cuentas locales, roles y acceso a módulos"))
        bar=QHBoxLayout();add=QPushButton("+ Nuevo usuario");add.setObjectName("primary");edit=QPushButton("Editar");toggle=QPushButton("Activar / desactivar")
        bar.addWidget(add);bar.addWidget(edit);bar.addWidget(toggle);bar.addStretch(1);root.addLayout(bar)
        table=QTableWidget(0,4);table.setHorizontalHeaderLabels(["Usuario","Nombre","Rol","Estado"]);table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(table)
        def refresh():
            rows=self.auth.users();table.setRowCount(len(rows));table._rows=rows
            for i,row in enumerate(rows):
                for j,value in enumerate([row["username"],row["display_name"],row["role"],"Activo" if row["active"] else "Desactivado"]):table.setItem(i,j,QTableWidgetItem(str(value)))
        def selected():
            i=table.currentRow()
            return table._rows[i] if 0<=i<len(getattr(table,"_rows",[])) else None
        def create():
            dialog=DesktopUserDialog(parent=self)
            if dialog.exec()==QDialog.DialogCode.Accepted:
                try:
                    self.auth.save_user(dialog.username.text(),dialog.name.text(),dialog.role.currentText(),dialog.password.text(),dialog.active.isChecked());refresh()
                except AuthError as error:QMessageBox.warning(self,"Usuario",str(error))
        def update():
            row=selected()
            if not row:return
            dialog=DesktopUserDialog(row,self)
            if dialog.exec()==QDialog.DialogCode.Accepted:
                try:
                    self.auth.save_user(dialog.username.text(),dialog.name.text(),dialog.role.currentText(),dialog.password.text(),dialog.active.isChecked(),str(row["id"]));refresh()
                except AuthError as error:QMessageBox.warning(self,"Usuario",str(error))
        def change_active():
            row=selected()
            if not row:return
            if row["id"]==self.current_user["id"]:
                QMessageBox.warning(self,"Usuarios","No puedes desactivar tu propia sesión.");return
            self.auth.save_user(row["username"],row["display_name"],row["role"],"",not bool(row["active"]),str(row["id"]));refresh()
        add.clicked.connect(create);edit.clicked.connect(update);toggle.clicked.connect(change_active);refresh();w.refresh=refresh;return w
    def quotations_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24);root.addLayout(self.header("Cotizaciones","Presupuestos de reparación, productos y servicios"))
        bar=QHBoxLayout();add=QPushButton("+ Nueva cotización");add.setObjectName("primary");add.setEnabled(self.auth.can(self.current_user,"quotations.manage"));preview=QPushButton("Ver / imprimir");bar.addWidget(add);bar.addWidget(preview);bar.addStretch(1);root.addLayout(bar)
        table=QTableWidget(0,8);table.setHorizontalHeaderLabels(["Folio","Cliente","Estado","Subtotal","Descuento","Total","Vigencia","Fecha"]);table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(table)
        def refresh():
            rows=self.service.list_rows("quotations")
            with self.database.connect() as db:
                for row in rows:
                    client=db.execute("SELECT name FROM clients WHERE id=?",(row.get("client_id"),)).fetchone() if row.get("client_id") else None;row["client_name"]=client["name"] if client else "Sin cliente"
            table._rows=rows;table.setRowCount(len(rows))
            for i,row in enumerate(rows):
                for j,key in enumerate(["folio","client_name","status","subtotal","discount","total","valid_until","created_at"]):table.setItem(i,j,QTableWidgetItem(str(row.get(key,""))))
        def create():
            dialog=QuoteDialog(self.service,self)
            if dialog.exec()==QDialog.DialogCode.Accepted:
                try:dialog.data();refresh()
                except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as error:QMessageBox.warning(self,"Cotización",str(error))
        def show_quote():
            i=table.currentRow()
            if i<0:return
            row=table._rows[i];data=self.service.quotation_details(row["id"]);q=data["quote"]
            lines="\\n".join(f'{x["description"]} · {x["quantity"]:g} × $ {x["unit_price"]:.2f} = $ {x["line_total"]:.2f}' for x in data["items"])
            self.print_record({"Folio":q["folio"],"Cliente":q.get("client_name") or "Sin cliente","Vigencia":q["valid_until"],"Conceptos":lines,"Subtotal":q["subtotal"],"Descuento":q["discount"],"Total":q["total"],"Notas":q["notes"]},"Cotización")
        add.clicked.connect(create);preview.clicked.connect(show_quote);refresh();w.refresh=refresh;return w
    def reports_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24);root.addLayout(self.header("Reportes","Indicadores y exportación de datos operativos"))
        bar=QHBoxLayout();kind=QComboBox();kind.addItems(["Ventas","Compras","Órdenes","Inventario bajo","Clientes"]);export=QPushButton("Exportar CSV");bar.addWidget(kind);bar.addWidget(export);root.addLayout(bar)
        table=QTableWidget();table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(table)
        def refresh():
            rows=self.service.report(kind.currentText());cols=list(rows[0].keys()) if rows else []
            table.setColumnCount(len(cols));table.setHorizontalHeaderLabels(cols);table.setRowCount(len(rows))
            for i,r in enumerate(rows):
                for j,k in enumerate(cols):table.setItem(i,j,QTableWidgetItem(str(r.get(k,""))))
            table._rows=rows
        def save():
            rows=getattr(table,"_rows",[])
            if not rows:return
            path,_=QFileDialog.getSaveFileName(self,"Exportar reporte","reporte_eshokfix.csv","CSV (*.csv)")
            if path:
                with open(path,"w",newline="",encoding="utf-8-sig") as f:
                    writer=csv.DictWriter(f,fieldnames=list(rows[0].keys()));writer.writeheader();writer.writerows(rows)
        kind.currentIndexChanged.connect(refresh);export.clicked.connect(save);refresh();w.refresh=refresh;return w
    def sync_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24);root.addLayout(self.header("Licencia y sincronización","Conexión empresarial con App Manager y Lectura eShok"))
        status=QLabel("La sincronización se ejecuta bajo demanda. Los cambios locales permanecen en cola cuando no hay conexión.");status.setWordWrap(True);button=QPushButton("Sincronizar ahora");button.setObjectName("primary");root.addWidget(status);root.addWidget(button,alignment=Qt.AlignmentFlag.AlignLeft)
        def run():
            button.setEnabled(False);status.setText("Sincronizando…");QApplication.processEvents()
            try:
                result=LecturaSyncService(self.database,self.license_manager).sync_now()
                status.setText(f'Enviadas: {result["pushed"]} · Recibidas: {result["pulled"]} · Conflictos: {result["conflicts"]} · Errores: {result["failed"]}')
            except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as e:status.setText("No se pudo sincronizar: "+str(e))
            finally:button.setEnabled(True)
        button.clicked.connect(run);return w
    def closeEvent(self,event):
        try:self.auth.logout()
        finally:self.license_manager.close()
        event.accept()
    def close_cut(self,refresh):
        counted,ok=QInputDialog.getDouble(self,"Corte de caja","Efectivo contado:",0,0,99999999,2)
        if not ok:return
        note,ok=QInputDialog.getText(self,"Corte de caja","Observaciones:")
        if not ok:return
        try:
            self.service.close_cash_cut(counted,note)
            refresh()
            QMessageBox.information(self,"Corte guardado","El corte quedó registrado.")
        except (ValueError, RuntimeError, KeyError, TypeError, OSError, sqlite3.Error) as error:
            QMessageBox.warning(self,"Corte de caja",str(error))
    def alerts_page(self):
        w=QWidget();root=QVBoxLayout(w);root.setContentsMargins(28,24,28,24)
        root.addLayout(self.header("Alertas operativas","Incidencias calculadas en vivo desde inventario, órdenes y compras"))
        refresh_button=QPushButton("Actualizar");root.addWidget(refresh_button,alignment=Qt.AlignmentFlag.AlignRight)
        table=QTableWidget(0,4);table.setHorizontalHeaderLabels(["Prioridad","Tipo","Registro","Detalle"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);root.addWidget(table,1)
        def refresh():
            alerts=[]
            with self.database.connect() as db:
                for row in db.execute("SELECT name,stock,min_stock FROM inventory_items WHERE deleted_at IS NULL AND COALESCE(active,1)=1 AND stock<=min_stock ORDER BY name"):
                    alerts.append(("ALTA","Stock bajo",row["name"],f'Existencia {row["stock"]:g} · Mínimo {row["min_stock"]:g}'))
                for row in db.execute("SELECT folio,status,estimated_delivery_at FROM service_orders WHERE deleted_at IS NULL AND status NOT IN ('ENTREGADO','CANCELADO') AND estimated_delivery_at IS NOT NULL AND datetime(estimated_delivery_at)<datetime('now','localtime') ORDER BY estimated_delivery_at"):
                    alerts.append(("MEDIA","Orden atrasada",row["folio"],f'{row["status"]} · Entrega estimada {row["estimated_delivery_at"]}'))
                for row in db.execute("SELECT folio,total,amount_paid FROM purchases WHERE COALESCE(amount_paid,0)<total ORDER BY created_at DESC"):
                    balance=float(row["total"] or 0)-float(row["amount_paid"] or 0)
                    if balance>0.009:alerts.append(("MEDIA","Saldo de compra",row["folio"],f'Saldo pendiente $ {balance:,.2f}'))
            table.setRowCount(len(alerts));table._rows=alerts
            for i,row in enumerate(alerts):
                for j,value in enumerate(row):table.setItem(i,j,QTableWidgetItem(str(value)))
        refresh_button.clicked.connect(refresh);refresh();w.refresh=refresh;return w

    def print_record(self,row,title):
        if not row:return
        printer=QPrinter(QPrinter.PrinterMode.HighResolution);dialog=QPrintDialog(printer,self)
        if dialog.exec()!=QDialog.DialogCode.Accepted:return
        doc=QTextDocument();document_html="<h1>eShokFix</h1><h2>"+html.escape(str(title))+"</h2><table border='1' cellspacing='0' cellpadding='6'>"
        for key,value in row.items():
            document_html+=f"<tr><th>{html.escape(str(key))}</th><td>{html.escape(str(value))}</td></tr>"
        doc.setHtml(document_html+"</table>");doc.print(printer)


def main() -> int:
    app=QApplication(sys.argv);app.setApplicationName("eShokFix");app.setOrganizationName("eShokTech");app.setFont(QFont("Segoe UI",10))
    window=DesktopMainWindow();window.show();return app.exec()
