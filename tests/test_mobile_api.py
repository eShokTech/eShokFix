from __future__ import annotations

import os
import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.database import database
from app.database.migrations import get_migration_files, get_migration_version
from app.services.auth_service import hash_password


@pytest.fixture
def mobile_client(tmp_path, monkeypatch):
    db_path = tmp_path / "mobile-test.db"
    monkeypatch.setattr(database, "DATABASE_DIR", tmp_path)
    monkeypatch.setattr(database, "DATABASE_FILE", db_path)

    from app.database.database import get_connection

    connection = get_connection()
    try:
        for migration_file in get_migration_files():
            # This legacy compatibility migration duplicates columns from 039.
            if migration_file.name == "043_warranty_piece_labor.sql":
                continue
            sql = migration_file.read_text(encoding="utf-8")
            connection.executescript(sql)
            connection.execute(
                "INSERT OR IGNORE INTO schema_version (version) VALUES (?)",
                (get_migration_version(migration_file),),
            )
            connection.commit()

        connection.execute(
            """
            INSERT INTO users (username, password_hash, role, active, must_change_password)
            VALUES (?, ?, 'TECNICO', 1, 0)
            """,
            ("tecnico", hash_password("ClaveSegura-2026!")),
        )
        connection.commit()
    finally:
        connection.close()

    from app.api.mobile_api import app

    with TestClient(app) as test_client:
        yield test_client


