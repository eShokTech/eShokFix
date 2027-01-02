from eshokfix_pc.auth import DesktopAuthService
from eshokfix_pc.services.desktop import DesktopService
from eshokfix_pc.storage.database import Database


def test_desktop_customer_device_order_and_payment_flow(tmp_path):
    service = DesktopService(Database(tmp_path / "desktop.sqlite3"))
    client_id = service.save_record("clients", {"name": "Cliente PC", "phone": "8991000000"})
    device_id = service.create_device({
        "client_id": client_id, "device_type": "Teléfono", "brand": "Samsung",
        "model": "A26", "imei": "123456789012345",
    })
    order_id = service.create_order({
        "client_id": client_id, "device_id": device_id,
        "failure_description": "No carga", "labor": 450, "total": 450,
    })
    service.transition_order(order_id, "DIAGNOSTICO", "Revisión inicial")
    service.record_order_payment(order_id, 150, "EFECTIVO")
    with service.database.connect() as db:
        order = db.execute("SELECT status,paid,device_id FROM service_orders WHERE id=?", (order_id,)).fetchone()
        events = db.execute("SELECT COUNT(*) FROM order_events WHERE order_id=?", (order_id,)).fetchone()[0]
    assert order["status"] == "DIAGNOSTICO"
    assert order["paid"] == 150
    assert order["device_id"] == device_id
    assert events == 2


def test_desktop_inventory_cart_sale_and_purchase_flow(tmp_path):
    service = DesktopService(Database(tmp_path / "desktop.sqlite3"))
    supplier_id = service.save_record("suppliers", {"name": "Proveedor PC"})
    item_id = service.save_record("inventory_items", {
        "sku": "LCD-001", "barcode": "750000000001", "name": "Pantalla",
        "category": "Pantallas", "stock": 10, "min_stock": 2,
        "cost": 200, "price": 500, "wholesale_price": 430,
    })
    sale_id = service.create_sale_cart([
        {"item_id": item_id, "quantity": 2, "unit_price": 430},
        {"item_id": item_id, "quantity": 1, "unit_price": 500},
    ], "EFECTIVO", 30)
    purchase_id = service.create_purchase(supplier_id, item_id, 5, 210, "PENDIENTE", "Reposición")
    with service.database.connect() as db:
        sale = db.execute("SELECT total FROM sales WHERE id=?", (sale_id,)).fetchone()
        lines = db.execute("SELECT COUNT(*) FROM sale_items WHERE sale_id=?", (sale_id,)).fetchone()[0]
        item = db.execute("SELECT stock FROM inventory_items WHERE id=?", (item_id,)).fetchone()
        purchase = db.execute("SELECT total,status FROM purchases WHERE id=?", (purchase_id,)).fetchone()
    assert sale["total"] == 1330
    assert lines == 2
    assert item["stock"] == 12
    assert purchase["total"] == 1050
    assert purchase["status"] == "RECIBIDA"


def test_desktop_warranty_reports_and_cash_cut(tmp_path):
    service = DesktopService(Database(tmp_path / "desktop.sqlite3"))
    client_id = service.save_record("clients", {"name": "Cliente Garantía"})
    order_id = service.create_order({"client_id": client_id, "failure_description": "Falla", "labor": 300})
    warranty_id = service.create_warranty(order_id, 60, "Garantía de reparación")
    service.add_cash_movement(True, 300, "Pago de servicio", "EFECTIVO")
    cut_id = service.close_cash_cut(300, "Corte de prueba")
    with service.database.connect() as db:
        warranty = db.execute("SELECT days,status FROM warranties WHERE id=?", (warranty_id,)).fetchone()
        cut = db.execute("SELECT expected,counted,difference FROM cash_cuts WHERE id=?", (cut_id,)).fetchone()
    assert warranty["days"] == 60
    assert warranty["status"] == "VIGENTE"
    assert cut["expected"] == 300
    assert cut["counted"] == 300
    assert cut["difference"] == 0
    assert service.report("Órdenes")



def test_desktop_multi_item_purchase_partial_receiving(tmp_path):
    service = DesktopService(Database(tmp_path / "purchase.sqlite3"))
    supplier_id = service.save_record("suppliers", {"name": "Proveedor de piezas"})
    first = service.save_record("inventory_items", {"name": "Pantalla", "stock": 0, "price": 500})
    second = service.save_record("inventory_items", {"name": "Batería", "stock": 0, "price": 300})
    purchase_id = service.create_purchase_cart(supplier_id, [
        {"item_id": first, "quantity": 3, "unit_cost": 200},
        {"item_id": second, "quantity": 2, "unit_cost": 150},
    ], receive_immediately=False)
    lines = service.purchase_items(purchase_id)
    service.receive_purchase_item(purchase_id, lines[0]["id"], 2)
    with service.database.connect() as db:
        purchase = db.execute("SELECT status FROM purchases WHERE id=?", (purchase_id,)).fetchone()
        first_stock = db.execute("SELECT stock FROM inventory_items WHERE id=?", (first,)).fetchone()[0]
        second_stock = db.execute("SELECT stock FROM inventory_items WHERE id=?", (second,)).fetchone()[0]
    assert purchase["status"] == "RECIBIDA_PARCIAL"
    assert first_stock == 2
    assert second_stock == 0
    service.receive_purchase_item(purchase_id, lines[0]["id"], 1)
    service.receive_purchase_item(purchase_id, lines[1]["id"], 2)
    with service.database.connect() as db:
        purchase = db.execute("SELECT status FROM purchases WHERE id=?", (purchase_id,)).fetchone()
    assert purchase["status"] == "RECIBIDA"


