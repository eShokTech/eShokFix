import sqlite3

from app.services import pos_parked_ticket_service


def test_parked_ticket_round_trip_and_delete(monkeypatch):
    database = "file:parked_ticket_test?mode=memory&cache=shared"
    keeper = sqlite3.connect(database, uri=True)
    keeper.execute("PRAGMA foreign_keys = ON")
    keeper.execute("CREATE TABLE clients (id INTEGER PRIMARY KEY, name TEXT)")
    keeper.execute("INSERT INTO clients VALUES (1, 'Cliente demo')")
    keeper.executescript("""
        CREATE TABLE pos_parked_tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_name TEXT NOT NULL,
            client_id INTEGER,
            cart_json TEXT NOT NULL,
            created_by INTEGER,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
    """)
    keeper.commit()

    def connect():
        connection = sqlite3.connect(database, uri=True)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(pos_parked_ticket_service, "get_connection", connect)
    ticket_id = pos_parked_ticket_service.save_parked_ticket(
        [{"inventory_item_id": 7, "quantity": 2}],
        ticket_name="Reparación urgente",
        client_id=1,
        created_by=3,
    )
    saved = pos_parked_ticket_service.get_parked_ticket(ticket_id)
    assert saved["ticket_name"] == "Reparación urgente"
    assert saved["client_name"] == "Cliente demo"
    assert saved["cart"] == [{"inventory_item_id": 7, "quantity": 2.0}]
    pos_parked_ticket_service.delete_parked_ticket(ticket_id)
    assert pos_parked_ticket_service.list_parked_tickets() == []
    keeper.close()