def _login(client: TestClient) -> str:
    response = client.post(
        "/v1/auth/login",
        json={"username": "tecnico", "password": "ClaveSegura-2026!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_health_is_available_without_login(mobile_client):
    response = mobile_client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_orders_require_authentication(mobile_client):
    response = mobile_client.get("/v1/orders")

    assert response.status_code == 401


def test_login_rejects_wrong_password(mobile_client):
    response = mobile_client.post(
        "/v1/auth/login",
        json={"username": "tecnico", "password": "incorrecta"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Usuario o contraseña incorrectos."


def test_authenticated_user_can_list_orders(mobile_client):
    token = _login(mobile_client)

    response = mobile_client.get(
        "/v1/orders",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "page": 1,
        "page_size": 20,
        "total": 0,
    }


def test_order_detail_does_not_expose_sensitive_device_or_financial_fields(mobile_client):
    token = _login(mobile_client)
    from app.database.database import get_connection

    connection = get_connection()
    try:
        client_id = connection.execute(
            "INSERT INTO clients (name, phone) VALUES (?, ?)",
            ("Cliente de prueba", "8991234567"),
        ).lastrowid
        device_id = connection.execute(
            """
            INSERT INTO devices (client_id, brand, model, imei, password_note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (client_id, "Motorola", "Edge de prueba", "IMEI-PRIVADO", "PIN-PRIVADO"),
        ).lastrowid
        order_id = connection.execute(
            """
            INSERT INTO service_orders (
                folio, client_id, device_id, failure_description, diagnosis,
                technician, status, price, advance, balance, received_at,
                customer_name, customer_phone, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """,
            (
                "ORD-API-0001", client_id, device_id, "No enciende", "Revisar placa",
                "Técnico", "DIAGNÓSTICO", 1500, 500, 1000, "Cliente de prueba", "8991234567",
            ),
        ).lastrowid
        connection.commit()
    finally:
        connection.close()

    response = mobile_client.get(
        f"/v1/orders/{order_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["folio"] == "ORD-API-0001"
    assert body["diagnosis"] == "Revisar placa"
    assert body["device"]["model"] == "Edge de prueba"
    assert "price" not in body
    assert "balance" not in body
    assert "imei" not in body["device"]
    assert "password_note" not in body["device"]
    assert "public_token" not in body


def test_evidence_file_download_requires_authentication(mobile_client):
    response = mobile_client.get("/v1/orders/1/evidence/1/file")

    assert response.status_code == 401


def test_evidence_file_download_returns_not_found_for_missing_order(mobile_client, monkeypatch):
    from app.api import mobile_api

    token = _login(mobile_client)
    monkeypatch.setattr(mobile_api, "get_service_order", lambda order_id: None)

    response = mobile_client.get(
        "/v1/orders/999/evidence/1/file",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Expediente no encontrado."


def test_evidence_file_download_returns_not_found_for_missing_evidence_file(
    mobile_client, monkeypatch, tmp_path
):
    from types import SimpleNamespace
    from app.api import mobile_api

    token = _login(mobile_client)
    order = SimpleNamespace(id=1)
    evidence = SimpleNamespace(
        id=42,
        service_order_id=1,
        file_path=str(tmp_path / "archivo-que-no-existe.jpg"),
    )
    monkeypatch.setattr(mobile_api, "get_service_order", lambda order_id: order)
    monkeypatch.setattr(
        mobile_api, "get_service_order_evidence", lambda order_id: [evidence]
    )

    response = mobile_client.get(
        "/v1/orders/1/evidence/42/file",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "El archivo de evidencia ya no está disponible."


def test_evidence_file_download_streams_only_evidence_attached_to_order(
    mobile_client, monkeypatch, tmp_path
):
    from types import SimpleNamespace
    from app.api import mobile_api

    token = _login(mobile_client)
    file_path = tmp_path / "evidencia.txt"
    file_path.write_text("evidencia de prueba", encoding="utf-8")
    order = SimpleNamespace(id=1)
    evidence = SimpleNamespace(
        id=42,
        service_order_id=1,
        file_path=str(file_path),
    )
    monkeypatch.setattr(mobile_api, "get_service_order", lambda order_id: order)
    monkeypatch.setattr(
        mobile_api, "get_service_order_evidence", lambda order_id: [evidence]
    )

    response = mobile_client.get(
        "/v1/orders/1/evidence/42/file",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.content == b"evidencia de prueba"
    assert response.headers["cache-control"] == "private, no-store"



def _create_mobile_test_order():
    from app.database.database import get_connection

    connection = get_connection()
    try:
        client_id = connection.execute(
            "INSERT INTO clients (name, phone) VALUES (?, ?)",
            ("Cliente móvil", "8991234567"),
        ).lastrowid
        device_id = connection.execute(
            "INSERT INTO devices (client_id, brand, model) VALUES (?, ?, ?)",
            (client_id, "Motorola", "Edge móvil"),
        ).lastrowid
        order_id = connection.execute(
            """
            INSERT INTO service_orders (
                folio, client_id, device_id, failure_description, diagnosis,
                technician, status, price, advance, balance, received_at,
                customer_name, customer_phone, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            """,
            (
                "ORD-MOBILE-0001", client_id, device_id, "No enciende", "Revisar",
                "Técnico", "DIAGNÓSTICO", 0, 0, 0, "Cliente móvil", "8991234567",
            ),
        ).lastrowid
        connection.commit()
        return order_id
    finally:
        connection.close()


def test_mobile_can_update_diagnosis_through_domain_service(mobile_client):
    token = _login(mobile_client)
    order_id = _create_mobile_test_order()

    response = mobile_client.patch(
        f"/v1/orders/{order_id}/diagnosis",
        headers={"Authorization": f"Bearer {token}"},
        json={"diagnosis": "Centro de carga dañado"},
    )

    assert response.status_code == 200
    assert response.json()["diagnosis"] == "Centro de carga dañado"


def test_mobile_can_apply_allowed_status_action(mobile_client):
    token = _login(mobile_client)
    order_id = _create_mobile_test_order()

    response = mobile_client.post(
        f"/v1/orders/{order_id}/actions",
        headers={"Authorization": f"Bearer {token}"},
        json={"action": "INICIAR REPARACIÓN", "notes": "Autorizado desde móvil"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "EN REPARACIÓN"


def test_mobile_rejects_invalid_status_transition(mobile_client):
    token = _login(mobile_client)
    order_id = _create_mobile_test_order()

    response = mobile_client.post(
        f"/v1/orders/{order_id}/actions",
        headers={"Authorization": f"Bearer {token}"},
        json={"action": "MARCAR LISTO", "notes": "Prueba transición inválida"},
    )

    assert response.status_code == 422
    assert "No se puede cambiar" in response.json()["detail"]


def test_mobile_mutations_require_authentication(mobile_client):
    assert mobile_client.patch(
        "/v1/orders/1/diagnosis",
        json={"diagnosis": "Diagnóstico no autorizado"},
    ).status_code == 401
    assert mobile_client.post(
        "/v1/orders/1/actions",
        json={"action": "INICIAR REPARACIÓN"},
    ).status_code == 401

def test_sync_endpoints_require_authentication(mobile_client):
    assert mobile_client.get("/v1/sync/status").status_code == 401
    assert mobile_client.get("/v1/sync/pull?device_id=phone-a").status_code == 401
    assert mobile_client.post(
        "/v1/sync/push",
        json={"device_id": "phone-a", "events": []},
    ).status_code == 401


def test_sync_push_never_claims_unsupported_mutations_were_applied(mobile_client):
    token = _login(mobile_client)
    response = mobile_client.post(
        "/v1/sync/push",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "device_id": "phone-a",
            "events": [{
                "event_id": "event-1",
                "entity_type": "service_order",
                "entity_id": "1",
                "operation": "upsert",
                "payload": {"status": "ENTREGADO"},
            }],
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["accepted"] == 0
    assert body["rejected"] == 1
    assert body["items"][0]["status"] == "unsupported"


def test_sync_pull_returns_bounded_empty_batch_when_no_events(mobile_client):
    token = _login(mobile_client)
    response = mobile_client.get(
        "/v1/sync/pull?device_id=user-1&limit=10",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["items"] == []


def test_sync_pull_cannot_read_another_device_queue(mobile_client):
    token = _login(mobile_client)
    response = mobile_client.get(
        "/v1/sync/pull?device_id=another-user&limit=10",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 403

def test_malformed_bearer_token_is_rejected(mobile_client):
    response = mobile_client.get(
        "/v1/orders",
        headers={"Authorization": "Bearer not.a.valid.signature"},
    )

    assert response.status_code == 401


def test_disabled_user_cannot_continue_using_existing_token(mobile_client):
    token = _login(mobile_client)
    from app.database.database import get_connection

    connection = get_connection()
    try:
        connection.execute("UPDATE users SET active = 0 WHERE username = ?", ("tecnico",))
        connection.commit()
    finally:
        connection.close()

    response = mobile_client.get(
        "/v1/orders",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "La cuenta no está habilitada para esta sesión."



def test_repeated_mobile_action_with_same_idempotency_key_is_not_applied_twice(mobile_client):
    token = _login(mobile_client)
    order_id = _create_mobile_test_order()
    headers = {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": "offline-event-unique-001",
    }
    payload = {"action": "INICIAR REPARACIÓN", "notes": "Sincronización offline"}

    first = mobile_client.post(
        f"/v1/orders/{order_id}/actions", headers=headers, json=payload
    )
    second = mobile_client.post(
        f"/v1/orders/{order_id}/actions", headers=headers, json=payload
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json() == first.json()


def test_idempotency_key_cannot_be_reused_for_different_action(mobile_client):
    token = _login(mobile_client)
    order_id = _create_mobile_test_order()
    headers = {
        "Authorization": f"Bearer {token}",
        "Idempotency-Key": "offline-event-unique-002",
    }
    first = mobile_client.post(
        f"/v1/orders/{order_id}/actions",
        headers=headers,
        json={"action": "INICIAR REPARACIÓN", "notes": "Primera"},
    )
    second = mobile_client.post(
        f"/v1/orders/{order_id}/actions",
        headers=headers,
        json={"action": "INICIAR DIAGNÓSTICO", "notes": "Otra acción"},
    )

    assert first.status_code == 200
    assert second.status_code == 409


def test_login_registers_and_renews_stable_mobile_device(mobile_client):
    device_id = "A" * 43
    first = mobile_client.post(
        "/v1/auth/login",
        json={
            "username": "tecnico",
            "password": "ClaveSegura-2026!",
            "device_id": device_id,
        },
    )

    assert first.status_code == 200
    device = first.json()["device"]
    assert device["device_id"] == device_id
    assert device["authorized"] is True
    assert device["authorization_days"] == 30
    first_expiry = device["expires_at"]

    second = mobile_client.post(
        "/v1/auth/login",
        json={
            "username": "tecnico",
            "password": "ClaveSegura-2026!",
            "device_id": device_id,
        },
    )

    assert second.status_code == 200
    assert second.json()["device"]["device_id"] == device_id
    assert second.json()["device"]["expires_at"] >= first_expiry


def test_same_mobile_installation_can_be_used_by_multiple_staff_accounts(mobile_client):
    from app.database.database import get_connection

    connection = get_connection()
    try:
        connection.execute(
            """
            INSERT INTO users (username, password_hash, role, active, must_change_password)
            VALUES (?, ?, 'ADMIN', 1, 0)
            """,
            ("admin-prueba", hash_password("OtraClaveSegura-2026!")),
        )
        connection.commit()
    finally:
        connection.close()

    device_id = "B" * 43
    first = mobile_client.post(
        "/v1/auth/login",
        json={"username": "tecnico", "password": "ClaveSegura-2026!", "device_id": device_id},
    )
    second = mobile_client.post(
        "/v1/auth/login",
        json={"username": "admin-prueba", "password": "OtraClaveSegura-2026!", "device_id": device_id},
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["device"]["device_id"] == device_id


def test_login_without_device_id_remains_backward_compatible(mobile_client):
    response = mobile_client.post(
        "/v1/auth/login",
        json={"username": "tecnico", "password": "ClaveSegura-2026!"},
    )

    assert response.status_code == 200
    assert response.json()["device"] is None


def test_device_authorization_expiry_blocks_existing_bearer_token(mobile_client):
    from app.database.database import get_connection

    device_id = "C" * 43
    login = mobile_client.post(
        "/v1/auth/login",
        json={
            "username": "tecnico",
            "password": "ClaveSegura-2026!",
            "device_id": device_id,
        },
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    connection = get_connection()
    try:
        connection.execute(
            "UPDATE mobile_devices SET expires_at = ? WHERE device_id = ?",
            ("2000-01-01T00:00:00+00:00", device_id),
        )
        connection.commit()
    finally:
        connection.close()

    response = mobile_client.get(
        "/v1/orders",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403
    assert "venció o fue revocada" in response.json()["detail"]


def test_revoked_device_cannot_continue_using_existing_token(mobile_client):
    from app.database.database import get_connection

    device_id = "D" * 43
    login = mobile_client.post(
        "/v1/auth/login",
        json={
            "username": "tecnico",
            "password": "ClaveSegura-2026!",
            "device_id": device_id,
        },
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    connection = get_connection()
    try:
        connection.execute(
            "UPDATE mobile_devices SET revoked_at = ? WHERE device_id = ?",
            ("2026-11-01T00:00:00+00:00", device_id),
        )
        connection.commit()
    finally:
        connection.close()

    response = mobile_client.get(
        "/v1/orders",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 403



def test_mobile_lists_clients_without_leaking_internal_notes(mobile_client):
    token = _login(mobile_client)
    from app.database.database import get_connection

    connection = get_connection()
    try:
        connection.execute(
            "INSERT INTO clients (name, phone, notes) VALUES (?, ?, ?)",
            ("Cliente API", "8991112233", "Nota privada"),
        )
        connection.commit()
    finally:
        connection.close()

    response = mobile_client.get(
        "/v1/clients?q=Cliente%20API",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Cliente API"
    assert "notes" not in body["items"][0]


def test_mobile_device_list_does_not_expose_imei_or_password_note(mobile_client):
    token = _login(mobile_client)
    from app.database.database import get_connection

    connection = get_connection()
    try:
        client_id = connection.execute(
            "INSERT INTO clients (name) VALUES (?)", ("Cliente equipo",)
        ).lastrowid
        connection.execute(
            """
            INSERT INTO devices (client_id, brand, model, imei, password_note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (client_id, "Samsung", "A26", "IMEI-SECRETO", "PIN-SECRETO"),
        )
        connection.commit()
    finally:
        connection.close()

    response = mobile_client.get(
        f"/v1/devices?client_id={client_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["model"] == "A26"
    assert "imei" not in item
    assert "password_note" not in item


def test_mobile_order_timeline_returns_status_history(mobile_client):
    token = _login(mobile_client)
    order_id = _create_mobile_test_order()
    from app.database.database import get_connection

    connection = get_connection()
    try:
        connection.execute(
            """
            INSERT INTO service_order_status_history
                (service_order_id, status, changed_by, notes)
            VALUES (?, ?, ?, ?)
            """,
            (order_id, "DIAGNÓSTICO", 1, "Registro de prueba"),
        )
        connection.commit()
    finally:
        connection.close()

    response = mobile_client.get(
        f"/v1/orders/{order_id}/timeline",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["order_id"] == order_id
    assert body["items"]
    assert body["items"][0]["status"] == "DIAGNÓSTICO"


def test_local_printing_endpoints_require_authentication(mobile_client):
    printers = mobile_client.get("/v1/printing/printers")
    jobs = mobile_client.post(
        "/v1/printing/jobs",
        json={"printer_name": "Thermal USB", "lines": ["Prueba"]},
    )

    assert printers.status_code == 401
    assert jobs.status_code == 401


def test_authenticated_mobile_can_query_local_printer_availability(mobile_client):
    token = _login(mobile_client)
    response = mobile_client.get(
        "/v1/printing/printers",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert isinstance(body["available"], bool)
    assert isinstance(body["printers"], list)
    if os.name != "nt":
        assert body["available"] is False
        assert "Windows" in body["reason"]

