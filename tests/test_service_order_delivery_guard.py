import pytest

from app.services import service_order_service


def test_listo_no_allows_direct_delivery():
    assert "ENTREGAR" not in service_order_service.get_available_actions(
        service_order_service.STATUS_LISTO
    )


def test_delivery_action_is_not_a_normal_service_order_action():
    assert "ENTREGAR" not in service_order_service.VALID_ACTIONS
    assert "ENTREGAR" not in service_order_service.ACTION_TARGET_STATUS


def test_transition_listo_to_entregado_is_rejected():
    with pytest.raises(ValueError, match="No se puede cambiar"):
        service_order_service._validate_transition(
            service_order_service.STATUS_LISTO,
            service_order_service.STATUS_ENTREGADO,
        )


def test_delivered_is_terminal_in_transition_validation():
    with pytest.raises(ValueError, match="No se puede cambiar"):
        service_order_service._validate_transition(
            service_order_service.STATUS_ENTREGADO,
            service_order_service.STATUS_EN_REPARACION,
        )


def test_delivered_reopen_api_was_removed():
    assert not hasattr(
        service_order_service,
        "reopen_delivered_service_order",
    )
