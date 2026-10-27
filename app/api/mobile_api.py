from __future__ import annotations

import base64
import hashlib
import hmac
import json
import mimetypes
import secrets
import time
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.database.database import get_connection
from app.services.auth_service import authenticate
from app.services.client_service import get_client
from app.services.device_service import get_device
from app.services.evidence_service import get_service_order_evidence
from app.services.permission_service import has_permission
from app.services.service_order_service import (
    get_service_order,
    search_service_orders,
)


API_VERSION = "v1"
TOKEN_TTL_SECONDS = 12 * 60 * 60
SIGNING_KEY_SETTING = "mobile_api_signing_key"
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


def _issue_token(user_id: int) -> str:
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": int(user_id),
        "iat": now,
        "exp": now + TOKEN_TTL_SECONDS,
        "jti": secrets.token_urlsafe(12),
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

    token = _issue_token(user["id"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TOKEN_TTL_SECONDS,
        "user": {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
        },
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