def test_desktop_sale_return_restores_stock_and_posts_refund(tmp_path):
    service = DesktopService(Database(tmp_path / "returns.sqlite3"))
    item_id = service.save_record("inventory_items", {"name": "Cargador", "stock": 5, "price": 200})
    sale_id = service.create_sale_cart([{"item_id": item_id, "quantity": 2, "unit_price": 200}], "EFECTIVO")
    line = service.sale_items(sale_id)[0]
    service.return_sale_item(sale_id, line["id"], 1, "Producto defectuoso", "EFECTIVO")
    with service.database.connect() as db:
        stock = db.execute("SELECT stock FROM inventory_items WHERE id=?", (item_id,)).fetchone()[0]
        sale = db.execute("SELECT total,status FROM sales WHERE id=?", (sale_id,)).fetchone()
        refund = db.execute("SELECT amount FROM sale_returns WHERE sale_id=?", (sale_id,)).fetchone()[0]
        cash = db.execute("SELECT movement_type,amount FROM cash_movements WHERE related_sale_id=? ORDER BY rowid DESC LIMIT 1", (sale_id,)).fetchone()
    assert stock == 4
    assert sale["total"] == 200
    assert sale["status"] == "PARTIALLY_RETURNED"
    assert refund == 200
    assert cash["movement_type"] == "OUT"
    assert cash["amount"] == 200


def test_desktop_inventory_adjustment_and_price_history(tmp_path):
    service = DesktopService(Database(tmp_path / "inventory.sqlite3"))
    item_id = service.save_record("inventory_items", {"name": "Flex", "stock": 3, "price": 100})
    service.adjust_inventory(item_id, 2, "Conteo físico")
    service.save_record("inventory_items", {"name": "Flex", "stock": 5, "price": 120}, item_id)
    history = service.inventory_price_history(item_id)
    with service.database.connect() as db:
        item = db.execute("SELECT stock,price FROM inventory_items WHERE id=?", (item_id,)).fetchone()
        movements = db.execute("SELECT COUNT(*) FROM inventory_movements WHERE item_id=?", (item_id,)).fetchone()[0]
    assert item["stock"] == 5
    assert item["price"] == 120
    assert len(history) == 1
    assert history[0]["old_price"] == 100
    assert history[0]["new_price"] == 120
    assert movements == 1


def test_desktop_quotation_saves_multiple_service_and_product_lines(tmp_path):
    service = DesktopService(Database(tmp_path / "quotes.sqlite3"))
    client_id = service.save_record("clients", {"name": "Cliente Cotización"})
    item_id = service.save_record("inventory_items", {"name": "Pantalla", "stock": 1, "price": 900})
    quote_id = service.create_quotation(client_id, [
        {"item_id": item_id, "description": "Pantalla", "quantity": 1, "unit_price": 900},
        {"description": "Mano de obra", "quantity": 1, "unit_price": 350},
    ], discount=50, valid_days=10, notes="Válida por diez días")
    details = service.quotation_details(quote_id)
    assert details["quote"]["total"] == 1200
    assert details["quote"]["client_name"] == "Cliente Cotización"
    assert len(details["items"]) == 2
    assert details["quote"]["valid_until"]


def test_desktop_purchase_return_reduces_stock_and_refunds_cash(tmp_path):
    service = DesktopService(Database(tmp_path / "purchase-return.sqlite3"))
    supplier_id = service.save_record("suppliers", {"name": "Proveedor"})
    item_id = service.save_record("inventory_items", {"name": "Batería", "stock": 0, "price": 500})
    purchase_id = service.create_purchase(supplier_id, item_id, 3, 200, "EFECTIVO")
    line = service.purchase_items(purchase_id)[0]
    service.return_purchase_item(purchase_id, line["id"], 1, "Pieza defectuosa")
    with service.database.connect() as db:
        stock = db.execute("SELECT stock FROM inventory_items WHERE id=?", (item_id,)).fetchone()[0]
        purchase = db.execute("SELECT total,amount_paid FROM purchases WHERE id=?", (purchase_id,)).fetchone()
        refund = db.execute("SELECT amount FROM purchase_returns WHERE purchase_id=?", (purchase_id,)).fetchone()[0]
    assert stock == 2
    assert purchase["total"] == 400
    assert purchase["amount_paid"] == 400
    assert refund == 200


