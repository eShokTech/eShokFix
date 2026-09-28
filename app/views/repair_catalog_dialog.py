from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QSpinBox, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from app.models.repair_type import RepairType, RepairTypeVariant
from app.services.repair_type_service import (
    deactivate_repair_type, get_repair_type, get_repair_types,
    save_repair_type, save_repair_variant,
)
from app.ui.components.glass_message_box import GlassMessageBox


class RepairTypeDialog(QDialog):
    def __init__(self, repair=None, parent=None):
        super().__init__(parent)
        self.repair = repair
        self.setWindowTitle("Reparación")
        self.setMinimumWidth(430)
        form = QFormLayout(self)
        self.name = QLineEdit(repair.name if repair else "")
        self.code = QLineEdit(repair.code if repair else "")
        self.days = QSpinBox(); self.days.setRange(0, 3650); self.days.setValue(repair.warranty_days if repair else 0)
        self.applies = QCheckBox("Aplica garantía")
        self.applies.setChecked(repair.applies_warranty if repair else True)
        self.variants = QCheckBox("Tiene variantes")
        self.variants.setChecked(repair.has_variants if repair else False)
        self.active = QCheckBox("Activa")
        self.active.setChecked(repair.active if repair else True)
        self.notes = QLineEdit(repair.notes if repair else "")
        form.addRow("Nombre", self.name); form.addRow("Código", self.code)
        form.addRow("Garantía (días)", self.days); form.addRow("", self.applies)
        form.addRow("", self.variants); form.addRow("", self.active); form.addRow("Notas", self.notes)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)

    def value(self):
        return RepairType(
            id=self.repair.id if self.repair else None,
            code=self.code.text(), name=self.name.text(), has_variants=self.variants.isChecked(),
            warranty_days=self.days.value(), applies_warranty=self.applies.isChecked(),
            active=self.active.isChecked(), notes=self.notes.text(),
        )


class VariantDialog(QDialog):
    def __init__(self, repair_type_id, variant=None, parent=None):
        super().__init__(parent); self.variant=variant
        self.setWindowTitle("Variante de reparación"); self.setMinimumWidth(420)
        form=QFormLayout(self)
        self.name=QLineEdit(variant.name if variant else "")
        self.code=QLineEdit(variant.code if variant else "")
        self.days=QSpinBox(); self.days.setRange(0,3650); self.days.setValue(variant.warranty_days if variant else 0)
        self.applies=QCheckBox("Aplica garantía"); self.applies.setChecked(variant.applies_warranty if variant else True)
        self.active=QCheckBox("Activa"); self.active.setChecked(variant.active if variant else True)
        self.notes=QLineEdit(variant.notes if variant else "")
        for label,w in (("Nombre",self.name),("Código",self.code),("Garantía (días)",self.days),("",self.applies),("",self.active),("Notas",self.notes)): form.addRow(label,w)
        buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); form.addRow(buttons)
        self.repair_type_id=repair_type_id

    def value(self):
        return RepairTypeVariant(id=self.variant.id if self.variant else None, repair_type_id=self.repair_type_id, code=self.code.text(), name=self.name.text(), warranty_days=self.days.value(), applies_warranty=self.applies.isChecked(), active=self.active.isChecked(), notes=self.notes.text())


