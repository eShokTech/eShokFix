from app.api.server_manager import MobileApiServer


def test_mobile_api_server_defaults_to_lan_and_expected_port(monkeypatch):
    monkeypatch.delenv("MOBILE_API_HOST", raising=False)
    monkeypatch.delenv("MOBILE_API_PORT", raising=False)

    server = MobileApiServer()

    assert server.host == "0.0.0.0"
    assert server.port == 8765
    assert server.is_running is False


def test_mobile_api_server_respects_environment_configuration(monkeypatch):
    monkeypatch.setenv("MOBILE_API_HOST", "127.0.0.1")
    monkeypatch.setenv("MOBILE_API_PORT", "9876")

    server = MobileApiServer()

    assert server.host == "127.0.0.1"
    assert server.port == 9876
