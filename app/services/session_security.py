"""Local session hints and guarded-operation tracking for eShokFix.

Only the last account identifier is persisted. Passwords, tokens and authenticated
session state remain in memory and are never restored after a process restart.
"""
from __future__ import annotations

from contextlib import contextmanager
from threading import RLock
from uuid import uuid4

from PySide6.QtCore import QSettings


def _settings() -> QSettings:
    return QSettings("eShokTech", "eShokFix")


def remember_last_user(user: dict | None) -> None:
    """Remember the account label for convenience, never its credentials."""
    if not user:
        return
    user_id = user.get("id")
    username = str(user.get("username") or "").strip()
    if user_id is None or not username:
        return
    settings = _settings()
    settings.setValue("login/last_user_id", str(user_id))
    settings.setValue("login/last_username", username)
    settings.setValue("login/last_role", str(user.get("role") or "USER").upper())
    settings.sync()


def get_last_user() -> dict:
    """Return the remembered account hint; this is not an authenticated session."""
    settings = _settings()
    user_id = settings.value("login/last_user_id", "", type=str)
    username = settings.value("login/last_username", "", type=str)
    role = settings.value("login/last_role", "USER", type=str)
    if not user_id or not username:
        return {}
    return {"id": user_id, "username": username, "role": str(role or "USER").upper()}


def clear_last_user() -> None:
    """Forget the convenience hint without affecting application data."""
    settings = _settings()
    for key in ("login/last_user_id", "login/last_username", "login/last_role"):
        settings.remove(key)
    settings.sync()


class ProtectedOperationRegistry:
    """Tracks critical UI operations that must finish before normal shutdown."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._active: dict[str, str] = {}

    def begin(self, label: str) -> str:
        clean_label = " ".join(str(label or "").split()) or "Operación en curso"
        token = uuid4().hex
        with self._lock:
            self._active[token] = clean_label
        return token

    def finish(self, token: str | None) -> None:
        if not token:
            return
        with self._lock:
            self._active.pop(token, None)

    def active_labels(self) -> tuple[str, ...]:
        with self._lock:
            return tuple(self._active.values())

    def has_active(self) -> bool:
        with self._lock:
            return bool(self._active)


def get_app_operation_registry(app) -> ProtectedOperationRegistry:
    """Return the one registry shared by all windows during this process."""
    registry = getattr(app, "_eshokfix_protected_operations", None)
    if registry is None:
        registry = ProtectedOperationRegistry()
        setattr(app, "_eshokfix_protected_operations", registry)
    return registry


def _find_registry(owner) -> ProtectedOperationRegistry | None:
    current = owner
    visited: set[int] = set()
    while current is not None and id(current) not in visited:
        visited.add(id(current))
        registry = getattr(current, "_protected_operations", None)
        if isinstance(registry, ProtectedOperationRegistry):
            return registry
        parent_widget = getattr(current, "parentWidget", None)
        if callable(parent_widget):
            current = parent_widget()
        else:
            parent = getattr(current, "parent", None)
            current = parent() if callable(parent) else None
    return None


@contextmanager
def protected_operation(owner, label: str):
    """Protect a critical operation for its complete execution lifetime."""
    registry = _find_registry(owner)
    if registry is None:
        yield None
        return
    token = registry.begin(label)
    try:
        yield token
    finally:
        registry.finish(token)


def invalidate_app_session(app) -> None:
    """Clear in-memory authentication references; preserve only the user hint."""
    if app is None:
        return
    app._authenticated_user = None
    app._session_active = False
