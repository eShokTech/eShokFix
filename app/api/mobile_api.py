from __future__ import annotations

import base64
import hashlib
import hmac
import json
import mimetypes
import secrets
import time
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.database.database import get_connection
from app.services.auth_service import authenticate
from app.services.client_service import get_client, search_clients
from app.services.device_service import get_device, search_devices, get_devices_by_client
from app.services.evidence_service import get_service_order_evidence
from app.services.permission_service import has_permission
from app.services.service_order_service import (
    ACTION_CANCEL,
    ACTION_MARK_READY,
    ACTION_REOPEN_DELIVERED,
    ACTION_REQUEST_AUTHORIZATION,
    ACTION_START_DIAGNOSIS,
    ACTION_START_REPAIR,
    apply_service_order_action,
    get_service_order,
    search_service_orders,
    get_service_order_status_history,
)
from app.services.diagnosis_service import save_service_diagnosis


API_VERSION = "v1"
TOKEN_TTL_SECONDS = 12 * 60 * 60
SIGNING_KEY_SETTING = "mobile_api_signing_key"
_idempotency_lock = threading.Lock()


class _NullLock:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False


MOBILE_ORDER_READ_PERMISSIONS = (
    "services.create",
    "services.edit",
    "services.diagnosis.edit",
    "services.evidence.manage",
    "services.mark_ready",
    "services.status.change",
)

app = FastAPI(
    title="eShokFix Mobile API",
    version="1.0.0",
    description="API versionada para integrar la app móvil con eShokFix.",
    docs_url="/api/docs",
    redoc_url=None,
)
_bearer = HTTPBearer(auto_error=False)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=256)
    device_id: str | None = Field(default=None, min_length=32, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")


DEVICE_AUTHORIZATION_DAYS = 30


def _register_or_renew_device(user_id: int, device_id: str) -> dict[str, Any]:
    """Record a stable installation and renew its 30-day authorization lease.

    This is device recognition, not a substitute for the account password or
    for a future commercial license entitlement check.
    """
    now = datetime.now(timezone.utc)
    now_text = now.isoformat()
    expires_text = (now + timedelta(days=DEVICE_AUTHORIZATION_DAYS)).isoformat()
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT revoked_at FROM mobile_devices WHERE device_id = ? AND user_id = ?",
            (device_id, int(user_id)),
        ).fetchone()
        if row is not None and row[0] is not None:
            raise HTTPException(status_code=403, detail="Este dispositivo no está autorizado para esta cuenta.")
        connection.execute(
            """
            INSERT INTO mobile_devices (device_id, user_id, first_seen_at, last_seen_at, expires_at, revoked_at)
            VALUES (?, ?, ?, ?, ?, NULL)
            ON CONFLICT(device_id, user_id) DO UPDATE SET
                last_seen_at = excluded.last_seen_at,
                expires_at = excluded.expires_at
            """,
            (device_id, int(user_id), now_text, now_text, expires_text),
        )
        connection.commit()
        return {"device_id": device_id, "authorized": True,
                "last_seen_at": now_text, "expires_at": expires_text,
                "authorization_days": DEVICE_AUTHORIZATION_DAYS}
    finally:
        connection.close()


def _b64url_encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _get_signing_key() -> bytes:
    """Return a persistent random key stored in the local application settings."""
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT value FROM app_settings WHERE key = ?",
            (SIGNING_KEY_SETTING,),
        ).fetchone()
        if row and row[0]:
            return bytes.fromhex(row[0])

        key_hex = secrets.token_hex(32)
        connection.execute(
            """
            INSERT OR IGNORE INTO app_settings (key, value)
            VALUES (?, ?)
            """,
            (SIGNING_KEY_SETTING, key_hex),
        )
        connection.commit()

        row = connection.execute(
            "SELECT value FROM app_settings WHERE key = ?",
            (SIGNING_KEY_SETTING,),
        ).fetchone()
        if not row or not row[0]:
            raise RuntimeError("No fue posible inicializar la firma de la API.")
        return bytes.fromhex(row[0])
    finally:
        connection.close()


