from app.services.session_security import (
    ProtectedOperationRegistry,
    protected_operation,
)


class FakeOwner:
    def __init__(self, parent=None):
        self._parent = parent

    def parentWidget(self):
        return self._parent


def test_registry_tracks_and_releases_operations():
    registry = ProtectedOperationRegistry()
    token = registry.begin("Impresión de ticket")
    assert registry.has_active()
    assert registry.active_labels() == ("Impresión de ticket",)
    registry.finish(token)
    assert not registry.has_active()
    assert registry.active_labels() == ()


def test_registry_supports_multiple_simultaneous_operations():
    registry = ProtectedOperationRegistry()
    first = registry.begin("Cámara")
    second = registry.begin("Exportación de evidencias")
    assert registry.active_labels() == ("Cámara", "Exportación de evidencias")
    registry.finish(first)
    assert registry.active_labels() == ("Exportación de evidencias",)
    registry.finish(second)
    assert not registry.has_active()


def test_protected_operation_finds_registry_on_parent_window():
    registry = ProtectedOperationRegistry()
    host = FakeOwner()
    host._protected_operations = registry
    child = FakeOwner(parent=host)
    with protected_operation(child, "Exportación") as token:
        assert token
        assert registry.active_labels() == ("Exportación",)
    assert registry.active_labels() == ()


def test_protected_operation_is_safe_without_a_main_window():
    with protected_operation(None, "Operación aislada") as token:
        assert token is None
