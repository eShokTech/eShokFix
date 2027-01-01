from eshokfix_pc.storage.database import Database


def test_database_initializes_offline_first_tables(tmp_path) -> None:
    database = Database(tmp_path / "test.sqlite3")
    assert database.health_check()
    with database.connect() as db:
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"clients", "service_orders", "inventory_items", "sync_outbox", "sync_inbox", "sync_conflicts"} <= tables