def test_desktop_first_run_admin_login_and_session_restore(tmp_path, monkeypatch):
    import eshokfix_pc.auth as auth_module

    secrets_store = {}
    monkeypatch.setattr(auth_module.keyring, "set_password", lambda service, key, value: secrets_store.__setitem__((service, key), value))
    monkeypatch.setattr(auth_module.keyring, "get_password", lambda service, key: secrets_store.get((service, key)))
    monkeypatch.setattr(auth_module.keyring, "delete_password", lambda service, key: secrets_store.pop((service, key), None))
    database = Database(tmp_path / "auth.sqlite3")
    auth = DesktopAuthService(database)
    assert auth.needs_initial_setup()
    auth.create_initial_admin("adminpc", "Administrador PC", "ClaveSegura123")
    assert not auth.needs_initial_setup()
    user = auth.login("adminpc", "ClaveSegura123")
    assert user["role"] == "ADMIN"
    restored = auth.restore_session()
    assert restored is not None
    assert restored["username"] == "adminpc"
    assert auth.can(restored, "users.manage")
    auth.logout()
    assert auth.restore_session() is None


def test_purchase_payment_validates_balance_and_updates_cash_atomically(tmp_path):
    service = DesktopService(Database(tmp_path / "purchase-payment.sqlite3"))
    supplier_id = service.save_record("suppliers", {"name": "Proveedor"})
    item_id = service.save_record("inventory_items", {"name": "Pantalla", "stock": 0, "price": 500})
    purchase_id = service.create_purchase(
        supplier_id, item_id, 2, 200, payment_method="PENDIENTE"
    )

    service.record_purchase_payment(purchase_id, 150, "TRANSFERENCIA", "TR-001")
    with service.database.connect() as db:
        purchase = db.execute(
            "SELECT amount_paid,paid FROM purchases WHERE id=?", (purchase_id,)
        ).fetchone()
        payments = db.execute(
            "SELECT amount,method,reference FROM purchase_payments WHERE purchase_id=?",
            (purchase_id,),
        ).fetchall()
        movements = db.execute(
            "SELECT movement_type,amount,related_purchase_id FROM cash_movements WHERE related_purchase_id=?",
            (purchase_id,),
        ).fetchall()
        pending_events = db.execute(
            "SELECT payload FROM sync_outbox WHERE entity='purchase' AND operation='PAYMENT'"
        ).fetchall()

    assert purchase["amount_paid"] == 150
    assert purchase["paid"] == 150
    assert len(payments) == 1
    assert payments[0]["reference"] == "TR-001"
    assert movements[0]["movement_type"] == "OUT"
    assert movements[0]["amount"] == 150
    assert movements[0]["related_purchase_id"] == purchase_id
    assert len(pending_events) == 1

    for amount in (0, 251):
        try:
            service.record_purchase_payment(purchase_id, amount, "EFECTIVO")
        except ValueError:
            pass
        else:
            raise AssertionError("invalid purchase payment must be rejected")

    with service.database.connect() as db:
        assert db.execute(
            "SELECT COUNT(*) FROM purchase_payments WHERE purchase_id=?", (purchase_id,)
        ).fetchone()[0] == 1


def test_recreating_order_warranty_updates_existing_record_identity(tmp_path):
    service = DesktopService(Database(tmp_path / "warranty-update.sqlite3"))
    client_id = service.save_record("clients", {"name": "Cliente"})
    order_id = service.create_order(
        {"client_id": client_id, "failure_description": "Reparación"}
    )

    first_id = service.create_warranty(order_id, 30, "Garantía inicial")
    second_id = service.create_warranty(order_id, 90, "Garantía ampliada")

    with service.database.connect() as db:
        rows = db.execute(
            "SELECT id,days,terms FROM warranties WHERE order_id=?", (order_id,)
        ).fetchall()
        events = db.execute(
            "SELECT entity_id,operation FROM sync_outbox WHERE entity='warranty' ORDER BY rowid"
        ).fetchall()

    assert first_id == second_id
    assert len(rows) == 1
    assert rows[0]["id"] == first_id
    assert rows[0]["days"] == 90
    assert rows[0]["terms"] == "Garantía ampliada"
    assert events[-1]["entity_id"] == first_id
    assert events[-1]["operation"] == "UPDATE"


def test_supplier_catalog_saves_vendor_stock_cost_and_suggested_price_inputs(tmp_path):
    service = DesktopService(Database(tmp_path / "supplier-catalog.sqlite3"))
    supplier_id = service.save_record("suppliers", {"name": "Proveedor de pantallas"})

    item_id = service.save_supplier_catalog_item(
        supplier_id,
        {
            "name": "Pantalla Samsung A26",
            "barcode": "7501234567890",
            "sku": "SAM-A26-LCD",
            "category": "Pantallas",
            "stock": 8,
            "cost": 420,
            "markup_type": "PERCENT",
            "markup_value": 25,
        },
    )
    rows = service.supplier_catalog_items(supplier_id)

    assert len(rows) == 1
    assert rows[0]["id"] == item_id
    assert rows[0]["stock"] == 8
    assert rows[0]["cost"] == 420
    assert rows[0]["markup_type"] == "PERCENT"
    assert rows[0]["markup_value"] == 25

    try:
        service.save_supplier_catalog_item(
            supplier_id, {"name": "Costo inválido", "cost": -1}
        )
    except ValueError:
        pass
    else:
        raise AssertionError("negative supplier costs must be rejected")