class RepairCatalogView(QWidget):
    back_requested = Signal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("repairCatalogView")
        self.setMinimumHeight(420)
        root=QVBoxLayout(self)
        root.addWidget(QLabel("Catálogo de reparaciones"))
        root.addWidget(QLabel("Cada reparación define únicamente si tiene garantía y cuántos días. Las variantes permiten casos como Tipo C, V8, pieza completa y pin de carga."))
        self.table=QTableWidget(0,5); self.table.setHorizontalHeaderLabels(["Reparación","Garantía","Días","Variantes","Estado"]); self.table.setSelectionBehavior(QTableWidget.SelectRows); self.table.setEditTriggers(QTableWidget.NoEditTriggers); root.addWidget(self.table)
        buttons=QHBoxLayout()
        for text,slot in (("Nueva",self.add_repair),("Editar",self.edit_repair),("Variantes",self.manage_variants),("Desactivar",self.deactivate)):
            b=QPushButton(text); b.clicked.connect(slot); buttons.addWidget(b)
        buttons.addStretch()
        back=QPushButton("← Regresar")
        back.clicked.connect(self.back_requested.emit)
        buttons.addWidget(back)
        root.addLayout(buttons)
        self.load()

    def load(self):
        self.items=get_repair_types()
        self.table.setRowCount(0)
        for repair in self.items:
            row=self.table.rowCount(); self.table.insertRow(row)
            vals=[repair.name,"Sí" if repair.applies_warranty else "No",str(repair.warranty_days),"Sí" if repair.has_variants else "No","Activa" if repair.active else "Inactiva"]
            for col,val in enumerate(vals): self.table.setItem(row,col,QTableWidgetItem(val))
            self.table.item(row,0).setData(Qt.UserRole,repair.id)
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)

    def selected(self):
        row=self.table.currentRow()
        if row < 0: return None
        rid=self.table.item(row,0).data(Qt.UserRole)
        return get_repair_type(rid)

    def add_repair(self):
        d=RepairTypeDialog(parent=self)
        if d.exec()!=QDialog.Accepted: return
        try: save_repair_type(d.value()); self.load()
        except Exception as exc: GlassMessageBox.warning(self,"No se pudo guardar",str(exc))

    def edit_repair(self):
        repair=self.selected()
        if not repair: return
        d=RepairTypeDialog(repair,parent=self)
        if d.exec()!=QDialog.Accepted: return
        try: save_repair_type(d.value()); self.load()
        except Exception as exc: GlassMessageBox.warning(self,"No se pudo guardar",str(exc))

    def deactivate(self):
        repair=self.selected()
        if not repair: return
        if not GlassMessageBox.question(self,"Desactivar reparación",f"¿Desactivar {repair.name}?\nLos registros históricos no se eliminan.",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)==QMessageBox.Yes: return
        try: deactivate_repair_type(repair.id); self.load()
        except Exception as exc: GlassMessageBox.warning(self,"No se pudo desactivar",str(exc))

    def manage_variants(self):
        repair=self.selected()
        if not repair: return
        if not repair.has_variants:
            GlassMessageBox.information(self,"Sin variantes","Esta reparación no está configurada para usar variantes.")
            return
        dialog=VariantManagerDialog(repair,self); dialog.exec(); self.load()


class VariantManagerDialog(QDialog):
    def __init__(self, repair, parent=None):
        super().__init__(parent); self.repair=repair; self.setWindowTitle(f"Variantes · {repair.name}"); self.resize(650,420)
        root=QVBoxLayout(self); self.list=QListWidget(); root.addWidget(self.list)
        row=QHBoxLayout()
        for text,slot in (("Nueva",self.add),("Editar",self.edit),("Cerrar",self.accept)): b=QPushButton(text); b.clicked.connect(slot); row.addWidget(b)
        root.addLayout(row); self.load()
    def load(self):
        self.list.clear(); self.repair=get_repair_type(self.repair.id)
        for v in self.repair.variants:
            item=QListWidgetItem(f"{v.name} · {'Sí' if v.applies_warranty else 'No'} · {v.warranty_days} días · {'Activa' if v.active else 'Inactiva'}"); item.setData(Qt.UserRole,v.id); self.list.addItem(item)
    def selected(self):
        item=self.list.currentItem()
        if not item:return None
        vid=item.data(Qt.UserRole); return next((v for v in self.repair.variants if v.id==vid),None)
    def add(self):
        d=VariantDialog(self.repair.id,parent=self)
        if d.exec()==QDialog.Accepted:
            try: save_repair_variant(d.value()); self.load()
            except Exception as exc: GlassMessageBox.warning(self,"No se pudo guardar",str(exc))
    def edit(self):
        v=self.selected()
        if not v:return
        d=VariantDialog(self.repair.id,v,parent=self)
        if d.exec()==QDialog.Accepted:
            try: save_repair_variant(d.value()); self.load()
            except Exception as exc: GlassMessageBox.warning(self,"No se pudo guardar",str(exc))
