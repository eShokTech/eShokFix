from types import SimpleNamespace

from app.services import notification_service


class FakeConnection:
    def __init__(self, existing=None):
        self.existing = existing
        self.statements = []
        self.committed = False
        self.closed = False

    def execute(self, sql, params=()):
        self.statements.append((sql, params))
        if "SELECT id FROM notifications" in sql:
            return SimpleNamespace(fetchone=lambda: self.existing)
        return SimpleNamespace(fetchone=lambda: None)

    def commit(self):
        self.committed = True

    def rollback(self):
        pass

    def close(self):
        self.closed = True


def _item(name, stock, minimum=5, requires_inventory=True):
    return SimpleNamespace(
        name=name,
        stock=stock,
        minimum_stock=minimum,
        requires_inventory=requires_inventory,
    )


def test_inventory_alert_is_high_priority_when_any_item_is_out_of_stock(monkeypatch):
    connection = FakeConnection()
    created = []

    monkeypatch.setattr(
        notification_service, "get_inventory_items",
        lambda active_only=True: [_item("Pantalla A", 0), _item("Cable B", 3)],
    )
    monkeypatch.setattr(notification_service, "get_connection", lambda: connection)
    monkeypatch.setattr(
        notification_service, "create_notification",
        lambda *args, **kwargs: (created.append(args) or object(), True),
    )

    result = notification_service.sync_inventory_notifications()

    assert len(result) == 1
    assert created[0][0] == notification_service.TYPE_INVENTORY_ATTENTION
    assert created[0][1] == "CRITICAL"
    assert "Pantalla A (0)" in created[0][4]
    assert "Cable B (3)" in created[0][4]
    assert connection.closed


def test_inventory_alert_closes_when_stock_is_replenished(monkeypatch):
    connection = FakeConnection(existing=(12,))
    monkeypatch.setattr(
        notification_service, "get_inventory_items",
        lambda active_only=True: [_item("Pantalla A", 12)],
    )
    monkeypatch.setattr(notification_service, "get_connection", lambda: connection)

    result = notification_service.sync_inventory_notifications()

    assert result == []
    assert any("SET closed = 1" in sql for sql, _params in connection.statements)
    assert connection.committed
    assert connection.closed


def test_untracked_services_do_not_trigger_inventory_alert(monkeypatch):
    connection = FakeConnection()
    created = []
    monkeypatch.setattr(
        notification_service, "get_inventory_items",
        lambda active_only=True: [_item("Cambio de pantalla", 0, requires_inventory=False)],
    )
    monkeypatch.setattr(notification_service, "get_connection", lambda: connection)
    monkeypatch.setattr(
        notification_service, "create_notification",
        lambda *args, **kwargs: (created.append(args) or object(), True),
    )

    result = notification_service.sync_inventory_notifications()

    assert result == []
    assert created == []
    assert connection.committed
