from eshokfix_pc.storage.database import Database
from eshokfix_pc.sync.outbox import Outbox


def test_outbox_enqueues_and_marks_events(tmp_path) -> None:
    outbox = Outbox(Database(tmp_path / "test.sqlite3"))
    event_id = outbox.enqueue("client", "client-1", "CREATE", {"name": "Cliente"})
    pending = outbox.pending()
    assert len(pending) == 1
    assert pending[0]["event_id"] == event_id
    assert pending[0]["payload"] == {"name": "Cliente"}
    outbox.mark_synced([event_id])
    assert outbox.pending() == []
