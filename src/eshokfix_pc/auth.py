from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import keyring

from eshokfix_pc.storage.database import Database

SERVICE = "eShokFix Desktop"
SESSION_KEY = "eshokfix.desktop.session.v1"
ITERATIONS = 120_000
ROLES = {
    "ADMIN": {"*"},
    "MANAGER": {"dashboard.view","clients.view","clients.manage","devices.manage","orders.view","orders.manage","quotations.view","quotations.manage","orders.pay","inventory.view","inventory.manage","sales.view","sales.manage","purchases.view","purchases.manage","cash.view","cash.manage","warranties.view","reports.view","reports.export","settings.view","settings.manage","users.manage"},
    "TECHNICIAN": {"dashboard.view","clients.view","devices.manage","orders.view","orders.manage","quotations.view","inventory.view","warranties.view"},
    "CASHIER": {"dashboard.view","clients.view","orders.view","quotations.view","orders.pay","sales.view","sales.manage","cash.view","cash.manage","reports.view"},
    "VIEWER": {"dashboard.view","clients.view","orders.view","quotations.view","inventory.view","sales.view","purchases.view","cash.view","warranties.view","reports.view"},
}


class AuthError(RuntimeError):
    pass


class DesktopAuthService:
    def __init__(self, database: Database):
        self.database = database

    @staticmethod
    def _derive(password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS, dklen=32)

    @staticmethod
    def _user(row) -> dict:
        data = dict(row)
        try:
            permissions = json.loads(data.get("permissions_json") or "[]")
        except (TypeError, ValueError):
            permissions = []
        data["permissions"] = set(permissions) if permissions else ROLES.get(data["role"].upper(), set())
        return data

    def needs_initial_setup(self) -> bool:
        with self.database.connect() as db:
            return db.execute("SELECT COUNT(*) FROM users WHERE COALESCE(password_hash,'')<>''").fetchone()[0] == 0

    def create_initial_admin(self, username: str, display_name: str, password: str) -> None:
        username, display_name = username.strip(), display_name.strip()
        self._validate(username, display_name, password)
        salt = secrets.token_bytes(16)
        with self.database.connect() as db:
            if db.execute("SELECT COUNT(*) FROM users WHERE COALESCE(password_hash,'')<>''").fetchone()[0]:
                raise AuthError("La configuración inicial ya fue completada.")
            existing = db.execute("SELECT id FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone()
            values = (display_name, "ADMIN", 1, salt.hex(), self._derive(password, salt).hex())
            if existing:
                db.execute("UPDATE users SET display_name=?,role=?,active=?,password_salt=?,password_hash=? WHERE id=?", (*values, existing["id"]))
            else:
                db.execute("INSERT INTO users(id,username,display_name,role,active,created_at,password_salt,password_hash,permissions_json) VALUES(?,?,?,?,?,?,?,?,?)",
                    (str(uuid.uuid4()), username, display_name, "ADMIN", 1, datetime.now(timezone.utc).isoformat(), salt.hex(), values[4], "[]"))

    @staticmethod
    def _validate(username: str, display_name: str, password: str) -> None:
        if len(username) < 3 or not display_name:
            raise AuthError("Captura un usuario de al menos 3 caracteres y el nombre.")
        if len(password) < 8:
            raise AuthError("La contraseña debe tener al menos 8 caracteres.")

    def login(self, username: str, password: str) -> dict:
        with self.database.connect() as db:
            row = db.execute("SELECT * FROM users WHERE username=? COLLATE NOCASE", (username.strip(),)).fetchone()
            if not row:
                self._derive(password, secrets.token_bytes(16))
                raise AuthError("Usuario o contraseña incorrectos.")
            if not row["active"]:
                raise AuthError("La cuenta está desactivada.")
            if row["locked_until"]:
                locked = datetime.fromisoformat(row["locked_until"])
                if locked > datetime.now(timezone.utc):
                    raise AuthError("Cuenta bloqueada temporalmente por intentos fallidos.")
            salt = bytes.fromhex(row["password_salt"] or "")
            actual = self._derive(password, salt)
            expected = bytes.fromhex(row["password_hash"] or "")
            if not hmac.compare_digest(actual, expected):
                attempts = int(row["failed_attempts"] or 0) + 1
                locked = datetime.now(timezone.utc) + timedelta(minutes=15) if attempts >= 5 else None
                db.execute("UPDATE users SET failed_attempts=?,locked_until=? WHERE id=?", (0 if locked else attempts, locked.isoformat() if locked else None, row["id"]))
                raise AuthError("Demasiados intentos. Cuenta bloqueada 15 minutos." if locked else "Usuario o contraseña incorrectos.")
            now = datetime.now(timezone.utc)
            token = secrets.token_urlsafe(48)
            db.execute("UPDATE auth_sessions SET revoked_at=? WHERE user_id=? AND revoked_at IS NULL", (now.isoformat(), row["id"]))
            db.execute("UPDATE users SET failed_attempts=0,locked_until=NULL,last_login_at=? WHERE id=?", (now.isoformat(), row["id"]))
            db.execute("INSERT INTO auth_sessions(id,user_id,token_hash,created_at,last_seen_at,expires_at) VALUES(?,?,?,?,?,?)",
                (str(uuid.uuid4()), row["id"], hashlib.sha256(token.encode()).hexdigest(), now.isoformat(), now.isoformat(), (now+timedelta(hours=12)).isoformat()))
            keyring.set_password(SERVICE, SESSION_KEY, token)
            return self._user(row)

    def restore_session(self) -> dict | None:
        token = keyring.get_password(SERVICE, SESSION_KEY)
        if not token:
            return None
        digest = hashlib.sha256(token.encode()).hexdigest()
        with self.database.connect() as db:
            row = db.execute("""SELECT u.*,s.last_seen_at,s.expires_at FROM auth_sessions s
                JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.revoked_at IS NULL""", (digest,)).fetchone()
            if not row:
                keyring.delete_password(SERVICE, SESSION_KEY)
                return None
            now = datetime.now(timezone.utc)
            expires = datetime.fromisoformat(row["expires_at"])
            last = datetime.fromisoformat(row["last_seen_at"])
            if not row["active"] or expires <= now or now-last > timedelta(minutes=30):
                db.execute("UPDATE auth_sessions SET revoked_at=? WHERE token_hash=?", (now.isoformat(), digest))
                keyring.delete_password(SERVICE, SESSION_KEY)
                return None
            db.execute("UPDATE auth_sessions SET last_seen_at=? WHERE token_hash=?", (now.isoformat(), digest))
            return self._user(row)

    def logout(self) -> None:
        token = keyring.get_password(SERVICE, SESSION_KEY)
        if token:
            with self.database.connect() as db:
                db.execute("UPDATE auth_sessions SET revoked_at=? WHERE token_hash=?", (datetime.now(timezone.utc).isoformat(), hashlib.sha256(token.encode()).hexdigest()))
            keyring.delete_password(SERVICE, SESSION_KEY)

    def save_user(self, username: str, display_name: str, role: str, password: str, active: bool = True, user_id: str | None = None) -> str:
        username, display_name, role = username.strip(), display_name.strip(), role.upper()
        if role not in ROLES:
            raise AuthError("Selecciona un rol válido.")
        if not username or not display_name:
            raise AuthError("Usuario y nombre son obligatorios.")
        with self.database.connect() as db:
            if user_id:
                if password:
                    self._validate(username, display_name, password)
                    salt = secrets.token_bytes(16)
                    db.execute("UPDATE users SET username=?,display_name=?,role=?,active=?,password_salt=?,password_hash=?,permissions_json=? WHERE id=?",
                        (username,display_name,role,int(active),salt.hex(),self._derive(password,salt).hex(),"[]",user_id))
                else:
                    db.execute("UPDATE users SET username=?,display_name=?,role=?,active=? WHERE id=?",(username,display_name,role,int(active),user_id))
                return user_id
            self._validate(username, display_name, password)
            salt = secrets.token_bytes(16); new_id = str(uuid.uuid4())
            db.execute("INSERT INTO users(id,username,display_name,role,active,created_at,password_salt,password_hash,permissions_json) VALUES(?,?,?,?,?,?,?,?,?)",
                (new_id,username,display_name,role,int(active),datetime.now(timezone.utc).isoformat(),salt.hex(),self._derive(password,salt).hex(),"[]"))
            return new_id

    def users(self) -> list[dict]:
        with self.database.connect() as db:
            return [self._user(row) for row in db.execute("SELECT * FROM users ORDER BY username").fetchall()]

    def can(self, user: dict, permission: str) -> bool:
        permissions = user.get("permissions", set())
        return "*" in permissions or permission in permissions
