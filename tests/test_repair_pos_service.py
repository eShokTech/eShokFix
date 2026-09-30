import pytest

from app.models.repair_pos import RepairPaymentLine
from app.models.service_order import ServiceOrder
from app.services import repair_pos_service
from app.services import service_order_service


@pytest.fixture
def order(monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_enabled_payment_methods", lambda: ["EFECTIVO", "TARJETA", "TRANSFERENCIA", "OTRO"])
    return ServiceOrder(id=1, status=service_order_service.STATUS_LISTO, price=2000, advance=500, currency_code="MXN")


def test_prepare_requires_listo(monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: ServiceOrder(id=1, status=service_order_service.STATUS_EN_REPARACION, price=2000))
    with pytest.raises(ValueError, match="LISTO"):
        repair_pos_service.prepare_repair_pos(1)


def test_prepare_recognizes_advance_only_at_checkout(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    draft = repair_pos_service.prepare_repair_pos(1)
    assert draft.total == 2000
    assert draft.advance_recognized == 500
    assert draft.balance_due == 1500
    assert draft.total_applied == 0


def test_multiple_payment_methods_and_change(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    lines = [
        RepairPaymentLine("EFECTIVO", 1000),
        RepairPaymentLine("TARJETA", 500, reference="REF-TARJETA"),
    ]
    draft = repair_pos_service.prepare_repair_pos(1, lines)
    assert draft.is_fully_paid
    assert draft.total_applied == pytest.approx(1500)
    assert draft.total_received_base == pytest.approx(1500)
    assert draft.total_change_base == pytest.approx(0)
    assert draft.payments[1].change_amount == pytest.approx(0)


def test_cash_change_rounds_to_half_or_whole_peso(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)

    # Saldo 1500.00. Los 6.40, 6.54, 6.55 y 6.70 son
    # ejemplos del redondeo que verá el cajero en cambio.
    assert repair_pos_service._cash_change(6.40) == 6.50
    assert repair_pos_service._cash_change(6.54) == 6.50
    assert repair_pos_service._cash_change(6.55) == 7.00
    assert repair_pos_service._cash_change(6.70) == 7.00
    assert repair_pos_service._cash_change(7.00) == 7.00
    assert repair_pos_service._cash_change(0.00) == 0.00


def test_partial_payment_is_allowed_and_reports_remaining(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    draft = repair_pos_service.prepare_repair_pos(
        1,
        [RepairPaymentLine("EFECTIVO", 600)],
    )
    assert not draft.is_fully_paid
    assert draft.total_applied == pytest.approx(600)
    assert draft.balance_due == pytest.approx(1500)


def test_partial_card_payment_is_allowed(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    draft = repair_pos_service.prepare_repair_pos(
        1,
        [RepairPaymentLine("TARJETA", 700, reference="REF-PARCIAL")],
    )
    assert not draft.is_fully_paid
    assert draft.total_applied == pytest.approx(700)
    assert draft.total_received_base == pytest.approx(700)


def test_partial_transfer_then_cash_can_liquidate(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    draft = repair_pos_service.prepare_repair_pos(
        1,
        [
            RepairPaymentLine("TRANSFERENCIA", 700, reference="REF-TRANSFER"),
            RepairPaymentLine("EFECTIVO", 800),
        ],
    )
    assert draft.is_fully_paid
    assert draft.total_applied == pytest.approx(1500)
    assert draft.total_received_base == pytest.approx(1500)


def test_usd_payment_uses_exchange_rate(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    monkeypatch.setattr(repair_pos_service, "get_exchange_rate", lambda code, base: 20.0 if code == "USD" else 1.0)
    draft = repair_pos_service.prepare_repair_pos(1, [RepairPaymentLine("EFECTIVO", 100, "USD", 20)])
    assert draft.is_fully_paid
    assert draft.total_applied == pytest.approx(1500)
    assert draft.total_received_base == pytest.approx(2000)
    assert draft.total_change_base == pytest.approx(500)
    assert draft.payments[0].change_amount == pytest.approx(25)


def test_secondary_currency_requires_cash(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    with pytest.raises(ValueError, match="solo puede cobrarse en efectivo"):
        repair_pos_service.prepare_repair_pos(1, [RepairPaymentLine("TARJETA", 75, "USD", 20, "ABC")])


def test_transfer_requires_reference(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    with pytest.raises(ValueError, match="requiere una referencia"):
        repair_pos_service.prepare_repair_pos(1, [RepairPaymentLine("TRANSFERENCIA", 1500, "MXN", 1, "")])


def test_card_requires_reference(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    with pytest.raises(ValueError, match="requiere una referencia"):
        repair_pos_service.prepare_repair_pos(1, [RepairPaymentLine("TARJETA", 1500, "MXN", 1, "")])


def test_print_mode_does_not_change_financial_values(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    lines = [RepairPaymentLine("EFECTIVO", 1500)]
    a = repair_pos_service.prepare_repair_pos(1, lines, print_ticket=True)
    b = repair_pos_service.prepare_repair_pos(1, lines, print_ticket=False)
    assert a.total_applied == b.total_applied
    assert a.total_change_base == b.total_change_base
    assert a.print_ticket is True
    assert b.print_ticket is False


def test_cancel_does_not_keep_payment_state(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    draft = repair_pos_service.prepare_repair_pos(1, [RepairPaymentLine("EFECTIVO", 1500)])
    cancelled = repair_pos_service.cancel_repair_pos(draft)
    assert cancelled.payments == []
    assert cancelled.total_applied == 0
    assert cancelled.total_change_base == 0


def test_non_cash_overpayment_is_rejected(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    with pytest.raises(ValueError, match="no puede generar cambio"):
        repair_pos_service.prepare_repair_pos(
            1,
            [RepairPaymentLine("TARJETA", 1600, "MXN", 1, "REF-TARJETA")],
        )


def test_usd_change_is_calculated_in_usd_then_converted_to_base(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    monkeypatch.setattr(repair_pos_service, "get_exchange_rate", lambda code, base: 18.50 if code == "USD" else 1.0)
    # Saldo 1500 MXN = 81.081... USD. Al recibir 85 USD,
    # el cambio físico correcto es 3.91 USD, no una conversión del cambio
    # base redondeado por una segunda ruta.
    draft = repair_pos_service.prepare_repair_pos(
        1,
        [RepairPaymentLine("EFECTIVO", 85, "USD", 18.50)],
    )
    assert draft.is_fully_paid
    assert draft.payments[0].change_amount == pytest.approx(4.00)
    assert draft.total_change_base == pytest.approx(74.00)


def test_piece_selection_is_validated_without_consuming_stock(order, monkeypatch):
    monkeypatch.setattr(repair_pos_service, "get_service_order", lambda _id, connection=None: order)
    monkeypatch.setattr(repair_pos_service, "validate_part_selection", lambda source, item, connection=None: None)
    draft = repair_pos_service.prepare_repair_pos(
        1,
        [RepairPaymentLine("EFECTIVO", 1500)],
        piece_source="INVENTORY",
        inventory_item_id=10,
    )
    assert draft.piece_source == "INVENTORY"
    assert draft.inventory_item_id == 10
