from datetime import date

from app.services import notification_service


def test_warranty_expiring_notification_is_created(monkeypatch):
    calls = []

    monkeypatch.setattr(
        notification_service,
        "get_service_order",
        lambda _id: type("Order", (), {"folio": "ORD-00042"})(),
    )

    class Cursor:
        def fetchall(self):
            return [(7, 42, "2026-10-01T10:00:00")]

    class Connection:
        def execute(self, *args, **kwargs):
            return Cursor()

        def close(self):
            pass

    monkeypatch.setattr(notification_service, "get_connection", lambda: Connection())

    def fake_create(*args, **kwargs):
        calls.append((args, kwargs))
        return object(), True

    monkeypatch.setattr(notification_service, "create_notification", fake_create)

    result = notification_service.sync_warranty_notifications(date(2026, 9, 26))

    assert len(result) == 1
    assert calls[0][0][0] == notification_service.TYPE_WARRANTY_EXPIRING
    assert "ORD-00042" in calls[0][0][4]


def test_warranty_expiration_date_creates_expired_notification(monkeypatch):
    calls = []

    monkeypatch.setattr(
        notification_service,
        "get_service_order",
        lambda _id: type("Order", (), {"folio": "ORD-00099"})(),
    )

    class Cursor:
        def fetchall(self):
            return [(8, 99, "2026-09-26T10:00:00")]

    class Connection:
        def execute(self, *args, **kwargs):
            return Cursor()

        def close(self):
            pass

    monkeypatch.setattr(notification_service, "get_connection", lambda: Connection())

    def fake_create(*args, **kwargs):
        calls.append((args, kwargs))
        return object(), True

    monkeypatch.setattr(notification_service, "create_notification", fake_create)

    notification_service.sync_warranty_notifications(date(2026, 9, 26))

    assert calls
    assert calls[0][0][0] == notification_service.TYPE_WARRANTY_EXPIRED
    assert "ORD-00099" in calls[0][0][4]
