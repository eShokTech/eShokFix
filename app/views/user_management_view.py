from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel,
    QFrame, QLineEdit, QListWidget, QListWidgetItem, QScrollArea, QSplitter,
    QVBoxLayout, QWidget,
)

from app.services.permission_service import (
    PERMISSION_GROUPS, get_user_permissions, has_permission,
    has_saved_user_permissions, replace_user_permissions,
)
from app.services.user_management_service import (
    create_user as create_user_record, list_users, update_user,
)
from app.services.role_service import create_role, get_role_permissions, list_roles, update_role
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


ROLE_LABELS = {
    "ADMIN": "Administrador",
    "CAJERO": "Cajero",
    "TECNICO": "Técnico",
    "USER": "Personal personalizado",
}


class UserManagementView(QWidget):
    """Full-window user list and inline permission editor. No secondary dialogs."""

    back_requested = Signal()

    def __init__(self, parent=None, current_user=None):
        super().__init__(parent)
        self.current_user = current_user or {}
        self.users = []
        self.role_records = list_roles()
        self.current_record = None
        self.permission_checks = {}
        self._permission_editing = False
        self._data_dirty = False
        self._loading = False
        self._build_ui()
        self.load()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 18)
        root.setSpacing(12)

        header = QHBoxLayout()
        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(115)
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)

        title_box = QVBoxLayout()
        title = QLabel("Usuarios y permisos")
        title.setStyleSheet("color:#292631;font-size:24px;font-weight:800;")
        subtitle = QLabel("Selecciona una cuenta y usa «Editar permisos» para ajustar sus acciones sin afectar a otros usuarios.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#898391;font-size:12px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        self.roles_button = GlassButton("Crear / editar roles", variant=GlassButton.SECONDARY)
        self.roles_button.clicked.connect(self.manage_roles)
        self.roles_button.setEnabled(self._is_admin())
        header.addWidget(self.roles_button)
        self.new_button = GlassButton("+ Nuevo usuario", variant=GlassButton.PRIMARY)
        self.new_button.clicked.connect(self.new_user)
        header.addWidget(self.new_button)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(7)

        users_card = GlassCard(radius=20, shadow=True, tint="soft")
        users_layout = QVBoxLayout(users_card)
        users_layout.setContentsMargins(12, 14, 12, 12)
        users_layout.setSpacing(8)
        list_title = QLabel("USUARIOS")
        list_title.setStyleSheet("color:#5f5869;font-size:11px;font-weight:900;letter-spacing:1px;")
        users_layout.addWidget(list_title)
        self.user_list = QListWidget()
        self.user_list.setMinimumWidth(175)
        self.user_list.setStyleSheet("""
            QListWidget { background:rgba(255,255,255,150); border:1px solid #E6DDEC;
                border-radius:12px; padding:5px; outline:0; }
            QListWidget::item { color:#51465F; padding:11px 9px; border-radius:8px; }
            QListWidget::item:selected { background:#E9DDF6; color:#51377A; font-weight:800; }
            QListWidget::item:hover { background:#F4EFF9; }
        """)
        self.user_list.currentItemChanged.connect(self._selected_user_changed)
        users_layout.addWidget(self.user_list, 1)
        splitter.addWidget(users_card)

        details_card = GlassCard(radius=20, shadow=True, tint="soft")
        details = QVBoxLayout(details_card)
        details.setContentsMargins(16, 16, 16, 14)
        details.setSpacing(10)
        details_title = QLabel("DATOS DE LA CUENTA")
        details_title.setStyleSheet("color:#5f5869;font-size:11px;font-weight:900;letter-spacing:1px;")
        details.addWidget(details_title)

        form = QFormLayout()
        form.setHorizontalSpacing(10)
        form.setVerticalSpacing(10)
        self.username = QLineEdit()
        self.username.setPlaceholderText("Ej. cajero01")
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText("Mínimo 6 caracteres para usuario nuevo")
        self.role = QComboBox()
        self._populate_role_combo()
        self.active = QCheckBox("Cuenta activa")
        self.active.setChecked(True)
        form.addRow("Usuario", self.username)
        form.addRow("Contraseña", self.password)
        form.addRow("Rol", self.role)
        form.addRow("", self.active)
        details.addLayout(form)

        pass_hint = QLabel("La contraseña actual nunca se muestra. En una cuenta existente, deja el campo vacío para conservarla.")
        pass_hint.setWordWrap(True)
        pass_hint.setStyleSheet("color:#898391;font-size:11px;")
        details.addWidget(pass_hint)
        details.addStretch(1)
        splitter.addWidget(details_card)

        permissions_card = GlassCard(radius=20, shadow=True, tint="soft")
        permissions = QVBoxLayout(permissions_card)
        permissions.setContentsMargins(16, 14, 14, 12)
        permissions.setSpacing(9)
        permission_header = QHBoxLayout()
        permission_title = QLabel("ACCIONES PERMITIDAS")
        permission_title.setStyleSheet("color:#5f5869;font-size:11px;font-weight:900;letter-spacing:1px;")
        permission_header.addWidget(permission_title)
        permission_header.addStretch(1)
        self.edit_permissions_button = GlassButton("Editar permisos", variant=GlassButton.SECONDARY)
        self.edit_permissions_button.clicked.connect(self.edit_permissions)
        permission_header.addWidget(self.edit_permissions_button)
        self.all_button = GlassButton("Marcar todos", variant=GlassButton.GHOST)
        self.none_button = GlassButton("Desmarcar todos", variant=GlassButton.GHOST)
        self.all_button.clicked.connect(lambda: self._set_all(True))
        self.none_button.clicked.connect(lambda: self._set_all(False))
        permission_header.addWidget(self.all_button)
        permission_header.addWidget(self.none_button)
        permissions.addLayout(permission_header)

        self.permission_scroll = QScrollArea()
        self.permission_scroll.setWidgetResizable(True)
        self.permission_scroll.setFrameShape(QFrame.Shape.NoFrame)
        permission_body = QWidget()
        self.permission_layout = QVBoxLayout(permission_body)
        self.permission_layout.setContentsMargins(2, 2, 8, 8)
        self.permission_layout.setSpacing(8)
        for group_name, entries in PERMISSION_GROUPS.items():
            card = GlassCard(radius=14, shadow=False, tint="clear")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 9, 12, 9)
            group_label = QLabel(group_name)
            group_label.setStyleSheet("color:#44384f;font-size:13px;font-weight:800;")
            card_layout.addWidget(group_label)
            grid = QGridLayout()
            grid.setHorizontalSpacing(14)
            grid.setVerticalSpacing(2)
            for index, (key, caption) in enumerate(entries):
                check = QCheckBox(caption)
                check.setStyleSheet("QCheckBox{color:#554d60;spacing:7px;padding:4px;font-size:12px;}")
                self.permission_checks[key] = check
                grid.addWidget(check, index // 2, index % 2)
            card_layout.addLayout(grid)
            self.permission_layout.addWidget(card)
        self.permission_layout.addStretch(1)
        self.permission_scroll.setWidget(permission_body)
        permissions.addWidget(self.permission_scroll, 1)
        self.permission_hint = QLabel("Los permisos se editan por usuario. Los cambios no modifican a otras cuentas ni la plantilla del rol.")
        self.permission_hint.setWordWrap(True)
        self.permission_hint.setStyleSheet("color:#82778f;font-size:11px;")
        permissions.addWidget(self.permission_hint)
        splitter.addWidget(permissions_card)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        splitter.setStretchFactor(2, 4)
        splitter.setSizes([230, 320, 700])
        root.addWidget(splitter, 1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        self.save_button = GlassButton("Guardar cambios", variant=GlassButton.PRIMARY)
        self.save_button.clicked.connect(self._save_changes)
        self.save_button.setEnabled(False)
        footer.addWidget(self.save_button)
        self.username.textChanged.connect(self._mark_data_dirty)
        self.password.textChanged.connect(self._mark_data_dirty)
        self.role.currentIndexChanged.connect(self._mark_data_dirty)
        self.active.toggled.connect(self._mark_data_dirty)
        root.addLayout(footer)

        self.role.currentIndexChanged.connect(self._role_changed)
        self._set_editor_enabled(False)
    def _is_admin(self):
        return str((self.current_user or {}).get("role") or "").upper() == "ADMIN"

    def _populate_role_combo(self, selected_key=None):
        self.role.blockSignals(True)
        self.role.clear()
        self.role_records = list_roles()
        for record in self.role_records:
            self.role.addItem(record["name"], record["role_key"])
        target = selected_key or "USER"
        index = self.role.findData(target)
        self.role.setCurrentIndex(index if index >= 0 else 0)
        self.role.blockSignals(False)

    def _role_name(self, role_key):
        return next((r["name"] for r in self.role_records if r["role_key"] == role_key), ROLE_LABELS.get(role_key, role_key))

    def manage_roles(self):
        if not self._is_admin():
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para administrar roles.")
            return

        dialog = RoleManagerDialog(self)
        dialog.exec()
        selected = self.role.currentData() or "USER"
        self._populate_role_combo(selected)
        if self.current_record:
            self._populate_editor(self.current_record)
        else:
            self._role_changed()

    def load(self, select_user_id=None):
        self._loading = True
        self.users = list_users()
        self.user_list.clear()
        for user in self.users:
            role_label = self._role_name(user["role"])
            status = "Activo" if user["active"] else "Inactivo"
            item = QListWidgetItem(f'{user["username"]}\n{role_label} · {status}')
            item.setData(Qt.ItemDataRole.UserRole, user["id"])
            self.user_list.addItem(item)
        self._loading = False

        target_id = select_user_id
        if target_id is None and self.current_record:
            target_id = self.current_record["id"]
        if target_id is not None:
            for i in range(self.user_list.count()):
                if self.user_list.item(i).data(Qt.ItemDataRole.UserRole) == target_id:
                    self.user_list.setCurrentRow(i)
                    return
        if self.user_list.count():
            self.user_list.setCurrentRow(0)
        else:
            self.new_user()

    def _selected_user_changed(self, current, _previous):
        if self._loading or current is None:
            return
        user_id = current.data(Qt.ItemDataRole.UserRole)
        user = next((u for u in self.users if u["id"] == user_id), None)
        if user:
            self._populate_editor(user)

    def _populate_editor(self, user):
        self._loading = True
        self.current_record = user
        self.username.setText(user["username"])
        self.username.setReadOnly(True)
        self.password.clear()
        self.password.setPlaceholderText("Vacío = conservar contraseña actual")
        self.role.setCurrentIndex(max(0, self.role.findData(user["role"])))
        self.active.setChecked(user["active"])
        has_individual_permissions = has_saved_user_permissions(user["id"])
        permissions = (
            get_user_permissions(user["id"]) if has_individual_permissions
            else get_role_permissions(user["role"])
        )
        for key, check in self.permission_checks.items():
            check.setChecked(key in permissions)
        self._loading = False
        self._data_dirty = False
        self._apply_role_lock()
        self._set_editor_enabled(True)
        self._set_permission_editing(False)
    def new_user(self):
        self._loading = True
        self.user_list.clearSelection()
        self.user_list.setCurrentRow(-1)
        self.current_record = None
        self.username.clear()
        self.username.setReadOnly(False)
        self.password.clear()
        self.password.setPlaceholderText("Mínimo 6 caracteres")
        self.role.setCurrentIndex(max(0, self.role.findData("USER")))
        self.active.setChecked(True)
        for check in self.permission_checks.values():
            check.setChecked(False)
        self._loading = False
        self._data_dirty = True
        self._apply_role_lock()
        self._set_editor_enabled(True)
        self._set_permission_editing(True)
        self.username.setFocus()
    def _role_changed(self, *_):
        if self._loading:
            return
        role = self.role.currentData()
        # Una cuenta con permisos individuales conserva su selección aunque cambie de rol.
        # Para usuarios nuevos o aún no personalizados, el rol solo sirve como punto de partida.
        has_individual = bool(
            self.current_record
            and has_saved_user_permissions(self.current_record["id"])
        )
        if not has_individual:
            if role == "USER":
                if self.current_record is None or self.current_record["role"] != "USER":
                    for check in self.permission_checks.values():
                        check.setChecked(False)
            else:
                permissions = get_role_permissions(role)
                for key, check in self.permission_checks.items():
                    check.setChecked(key in permissions)
        self._apply_role_lock()
    def _apply_role_lock(self):
        role = self.role.currentData()
        is_admin = role == "ADMIN"
        if is_admin:
            for check in self.permission_checks.values():
                check.setChecked(True)
        self._set_permission_editing(self._permission_editing and not is_admin)
    def _set_permission_editing(self, enabled):
        self._permission_editing = bool(enabled)
        has_selected_user = self.current_record is not None
        is_admin_account = bool(self.current_record and self.current_record.get("role") == "ADMIN")
        can_edit = (
            self._permission_editing
            and has_permission(self.current_user, "users.manage")
            and not is_admin_account
            and self.role.currentData() != "ADMIN"
        )
        can_edit_new = (
            self.current_record is None
            and self._permission_editing
            and self.role.currentData() != "ADMIN"
            and has_permission(self.current_user, "users.manage")
        )
        for check in self.permission_checks.values():
            check.setEnabled(can_edit or can_edit_new)
        self.all_button.setEnabled(can_edit or can_edit_new)
        self.none_button.setEnabled(can_edit or can_edit_new)
        self.edit_permissions_button.setEnabled(
            has_selected_user
            and not is_admin_account
            and has_permission(self.current_user, "users.manage")
        )
        # Guardar permisos solo se habilita durante una edición explícita.
        if self._permission_editing and has_selected_user and can_edit:
            self.save_button.setText("Guardar permisos")
            self.save_button.setEnabled(True)
        elif self._data_dirty:
            self.save_button.setText("Guardar cambios")
            self.save_button.setEnabled(True)
        else:
            self.save_button.setText("Guardar cambios")
            self.save_button.setEnabled(False)
        if not self._permission_editing:
            self.permission_hint.setText("Pulsa «Editar permisos» para cambiar únicamente las acciones de esta cuenta.")
        else:
            self.permission_hint.setText("Modo de edición activo: el botón «Guardar permisos» guardará solo las acciones de esta cuenta.")
    def _set_all(self, checked):
        if not self._permission_editing or self.role.currentData() == "ADMIN":
            return
        for check in self.permission_checks.values():
            if check.isEnabled():
                check.setChecked(checked)
    def _set_editor_enabled(self, enabled):
        for widget in (self.username, self.password, self.role, self.active):
            widget.setEnabled(enabled)
        self._set_permission_editing(self._permission_editing)

    def _mark_data_dirty(self, *_):
        if self._loading:
            return
        self._data_dirty = True
        if not self._permission_editing:
            self.save_button.setText("Guardar cambios")
            self.save_button.setEnabled(True)

    def _save_changes(self):
        if self._permission_editing and self.current_record is not None:
            self.save_permissions()
        else:
            self.save_user()

    def save_user(self):
        if not self._is_admin():
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para administrar usuarios.")
            return

        username = self.username.text().strip()
        password = self.password.text()
        role = self.role.currentData()
        permissions = {
            key for key, check in self.permission_checks.items() if check.isChecked()
        }
        try:
            if self.current_record:
                saved = update_user(
                    self.current_record["id"], role, permissions,
                    self.active.isChecked(), password,
                )
            else:
                saved = create_user_record(
                    username, password, role, permissions,
                )
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar", str(exc))
            return
        GlassMessageBox.information(self, "Usuario guardado", "Los datos de la cuenta se guardaron correctamente.")
        self._data_dirty = False
        self.load(select_user_id=saved["id"])

    def edit_permissions(self):
        if not has_permission(self.current_user, "users.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Solo un administrador autorizado puede editar permisos.")
            return
        if not self.current_record:
            return
        if self.current_record.get("role") == "ADMIN":
            GlassMessageBox.warning(self, "Protección de administrador", "Los permisos de la cuenta Administrador no se pueden restringir desde este editor.")
            return
        self._set_permission_editing(True)

    def save_permissions(self):
        if not has_permission(self.current_user, "users.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Solo un administrador autorizado puede guardar permisos.")
            return
        if not self.current_record:
            GlassMessageBox.warning(self, "Selecciona un usuario", "Elige una cuenta de la lista antes de guardar permisos.")
            return
        if self.current_record.get("role") == "ADMIN":
            GlassMessageBox.warning(self, "Protección de administrador", "No se pueden modificar los permisos de la cuenta Administrador.")
            return
        permissions = {key for key, check in self.permission_checks.items() if check.isChecked()}
        try:
            replace_user_permissions(self.current_record["id"], permissions)
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudieron guardar los permisos", str(exc))
            return
        self._set_permission_editing(False)
        self._data_dirty = False
        GlassMessageBox.information(self, "Permisos guardados", f"Los permisos de {self.current_record['username']} se guardaron correctamente. Ninguna otra cuenta fue modificada.")
        self.load(select_user_id=self.current_record["id"])

class RoleManagerDialog(GlassDialog):
    """Editor of reusable role templates; assigned users inherit the saved permissions."""

    def __init__(self, parent=None):
        super().__init__(parent=parent, title="Crear y editar roles")
        self.role_records = []
        self.permission_checks = {}
        self.editing_key = None
        self._loading = False
        self.setMinimumSize(860, 680)
        self.resize(980, 760)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(12)
        heading = QLabel("Roles predefinidos")
        heading.setStyleSheet("color:#292631;font-size:22px;font-weight:800;")
        hint = QLabel("Edita las acciones de cada rol. Los cambios se aplican a todos los usuarios que tengan asignado ese rol.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#82778f;font-size:12px;")
        root.addWidget(heading)
        root.addWidget(hint)

        form = QHBoxLayout()
        self.role_combo = QComboBox()
        self.role_combo.currentIndexChanged.connect(self._select_role)
        self.role_name = QLineEdit()
        self.role_name.setPlaceholderText("Nombre del rol")
        self.new_role_button = GlassButton("+ Nuevo rol", variant=GlassButton.SECONDARY)
        self.new_role_button.clicked.connect(self.new_role)
        form.addWidget(QLabel("Rol"))
        form.addWidget(self.role_combo, 1)
        form.addWidget(QLabel("Nombre"))
        form.addWidget(self.role_name, 1)
        form.addWidget(self.new_role_button)
        root.addLayout(form)

        tools = QHBoxLayout()
        tools.addWidget(QLabel("ACCIONES DEL ROL"))
        tools.addStretch(1)
        all_button = GlassButton("Marcar todos", variant=GlassButton.GHOST)
        none_button = GlassButton("Desmarcar todos", variant=GlassButton.GHOST)
        all_button.clicked.connect(lambda: self._set_all(True))
        none_button.clicked.connect(lambda: self._set_all(False))
        tools.addWidget(all_button)
        tools.addWidget(none_button)
        root.addLayout(tools)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(2, 2, 8, 8)
        body_layout.setSpacing(8)
        for group_name, entries in PERMISSION_GROUPS.items():
            card = GlassCard(radius=14, shadow=False, tint="clear")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(12, 9, 12, 9)
            label = QLabel(group_name)
            label.setStyleSheet("color:#44384f;font-size:13px;font-weight:800;")
            card_layout.addWidget(label)
            grid = QGridLayout()
            grid.setHorizontalSpacing(16)
            grid.setVerticalSpacing(2)
            for index, (key, caption) in enumerate(entries):
                check = QCheckBox(caption)
                check.setStyleSheet("QCheckBox{color:#554d60;spacing:7px;padding:4px;font-size:12px;}")
                self.permission_checks[key] = check
                grid.addWidget(check, index // 2, index % 2)
            card_layout.addLayout(grid)
            body_layout.addWidget(card)
        body_layout.addStretch(1)
        scroll.setWidget(body)
        root.addWidget(scroll, 1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        close_button = GlassButton("Cerrar", variant=GlassButton.GHOST)
        save_button = GlassButton("Guardar rol", variant=GlassButton.PRIMARY)
        close_button.clicked.connect(self.reject)
        save_button.clicked.connect(self.save_role)
        footer.addWidget(close_button)
        footer.addWidget(save_button)
        root.addLayout(footer)
        self.load_roles()

    def load_roles(self, selected_key=None):
        self._loading = True
        self.role_records = [r for r in list_roles() if r["role_key"] not in {"ADMIN", "USER"}]
        self.role_combo.clear()
        for record in self.role_records:
            self.role_combo.addItem(record["name"], record["role_key"])
        self._loading = False
        if selected_key:
            index = self.role_combo.findData(selected_key)
            if index >= 0:
                self.role_combo.setCurrentIndex(index)
                return
        if self.role_combo.count():
            self.role_combo.setCurrentIndex(0)
        else:
            self.new_role()

    def _select_role(self, *_):
        if self._loading:
            return
        key = self.role_combo.currentData()
        record = next((r for r in self.role_records if r["role_key"] == key), None)
        self._loading = True
        self.editing_key = key
        self.role_name.setText(record["name"] if record else "")
        permissions = get_role_permissions(key) if key else set()
        for permission, check in self.permission_checks.items():
            check.setChecked(permission in permissions)
            check.setEnabled(True)
        self.role_name.setEnabled(True)
        self._loading = False

    def new_role(self):
        self._loading = True
        self.editing_key = None
        self.role_combo.setCurrentIndex(-1)
        self.role_name.clear()
        for check in self.permission_checks.values():
            check.setChecked(False)
            check.setEnabled(True)
        self._loading = False
        self.role_name.setFocus()

    def _set_all(self, checked):
        for check in self.permission_checks.values():
            if check.isEnabled():
                check.setChecked(checked)

    def save_role(self):
        name = self.role_name.text().strip()
        permissions = {key for key, check in self.permission_checks.items() if check.isChecked()}
        try:
            saved = update_role(self.editing_key, name, permissions) if self.editing_key else create_role(name, permissions)
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar el rol", str(exc))
            return
        GlassMessageBox.information(self, "Rol guardado", "El rol se guardó correctamente. Los usuarios asignados heredarán estos permisos.")
        self.load_roles(saved["role_key"])
