from app.api.lan_discovery import (
    DISCOVERY_PORT,
    DISCOVERY_REQUEST,
    SERVICE_NAME,
    build_discovery_response,
)


def test_discovery_protocol_uses_versioned_request():
    assert DISCOVERY_REQUEST == {
        "service": "eshokfix-discovery",
        "action": "discover",
        "version": 1,
    }
    assert DISCOVERY_PORT == 45876
    assert SERVICE_NAME == "eshokfix-discovery"


def test_discovery_response_contains_lan_address_and_api_port():
    response = build_discovery_response("192.168.1.42", 8765)

    assert response == {
        "service": "eshokfix-discovery",
        "version": 1,
        "host": "192.168.1.42",
        "port": 8765,
        "scheme": "http",
    }


def test_discovery_response_normalizes_port_to_integer():
    assert build_discovery_response("10.0.0.7", "9876")["port"] == 9876
