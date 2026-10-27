from __future__ import annotations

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

