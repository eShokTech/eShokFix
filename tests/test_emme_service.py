from types import SimpleNamespace

from app.services import emme_service


def test_emme_help_is_available_without_mutation_permissions():
    result = emme_service.execute_command("¿Qué puedes hacer?", {"id": 5, "role": "USER"})
    assert result["ok"] is True
    assert result["kind"] == "help"
    assert "buscar expediente" in result["message"]


def test_emme_search_requires_order_read_permission(monkeypatch):
    monkeypatch.setattr(emme_service, "has_permission", lambda user, key: False)
    result = emme_service.execute_command("buscar expediente ORD-00001", {"id": 5, "role": "USER"})
    assert result["ok"] is False
    assert result["kind"] == "forbidden"


def test_emme_search_returns_bounded_safe_order_summary(monkeypatch):
    monkeypatch.setattr(emme_service, "has_permission", lambda user, key: True)
    monkeypatch.setattr(
        emme_service,
        "search_service_orders",
        lambda query: [
            SimpleNamespace(id=7, folio="ORD-00007", status="DIAGNÓSTICO",
                            customer_name="Cliente", technician="Técnico",
                            price=9999, balance=9999, public_token="secret")
        ],
    )
    result = emme_service.execute_command("BUSCAR EXPEDIENTE ORD-00007", {"id": 1, "role": "TECNICO"})
    assert result["ok"] is True
    assert result["count"] == 1
    assert result["items"][0] == {
        "id": 7, "folio": "ORD-00007", "status": "DIAGNÓSTICO",
        "client_name": "Cliente", "technician": "Técnico",
    }


def test_emme_does_not_execute_unknown_or_mutating_free_text():
    result = emme_service.execute_command("cancela la venta 123 y borra el cliente", {"id": 1, "role": "ADMIN"})
    assert result["ok"] is False
    assert result["kind"] == "unsupported"


def test_emme_help_accepts_question_punctuation_without_permissions():
    result = emme_service.execute_command("¿Qué puedes hacer?", {"id": 5, "role": "USER"})

    assert result["ok"] is True
    assert result["kind"] == "help"
