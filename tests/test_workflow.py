from eshokfix_pc.domain.workflow import can_transition, label


def test_workflow_allows_valid_progression() -> None:
    assert can_transition("RECIBIDO", "DIAGNOSTICO")
    assert can_transition("DIAGNOSTICO", "REPARACION")
    assert can_transition("REPARACION", "PRUEBAS")
    assert can_transition("PRUEBAS", "LISTO")


def test_workflow_rejects_skipped_and_terminal_transitions() -> None:
    assert not can_transition("RECIBIDO", "LISTO")
    assert not can_transition("ENTREGADO", "REPARACION")
    assert not can_transition("CANCELADO", "DIAGNOSTICO")


def test_status_label_is_localized() -> None:
    assert label("ESPERA_AUTORIZACION") == "Esperando autorización"