def _issue_token(user_id: int, device_id: str | None = None) -> str:
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": int(user_id),
        "iat": now,
        "exp": now + TOKEN_TTL_SECONDS,
        "jti": secrets.token_urlsafe(12),
        **({"device_id": device_id} if device_id else {}),
    }
    signing_input = (
        f"{_b64url_encode(json.dumps(header, separators=(',', ':')).encode())}."
        f"{_b64url_encode(json.dumps(payload, separators=(',', ':')).encode())}"
    )
    signature = hmac.new(
        _get_signing_key(),
        signing_input.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{signing_input}.{_b64url_encode(signature)}"


def _read_token(token: str) -> dict[str, Any]:
    try:
        header_part, payload_part, signature_part = token.split(".")
        signing_input = f"{header_part}.{payload_part}"
        expected_signature = hmac.new(
            _get_signing_key(),
            signing_input.encode("ascii"),
            hashlib.sha256,
        ).digest()
        supplied_signature = _b64url_decode(signature_part)
        if not hmac.compare_digest(expected_signature, supplied_signature):
            raise ValueError("Firma inválida.")

        header = json.loads(_b64url_decode(header_part))
        payload = json.loads(_b64url_decode(payload_part))
        if header.get("alg") != "HS256" or header.get("typ") != "JWT":
            raise ValueError("Cabecera inválida.")
        if int(payload["exp"]) <= int(time.time()):
            raise ValueError("Token expirado.")
        if int(payload["sub"]) <= 0:
            raise ValueError("Usuario inválido.")
        return payload
    except (ValueError, TypeError, KeyError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión inválida o vencida.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict[str, Any]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Se requiere iniciar sesión.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = _read_token(credentials.credentials)
    connection = get_connection()
    try:
        row = connection.execute(
            """
            SELECT id, username, role, active, must_change_password
            FROM users
            WHERE id = ?
            """,
            (int(payload["sub"]),),
        ).fetchone()
    finally:
        connection.close()

    if row is None or not row[3] or row[4]:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La cuenta no está habilitada para esta sesión.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    device_id = payload.get("device_id")
    if device_id:
        now_text = datetime.now(timezone.utc).isoformat()
        device_connection = get_connection()
        try:
            authorized_device = device_connection.execute(
                """
                SELECT 1 FROM mobile_devices
                WHERE device_id = ? AND user_id = ?
                  AND revoked_at IS NULL AND expires_at > ?
                """,
                (device_id, int(payload["sub"]), now_text),
            ).fetchone()
        finally:
            device_connection.close()
        if authorized_device is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="La autorización de este dispositivo venció o fue revocada. Inicia sesión para renovarla.",
            )

    return {"id": row[0], "username": row[1], "role": row[2]}


def _require_any_permission(user: dict[str, Any], permissions: tuple[str, ...]) -> None:
    if not any(has_permission(user, key) for key in permissions):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu usuario no tiene permiso para consultar expedientes desde la app.",
        )


def _order_summary(order: Any) -> dict[str, Any]:
    return {
        "id": order.id,
        "folio": order.folio,
        "status": order.status,
        "failure_description": order.failure_description or "",
        "technician": order.technician or "",
        "received_at": order.received_at or "",
        "estimated_delivery_at": order.estimated_delivery_at or "",
        "client_name": order.customer_name or "",
    }


def _order_detail(order: Any) -> dict[str, Any]:
    client = get_client(order.client_id) if order.client_id else None
    device = get_device(order.device_id) if order.device_id else None
    result = _order_summary(order)
    result.update({
        "diagnosis": order.diagnosis or "",
        "notes": order.notes or "",
        "customer_phone": (
            order.customer_phone
            or (client.phone if client else "")
            or ""
        ),
        "client": {
            "id": client.id,
            "name": client.name,
            "phone": client.phone or "",
            "whatsapp": client.whatsapp or "",
        } if client else None,
        "device": {
            "id": device.id,
            "brand": device.brand or "",
            "model": device.model or "",
            "color": device.color or "",
            "client_device_number": device.client_device_number,
        } if device else None,
    })
    # Intentionally do not expose the device password note, IMEI, public
    # tracking token, or financial amounts in this first mobile read contract.
    return result


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "eshokfix-mobile-api", "version": API_VERSION}


