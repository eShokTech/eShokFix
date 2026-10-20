from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel,
    QFrame, QLineEdit, QScrollArea, QVBoxLayout, QWidget,
)

from app.services.permission_service import (
    PERMISSION_GROUPS, default_permissions_for_role, get_user_permissions,
)
from app.services.user_management_service import (
    VALID_ROLES, create_user, list_users, update_user,
)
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


class UserEditorDialog(GlassDialog):
    def __init__(self, user=None, parent=None):
        super().__init__(parent, "Usuario y permisos")
        self.user = user
        self.setWindowTitle("Editar usuario" if user else "Crear usuario")
        self.setMinimumSize(720, 650)
        self.resize(820, 760)
        self.permission_checks = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(12)

        title = QLabel("Usuario y permisos")
        title.setStyleSheet("color:#292631;font-size:23px;font-weight:800;")
        root.addWidget(title)
        subtitle = QLabel(
            "Marca únicamente las acciones que esta cuenta podrá realizar. "
            "El rol sirve como punto de partida y puedes personalizar los permisos."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#898391;font-size:12px;")
        root.addWidget(subtitle)

        form_card = GlassCard(radius=18, shadow=False, tint="soft")
        form = QFormLayout(form_card)
        form.setContentsMargins(16, 14, 16, 14)
        form.setSpacing(10)

        self.username = QLineEdit()
        self.username.setPlaceholderText("Ej. tecnico01")
        self.username.setText(user["username"] if user else "")
        self.username.setReadOnly(bool(user))
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setPlaceholderText(
            "Dejar vacío para conservar la contraseña" if user else "Mínimo 6 caracteres"
        )
        self.role = QComboBox()
        for role in VALID_ROLES:
            self.role.addItem(ROLE_LABELS[role], role)
        if user:
            self.role.setCurrentIndex(max(0, self.role.findData(user["role"])))
        self.active = QCheckBox("Usuario activo: puede iniciar sesión")
        self.active.setChecked(user["active"] if user else True)
        form.addRow("Nombre de usuario", self.username)
        form.addRow("Contraseña" if not user else "Nueva contraseña (opcional)", self.password)
        form.addRow("Rol", self.role)
        form.addRow("", self.active)
        root.addWidget(form_card)

        perm_header = QHBoxLayout()
        perm_title = QLabel("PERMISOS INDIVIDUALES")
        perm_title.setStyleSheet("color:#5f5869;font-size:12px;font-weight:800;letter-spacing:1px;")
        perm_header.addWidget(perm_title)
        perm_header.addStretch(1)
        self.all_button = GlassButton("Marcar todos", variant=GlassButton.GHOST)
        self.none_button = GlassButton("Desmarcar todos", variant=GlassButton.GHOST)
        self.all_button.clicked.connect(lambda: self._set_all(True))
        self.none_button.clicked.connect(lambda: self._set_all(False))
        perm_header.addWidget(self.all_button)
        perm_header.addWidget(self.none_button)
        root.addLayout(perm_header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        groups = QVBoxLayout(body)
        groups.setContentsMargins(2, 2, 8, 8)
        groups.setSpacing(10)

        role_defaults = (
            get_user_permissions(user["id"]) if user
            else default_permissions_for_role(self.role.currentData())
        )
        if user and user["role"] == "ADMIN":
            role_defaults = default_permissions_for_role("ADMIN")
        self._initial_permissions = set(role_defaults)
        for group_name, entries in PERMISSION_GROUPS.items():
            card = GlassCard(radius=15, shadow=False, tint="clear")
            layout = QVBoxLayout(card)
            layout.setContentsMargins(14, 10, 14, 10)
            label = QLabel(group_name)
            label.setStyleSheet("color:#44384f;font-size:13px;font-weight:800;")
            layout.addWidget(label)
            grid = QGridLayout()
            grid.setHorizontalSpacing(18)
            grid.setVerticalSpacing(4)
            for index, (key, caption) in enumerate(entries):
                check = QCheckBox(caption)
                check.setChecked(key in role_defaults)
                check.setStyleSheet("QCheckBox{color:#554d60;spacing:8px;padding:4px;}")
                self.permission_checks[key] = check
                grid.addWidget(check, index // 2, index % 2)
            layout.addLayout(grid)
            groups.addWidget(card)
        groups.addStretch(1)
        scroll.setWidget(body)
        root.addWidget(scroll, 1)

        self.role.currentIndexChanged.connect(self._role_changed)
        self._role_changed()

        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = GlassButton("Cancelar", variant=GlassButton.GHOST)
        save = GlassButton("Guardar usuario", variant=GlassButton.PRIMARY)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self._save)
        footer.addWidget(cancel)
        footer.addWidget(save)
        root.addLayout(footer)

    def _role_changed(self, *_):
        # Role presets are a starting point. ADMIN is always full-access and
        # cannot accidentally be saved with a partial permission set.
        role = self.role.currentData()
        if self.user and role == self.user["role"]:
            defaults = set(self._initial_permissions)
        else:
            defaults = default_permissions_for_role(role)
        for key, check in self.permission_checks.items():
            check.setChecked(key in defaults)
            check.setEnabled(role != "ADMIN")
        self.all_button.setEnabled(role != "ADMIN")
        self.none_button.setEnabled(role != "ADMIN")

    def _set_all(self, checked):
        if self.role.currentData() == "ADMIN":
            return
        for check in self.permission_checks.values():
            check.setChecked(checked)

    def _save(self):
        username = self.username.text().strip()
        password = self.password.text()
        role = self.role.currentData()
        permissions = {
            key for key, check in self.permission_checks.items() if check.isChecked()
        }
        if not permissions:
            GlassMessageBox.warning(
                self, "Faltan permisos",
                "Asigna al menos un permiso para que el usuario pueda utilizar eShokFix.",
            )
            return
        try:
            if self.user:
                update_user(
                    self.user["id"], role, permissions, self.active.isChecked(), password
                )
            else:
                create_user(username, password, role, permissions)
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar", str(exc))
            return
        self.accept()


class UserManagementView(QWidget):
    back_requested = Signal()

    def __init__(self, parent=None, current_user=None):
        super().__init__(parent)
        self.current_user = current_user or {}
        self.setObjectName("userManagementView")
        self._build_ui()
        self.load()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(12)

        header = QHBoxLayout()
        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)
        header.addWidget(back)
        title_box = QVBoxLayout()
        title = QLabel("Usuarios y permisos")
        title.setStyleSheet("color:#292631;font-size:26px;font-weight:800;")
        subtitle = QLabel(
            "Crea cuentas y decide qué módulos y acciones puede utilizar cada persona."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#898391;font-size:12px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)
        add = GlassButton("+ Crear usuario", variant=GlassButton.PRIMARY)
        add.clicked.connect(self.create_user)
        header.addWidget(add)
        root.addLayout(header)

        note = QLabel(
            "Solo un administrador puede entrar aquí. Los permisos se verifican al intentar abrir cada módulo."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color:#776b84;font-size:11px;padding:8px;")
        root.addWidget(note)

        self.list_layout = QVBoxLayout()
        self.list_layout.setSpacing(8)
        card = GlassCard(radius=22, shadow=True, tint="soft")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 16, 18, 16)
        card_layout.addLayout(self.list_layout)
        root.addWidget(card, 1)

    def load(self):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        users = list_users()
        if not users:
            label = QLabel("Todavía no hay usuarios registrados.")
            self.list_layout.addWidget(label)
            return

        for user in users:
            row = GlassCard(radius=14, shadow=False, tint="clear")
            layout = QHBoxLayout(row)
            layout.setContentsMargins(14, 10, 14, 10)
            info = QVBoxLayout()
            name = QLabel(user["username"])
            name.setStyleSheet("color:#403849;font-size:14px;font-weight:800;")
            status = "Activo" if user["active"] else "Desactivado"
            detail = QLabel(f'{ROLE_LABELS.get(user["role"], user["role"])} · {status}')
            detail.setStyleSheet("color:#82778f;font-size:11px;")
            info.addWidget(name)
            info.addWidget(detail)
            layout.addLayout(info, 1)
            edit = GlassButton("Editar permisos", variant=GlassButton.SECONDARY)
            edit.clicked.connect(lambda checked=False, u=user: self.edit_user(u))
            layout.addWidget(edit)
            self.list_layout.addWidget(row)

    def create_user(self):
        dialog = UserEditorDialog(parent=self)
        if dialog.exec() == UserEditorDialog.DialogCode.Accepted:
            self.load()

    def edit_user(self, user):
        dialog = UserEditorDialog(user=user, parent=self)
        if dialog.exec() == UserEditorDialog.DialogCode.Accepted:
            self.load()
