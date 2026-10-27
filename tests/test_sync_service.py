import sqlite3

import pytest

from app.services.sync_service import (
    SyncProtocolError,
    acknowledge_event,
    enqueue_event,
    get_checkpoint,
    initialize_sync_schema,
    pending_events,
    record_inbox_event,
    update_checkpoint,
)


@pytest.fixture
def connection():
    db = sqlite3.connect(":memory:")
    initialize_sync_schema(db)
    yield db
    db.close()


def test_outbox_enqueue_is_idempotent(connection):
    event = dict(
        event_id="evt-1",
        device_id="phone-a",
        entity_type="service_order",
        entity_id="42",
        operation="upsert",
        payload={"status": "DIAGNOSIS", "folio": "EF-42"},
    )
    assert enqueue_event(connection, **event) is True
    assert enqueue_event(connection, **event) is False
    assert len(pending_events(connection, device_id="phone-a")) == 1


def test_event_id_cannot_be_reused_with_different_content(connection):
    kwargs = dict(
        event_id="evt-1",
        device_id="phone-a",
        entity_type="service_order",
        entity_id="42",
        operation="upsert",
        payload={"status": "DIAGNOSIS"},
    )
    enqueue_event(connection, **kwargs)
    kwargs["payload"] = {"status": "DELIVERED"}
    with pytest.raises(SyncProtocolError):
        enqueue_event(connection, **kwargs)


def test_acknowledgement_is_scoped_to_originating_device(connection):
    enqueue_event(
        connection,
        event_id="evt-1",
        device_id="phone-a",
        entity_type="service_order",
        entity_id="42",
        operation="upsert",
        payload={},
    )
    assert acknowledge_event(connection, event_id="evt-1", device_id="phone-b") is False
    assert acknowledge_event(connection, event_id="evt-1", device_id="phone-a") is True
    assert acknowledge_event(connection, event_id="evt-1", device_id="phone-a") is False
    assert pending_events(connection, device_id="phone-a") == []


def test_inbox_deduplicates_same_event_and_rejects_payload_reuse(connection):
    assert record_inbox_event(
        connection, event_id="evt-1", device_id="desktop-a", payload={"id": 42}
    ) is True
    assert record_inbox_event(
        connection, event_id="evt-1", device_id="desktop-a", payload={"id": 42}
    ) is False
    with pytest.raises(SyncProtocolError):
        record_inbox_event(
            connection, event_id="evt-1", device_id="desktop-a", payload={"id": 43}
        )


def test_checkpoint_upsert_and_bounded_batch(connection):
    update_checkpoint(connection, device_id="phone-a", cursor="c-1")
    update_checkpoint(connection, device_id="phone-a", cursor="c-2")
    assert get_checkpoint(connection, device_id="phone-a") == "c-2"
    with pytest.raises(SyncProtocolError):
        pending_events(connection, device_id="phone-a", limit=501)