@app.post("/v1/auth/login")
def login(request: LoginRequest) -> dict[str, Any]:
    user = authenticate(request.username, request.password)
    if user is None:
        # Keep the message identical for unknown users, wrong passwords and
        # disabled accounts to avoid leaking account existence.
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if user.get("must_change_password"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cambia tu contraseña desde eShokFix de escritorio antes de usar la app.",
        )

    device = _register_or_renew_device(user["id"], request.device_id) if request.device_id else None
    token = _issue_token(user["id"], request.device_id)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TOKEN_TTL_SECONDS,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
        },
        "device": device,
    }


@app.get("/v1/auth/me")
def who_am_i(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    return {"id": user["id"], "username": user["username"], "role": user["role"]}


@app.get("/v1/orders")
def list_orders(
    q: str = Query(default="", max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_any_permission(user, MOBILE_ORDER_READ_PERMISSIONS)
    orders = search_service_orders(q.strip())
    total = len(orders)
    start = (page - 1) * page_size
    items = [_order_summary(order) for order in orders[start:start + page_size]]
    return {"items": items, "page": page, "page_size": page_size, "total": total}


@app.get("/v1/orders/{order_id}")
def order_detail(
    order_id: int,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_any_permission(user, MOBILE_ORDER_READ_PERMISSIONS)
    order = get_service_order(order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expediente no encontrado.")
    return _order_detail(order)


@app.get("/v1/orders/{order_id}/evidence")
def order_evidence(
    order_id: int,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_any_permission(user, MOBILE_ORDER_READ_PERMISSIONS)
    order = get_service_order(order_id)
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expediente no encontrado.")

    evidence = get_service_order_evidence(order_id)
    return {
        "order_id": order_id,
        "items": [
            {
                "id": item.id,
                "evidence_type": item.evidence_type or "",
                "description": item.description or "",
                "file_name": Path(item.file_path).name,
                "created_by": item.created_by,
                "created_at": item.created_at or "",
            }
            for item in evidence
        ],
    }




# Clientes y equipos: lecturas móviles reutilizando los servicios de escritorio.
# Los identificadores sensibles (IMEI, IMEI2 y notas de contraseña) se omiten
# de las listas y solo se entregan en un detalle de equipo con permiso explícito.
def _require_client_read(user: dict[str, Any]) -> None:
    _require_any_permission(user, ("clients.create", "clients.edit", "clients.add_device"))


@app.get("/v1/clients")
def list_clients(
    q: str = Query(default="", max_length=120),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_client_read(user)
    clients = search_clients(q.strip())
    total = len(clients)
    start = (page - 1) * page_size
    return {
        "items": [
            {"id": item.id, "client_number": item.client_number,
             "name": item.name, "phone": item.phone or "",
             "whatsapp": item.whatsapp or "", "email": item.email or ""}
            for item in clients[start:start + page_size]
        ],
        "page": page, "page_size": page_size, "total": total,
    }


@app.get("/v1/clients/{client_id}")
def client_detail(
    client_id: int,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_client_read(user)
    client = get_client(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado.")
    devices = get_devices_by_client(client_id)
    return {
        "id": client.id, "client_number": client.client_number,
        "name": client.name, "phone": client.phone or "",
        "whatsapp": client.whatsapp or "", "email": client.email or "",
        "notes": client.notes or "", "is_active": client.is_active,
        "devices": [
            {"id": item.id, "client_device_number": item.client_device_number,
             "brand": item.brand or "", "model": item.model or "",
             "color": item.color or "", "is_active": item.is_active}
            for item in devices
        ],
    }


@app.get("/v1/devices")
def list_devices(
    q: str = Query(default="", max_length=120),
    client_id: int | None = Query(default=None, ge=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_client_read(user)
    devices = get_devices_by_client(client_id) if client_id else search_devices(q.strip())
    if q.strip() and client_id:
        needle = q.strip().casefold()
        devices = [item for item in devices if needle in
                   " ".join((item.brand, item.model, item.color)).casefold()]
    total = len(devices)
    start = (page - 1) * page_size
    return {
        "items": [
            {"id": item.id, "client_id": item.client_id,
             "client_device_number": item.client_device_number,
             "brand": item.brand or "", "model": item.model or "",
             "color": item.color or "", "is_active": item.is_active}
            for item in devices[start:start + page_size]
        ],
        "page": page, "page_size": page_size, "total": total,
    }


@app.get("/v1/devices/{device_id}")
def device_detail(
    device_id: int,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    if not has_permission(user, "clients.add_device"):
        raise HTTPException(status_code=403, detail="No tienes permiso para consultar el detalle del equipo.")
    device = get_device(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Equipo no encontrado.")
    return {
        "id": device.id, "client_id": device.client_id,
        "client_device_number": device.client_device_number,
        "brand": device.brand or "", "model": device.model or "",
        "color": device.color or "", "serial_number": device.serial_number or "",
        "imei": device.imei or "", "imei2": device.imei2 or "",
        "notes": device.notes or "",
        "is_active": device.is_active,
    }


@app.get("/v1/orders/{order_id}/timeline")
def order_timeline(
    order_id: int,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_any_permission(user, MOBILE_ORDER_READ_PERMISSIONS)
    if get_service_order(order_id) is None:
        raise HTTPException(status_code=404, detail="Expediente no encontrado.")
    return {"order_id": order_id, "items": get_service_order_status_history(order_id)}


class DiagnosisUpdateRequest(BaseModel):
    diagnosis: str = Field(min_length=1, max_length=10000)


class ServiceOrderActionRequest(BaseModel):
    action: str = Field(min_length=1, max_length=64)
    notes: str = Field(default="", max_length=2000)


def _cached_idempotent_action(user_id: int, order_id: int, key: str, fingerprint: str):
    """Return a prior response for a repeated queued action key, if present."""
    connection = get_connection()
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS mobile_action_idempotency (
                user_id INTEGER NOT NULL,
                order_id INTEGER NOT NULL,
                idempotency_key TEXT NOT NULL,
                request_fingerprint TEXT NOT NULL,
                response_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, order_id, idempotency_key)
            )
        """)
        row = connection.execute("""
            SELECT request_fingerprint, response_json
            FROM mobile_action_idempotency
            WHERE user_id = ? AND order_id = ? AND idempotency_key = ?
        """, (user_id, order_id, key)).fetchone()
        connection.commit()
        if row is None:
            return None
        if not hmac.compare_digest(str(row[0]), fingerprint):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La clave de idempotencia ya se usó para otra acción.",
            )
        return json.loads(row[1])
    finally:
        connection.close()


def _store_idempotent_action(user_id: int, order_id: int, key: str,
                             fingerprint: str, response: dict[str, Any]) -> None:
    connection = get_connection()
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS mobile_action_idempotency (
                user_id INTEGER NOT NULL,
                order_id INTEGER NOT NULL,
                idempotency_key TEXT NOT NULL,
                request_fingerprint TEXT NOT NULL,
                response_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, order_id, idempotency_key)
            )
        """)
        connection.execute("""
            INSERT OR IGNORE INTO mobile_action_idempotency
                (user_id, order_id, idempotency_key, request_fingerprint, response_json)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, order_id, key, fingerprint,
              json.dumps(response, ensure_ascii=False, separators=(",", ":"))))
        row = connection.execute("""
            SELECT request_fingerprint FROM mobile_action_idempotency
            WHERE user_id = ? AND order_id = ? AND idempotency_key = ?
        """, (user_id, order_id, key)).fetchone()
        connection.commit()
        if row is None or not hmac.compare_digest(str(row[0]), fingerprint):
            raise HTTPException(status_code=409, detail="Conflicto de idempotencia.")
    finally:
        connection.close()


@app.patch("/v1/orders/{order_id}/diagnosis")
def update_order_diagnosis(
    order_id: int,
    request: DiagnosisUpdateRequest,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Update diagnosis through the existing domain service and its rules."""
    if not has_permission(user, "services.diagnosis.edit"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu usuario no tiene permiso para modificar el diagnóstico.",
        )
    if get_service_order(order_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expediente no encontrado.",
        )
    try:
        save_service_diagnosis(order_id, request.diagnosis)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    order = get_service_order(order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expediente no encontrado después de actualizar.",
        )
    return _order_detail(order)


@app.post("/v1/orders/{order_id}/actions")
def perform_order_action(
    order_id: int,
    request: ServiceOrderActionRequest,
    user: dict[str, Any] = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key", min_length=1, max_length=128),
) -> dict[str, Any]:
    """Apply a state transition through the shared business workflow."""
    fingerprint = hashlib.sha256(
        json.dumps({"action": request.action.strip().upper(), "notes": request.notes},
                   ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    required_permissions = {
        ACTION_START_DIAGNOSIS: "services.status.change",
        ACTION_REQUEST_AUTHORIZATION: "services.status.change",
        ACTION_START_REPAIR: "services.status.change",
        ACTION_MARK_READY: "services.mark_ready",
        ACTION_REOPEN_DELIVERED: "services.status.change",
        ACTION_CANCEL: "services.cancel",
    }
    permission = required_permissions.get(request.action.strip().upper())
    if permission is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La acción del expediente no es válida.",
        )
    if not has_permission(user, permission):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu usuario no tiene permiso para ejecutar esta acción.",
        )
    # El proceso de escritorio sirve una sola instancia API. El lock evita que
    # dos peticiones concurrentes del mismo proceso atraviesen simultáneamente
    # la ventana cache->mutación->persistencia de la clave idempotente.
    lock = _idempotency_lock if idempotency_key is not None else _NullLock()
    with lock:
        if idempotency_key is not None:
            cached = _cached_idempotent_action(int(user["id"]), order_id, idempotency_key, fingerprint)
            if cached is not None:
                return cached
        if get_service_order(order_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expediente no encontrado.",
            )
        try:
            apply_service_order_action(
                order_id,
                request.action,
                notes=request.notes,
                changed_by=int(user["id"]),
            )
        except ValueError as exc:
            message = str(exc)
            code = status.HTTP_404_NOT_FOUND if "no existe" in message.lower() else status.HTTP_422_UNPROCESSABLE_ENTITY
            raise HTTPException(status_code=code, detail=message) from exc
        order = get_service_order(order_id)
        if order is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Expediente no encontrado después de actualizar.",
            )
        response = _order_detail(order)
        if idempotency_key is not None:
            _store_idempotent_action(int(user["id"]), order_id, idempotency_key, fingerprint, response)
        return response


class SyncEventRequest(BaseModel):
    event_id: str = Field(min_length=1, max_length=128)
    entity_type: str = Field(min_length=1, max_length=64)
    entity_id: str = Field(min_length=1, max_length=128)
    operation: str = Field(pattern="^(upsert|delete)$")
    payload: dict[str, Any] = Field(default_factory=dict)


class SyncBatchRequest(BaseModel):
    device_id: str = Field(min_length=1, max_length=128)
    events: list[SyncEventRequest] = Field(default_factory=list, max_length=100)


@app.get("/v1/sync/status")
def sync_status(user: dict[str, Any] = Depends(get_current_user)) -> dict[str, Any]:
    _require_any_permission(user, MOBILE_ORDER_READ_PERMISSIONS)
    connection = get_connection()
    try:
        from app.services.sync_service import initialize_sync_schema
        initialize_sync_schema(connection)
        pending = connection.execute(
            "SELECT COUNT(*) FROM sync_outbox WHERE delivered_at IS NULL"
        ).fetchone()[0]
        return {"status": "ready", "pending_server_events": int(pending or 0)}
    finally:
        connection.close()


@app.post("/v1/sync/push")
def sync_push(
    request: SyncBatchRequest,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Accept only a bounded, authenticated batch; never apply arbitrary mutations.

    Domain writes remain disabled until each entity type is connected to its
    permission-checked domain service. This endpoint records the request as
    rejected rather than falsely acknowledging an unapplied business change.
    """
    _require_any_permission(user, MOBILE_ORDER_READ_PERMISSIONS)
    if not request.device_id.strip():
        raise HTTPException(status_code=422, detail="El dispositivo es obligatorio.")
    unsupported = [
        {"event_id": event.event_id, "status": "unsupported",
         "detail": "Este tipo de cambio aún no está conectado a un servicio de negocio."}
        for event in request.events
    ]
    return {
        "accepted": 0,
        "rejected": len(unsupported),
        "items": unsupported,
        "message": "No se aplicaron cambios de negocio; la sincronización de escritura aún está en desarrollo.",
    }


@app.get("/v1/sync/pull")
def sync_pull(
    device_id: str = Query(min_length=1, max_length=128),
    limit: int = Query(default=100, ge=1, le=500),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    """Return server outbox events for the requesting device after auth checks."""
    _require_any_permission(user, MOBILE_ORDER_READ_PERMISSIONS)
    # Until a device-registration table exists, scope reads to a stable
    # identity derived from the authenticated account. Never trust a caller-
    # supplied device_id to select another account's queue.
    expected_device_id = f"user-{user['id']}"
    if device_id != expected_device_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El dispositivo no está registrado para esta cuenta.",
        )
    connection = get_connection()
    try:
        from app.services.sync_service import initialize_sync_schema, pending_events
        initialize_sync_schema(connection)
        events = pending_events(connection, device_id=expected_device_id, limit=limit)
        return {"device_id": expected_device_id, "items": events, "count": len(events)}
    finally:
        connection.close()



@app.get("/v1/orders/{order_id}/evidence/{evidence_id}/file")
def download_order_evidence(
    order_id: int,
    evidence_id: int,
    user: dict[str, Any] = Depends(get_current_user),
) -> FileResponse:
    """Stream an evidence file only when it belongs to the authorized order."""
    _require_any_permission(user, MOBILE_ORDER_READ_PERMISSIONS)
    order = get_service_order(order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expediente no encontrado.",
        )

    item = next(
        (entry for entry in get_service_order_evidence(order_id) if entry.id == evidence_id),
        None,
    )
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La evidencia no pertenece a este expediente o no existe.",
        )

    file_path = Path(item.file_path).expanduser()
    try:
        file_path = file_path.resolve(strict=True)
    except (OSError, RuntimeError):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El archivo de evidencia ya no está disponible.",
        ) from None

    if not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El archivo de evidencia ya no está disponible.",
        )

    media_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
    return FileResponse(
        path=file_path,
        media_type=media_type,
        filename=file_path.name,
        headers={"Cache-Control": "private, no-store"},
    )

# Local Windows printing: authenticated mobile clients only.
PRINT_PERMISSIONS = ("services.create", "pos.sale.create", "pos.ticket.history")


def _require_print_permission(user: dict[str, Any]) -> None:
    if not any(has_permission(user, permission) for permission in PRINT_PERMISSIONS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu usuario no tiene permiso para imprimir tickets.",
        )


class PrintTicketRequest(BaseModel):
    printer_name: str = Field(min_length=1, max_length=256)
    lines: list[str] = Field(min_length=1, max_length=100)
    paper_width: Literal[58, 80] = 80
    cut: bool = True
    document_name: str = Field(default="eShokFix", min_length=1, max_length=128)


@app.get("/v1/printing/status")
def printing_status(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_print_permission(user)
    from app.services.printer_service import enumerate_printers
    result = enumerate_printers()
    return {
        "service": "eShokFix Local Printing",
        "available": bool(result["available"]),
        "printer_count": len(result["printers"]),
        "reason": result["reason"],
    }


@app.get("/v1/printing/printers")
def printing_printers(
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_print_permission(user)
    from app.services.printer_service import enumerate_printers
    return enumerate_printers()


@app.post("/v1/printing/jobs")
def create_print_job(
    request: PrintTicketRequest,
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_print_permission(user)
    from app.services.printer_service import (
        PrinterBackendUnavailable,
        submit_ticket,
    )
    try:
        return submit_ticket(
            request.printer_name,
            request.lines,
            paper_width=request.paper_width,
            cut=request.cut,
            document_name=request.document_name,
        )
    except PrinterBackendUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Windows no pudo enviar el trabajo a la impresora: {exc}",
        ) from exc


@app.get("/v1/printing/jobs/{job_id}")
def printing_job_status(
    job_id: int,
    printer_name: str = Query(min_length=1, max_length=256),
    user: dict[str, Any] = Depends(get_current_user),
) -> dict[str, Any]:
    _require_print_permission(user)
    from app.services.printer_service import (
        PrinterBackendUnavailable,
        get_print_job,
    )
    try:
        return get_print_job(printer_name, job_id)
    except PrinterBackendUnavailable as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"No se pudo consultar el trabajo de impresión: {exc}",
        ) from exc

