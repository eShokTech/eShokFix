from __future__ import annotations

import base64
import hashlib
import json
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlparse

import httpx
import keyring
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

PRODUCT_CODE = "eshokfix"
TRUSTED_PUBLIC_KEY = "HavTjwX0oZ6cc+i9U6u2oxcKnSjnTx3zW71nEjBMXTc="
SERVER_DEFAULT = "http://127.0.0.1:8787"
STATE_KEY = "eshok.license.state.v1"
INSTALLATION_KEY = "eshok.license.installation_id.v1"
SERVICE_NAME = "eShokFix Desktop"
SERVER_KEY = "eshok.license.server_url.v1"


class LicenseError(RuntimeError):
    pass


def _canonical(document: dict[str, Any]) -> bytes:
    return json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.endswith(("Z", "+00:00")):
        raise LicenseError(f"Marca de tiempo inválida: {field}")
    try:
        return datetime.fromisoformat(value).astimezone(UTC)
    except ValueError as exc:
        raise LicenseError(f"Marca de tiempo inválida: {field}") from exc


class LicenseManager:
    """App Manager client compatible with the eShok Mobile Ed25519 license contract."""

    def __init__(self, server_url: str | None = None) -> None:
        saved_url = keyring.get_password(SERVICE_NAME, SERVER_KEY)
        self.server_url = self._validate_url(server_url or saved_url or SERVER_DEFAULT)
        self.public_key_bytes = base64.b64decode(TRUSTED_PUBLIC_KEY)
        self.public_key = Ed25519PublicKey.from_public_bytes(self.public_key_bytes)
        self.key_id = hashlib.sha256(self.public_key_bytes).hexdigest()[:16]

    @staticmethod
    def _validate_url(value: str) -> str:
        parsed = urlparse(value.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
            raise LicenseError("La dirección del servidor de licencias no es válida.")
        loopback = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        if parsed.scheme != "https" and not loopback:
            raise LicenseError("Las conexiones remotas al servidor de licencias requieren HTTPS.")
        if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
            raise LicenseError("La URL debe contener únicamente el dominio y puerto.")
        return value.rstrip("/")

    def _request(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not path.startswith("/api/v1/") or ".." in path:
            raise LicenseError("Ruta de licencia no permitida.")
        try:
            response = httpx.post(
                self.server_url + path,
                json=payload,
                timeout=8.0,
                follow_redirects=False,
                headers={"Accept": "application/json"},
            )
        except httpx.TimeoutException as exc:
            raise LicenseError("El servidor de licencias agotó el tiempo de espera.") from exc
        except httpx.HTTPError as exc:
            raise LicenseError("No se pudo conectar con App Manager.") from exc
        if 300 <= response.status_code < 400:
            raise LicenseError("El servidor intentó redirigir una solicitud de licencia.")
        try:
            data = response.json()
        except ValueError as exc:
            raise LicenseError("App Manager devolvió una respuesta no válida.") from exc
        if not response.is_success:
            detail = data.get("detail") if isinstance(data, dict) else None
            if isinstance(detail, dict):
                raise LicenseError(str(detail.get("message") or detail.get("code") or "Licencia rechazada."))
            raise LicenseError(str(detail or f"App Manager respondió HTTP {response.status_code}."))
        if not isinstance(data, dict):
            raise LicenseError("Respuesta de licencia incompleta.")
        return data

    def _installation_id(self) -> str:
        existing = keyring.get_password(SERVICE_NAME, INSTALLATION_KEY)
        if existing:
            return existing
        created = str(uuid.uuid4())
        keyring.set_password(SERVICE_NAME, INSTALLATION_KEY, created)
        return created

    def _verify_signature(self, document: dict[str, Any], signature: str) -> bool:
        try:
            self.public_key.verify(base64.b64decode(signature, validate=True), _canonical(document))
            return True
        except (InvalidSignature, ValueError, TypeError):
            return False

    def _verify_artifacts(self, response: dict[str, Any], license_id: str, installation_id: str, activation_id: str) -> dict[str, Any]:
        if response.get("public_key") != TRUSTED_PUBLIC_KEY:
            raise LicenseError("La clave de firma de App Manager no coincide con la clave oficial.")
        document = response.get("license_document")
        signature = response.get("signature")
        receipt = response.get("validation_receipt")
        receipt_signature = response.get("receipt_signature")
        if not all(isinstance(item, dict) for item in (document, receipt)):
            raise LicenseError("Faltan documentos firmados de la licencia.")
        if not isinstance(signature, str) or not isinstance(receipt_signature, str):
            raise LicenseError("Faltan firmas de autorización.")
        if document.get("schema_version") != 1 or document.get("key_id") != self.key_id:
            raise LicenseError("La licencia no utiliza la identidad de firma oficial.")
        if document.get("license_id") != license_id or str(document.get("product_code", "")).lower() != PRODUCT_CODE:
            raise LicenseError("La licencia no corresponde a este producto.")
        if not self._verify_signature(document, signature):
            raise LicenseError("La firma de la licencia no es válida.")
        if receipt.get("schema_version") != 1 or receipt.get("document_type") != "license_validation_receipt":
            raise LicenseError("El comprobante de validación no es válido.")
        if receipt.get("key_id") != self.key_id or receipt.get("license_id") != license_id:
            raise LicenseError("El comprobante no corresponde a esta licencia.")
        if receipt.get("installation_id") != installation_id or receipt.get("activation_id") != activation_id:
            raise LicenseError("El comprobante pertenece a otra instalación.")
        if not self._verify_signature(receipt, receipt_signature):
            raise LicenseError("La firma del comprobante no es válida.")
        validated = _timestamp(receipt.get("validated_at"), "validated_at")
        offline_until = _timestamp(receipt.get("offline_valid_until"), "offline_valid_until")
        server_validated = _timestamp(response.get("server_validated_at"), "server_validated_at")
        response_until = _timestamp(response.get("offline_valid_until"), "offline_valid_until")
        grace = document.get("offline_grace_days")
        if not isinstance(grace, int) or grace < 0 or grace > 30:
            raise LicenseError("El periodo offline de la licencia no es válido.")
        if validated != server_validated or offline_until != response_until or offline_until != validated + timedelta(days=grace):
            raise LicenseError("El plazo de autorización offline no coincide con el documento firmado.")
        if not isinstance(document.get("permissions"), list) or "use" not in document["permissions"]:
            raise LicenseError("La licencia no incluye el permiso de uso.")
        return {
            "schema_version": 1, "license_id": license_id, "installation_id": installation_id,
            "activation_id": activation_id, "activation_token": response.get("activation_token"),
            "license_document": document, "signature": signature,
            "validation_receipt": receipt, "receipt_signature": receipt_signature,
            "server_status": "active", "last_seen_utc": datetime.now(UTC).isoformat(),
        }

    def _save(self, state: dict[str, Any]) -> None:
        keyring.set_password(SERVICE_NAME, STATE_KEY, json.dumps(state, ensure_ascii=False, separators=(",", ":")))

    def _load_verified(self) -> dict[str, Any] | None:
        raw = keyring.get_password(SERVICE_NAME, STATE_KEY)
        if not raw:
            return None
        try:
            state = json.loads(raw)
            if not isinstance(state, dict) or state.get("schema_version") != 1:
                raise LicenseError("El estado local de licencia no es compatible.")
            installation_id = self._installation_id()
            if state.get("installation_id") != installation_id:
                raise LicenseError("La licencia pertenece a otra instalación.")
            doc = state["license_document"]
            receipt = state["validation_receipt"]
            response = {
                "public_key": TRUSTED_PUBLIC_KEY, "license_document": doc, "signature": state["signature"],
                "validation_receipt": receipt, "receipt_signature": state["receipt_signature"],
                "server_validated_at": receipt["validated_at"], "offline_valid_until": receipt["offline_valid_until"],
            }
            verified = self._verify_artifacts(response, state["license_id"], installation_id, state["activation_id"])
            verified["activation_token"] = state["activation_token"]
            verified["server_status"] = state.get("server_status", "active")
            verified["last_seen_utc"] = state.get("last_seen_utc", datetime.now(timezone.utc).isoformat())
            return verified
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise LicenseError("Los datos locales de licencia están incompletos o dañados.") from exc

    def check_local(self) -> tuple[bool, str, dict[str, Any] | None]:
        state = self._load_verified()
        if state is None:
            return False, "Este equipo todavía no tiene una licencia activada.", None
        if state.get("server_status") != "active":
            return False, "App Manager informó que la licencia no está activa.", state
        now = datetime.now(timezone.utc)
        last_seen = _timestamp(state.get("last_seen_utc"), "last_seen_utc")
        if now < last_seen:
            return False, "La fecha del equipo retrocedió. Corrige la fecha y hora.", state
        doc = state["license_document"]
        if now < _timestamp(doc.get("not_before"), "not_before"):
            return False, "La licencia todavía no entra en vigencia.", state
        expires = doc.get("expires_at")
        if expires and now >= _timestamp(expires, "expires_at"):
            return False, "La licencia venció.", state
        offline_until = _timestamp(state["validation_receipt"]["offline_valid_until"], "offline_valid_until")
        if now >= offline_until:
            return False, "Terminó el periodo offline. Conecta con App Manager para validar.", state
        if now > last_seen:
            state["last_seen_utc"] = now.isoformat()
            self._save(state)
        return True, "Licencia válida.", state

    def verify_server(self) -> None:
        nonce = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip("=")
        response = self._request("/api/v1/licensing/challenge", {"nonce": nonce})
        challenge = response.get("challenge")
        if not isinstance(challenge, dict) or response.get("public_key") != TRUSTED_PUBLIC_KEY:
            raise LicenseError("App Manager no pudo demostrar su identidad.")
        if challenge.get("schema_version") != 1 or challenge.get("document_type") != "license_server_challenge" or challenge.get("nonce") != nonce or challenge.get("key_id") != self.key_id:
            raise LicenseError("La prueba de identidad del servidor no coincide.")
        if not self._verify_signature(challenge, str(response.get("signature", ""))):
            raise LicenseError("La firma de identidad de App Manager no es válida.")
        server_time = _timestamp(challenge.get("issued_at"), "issued_at")
        if abs((datetime.now(timezone.utc) - server_time).total_seconds()) > 300:
            raise LicenseError("La hora del equipo no coincide con App Manager.")

    def activate(self, license_key: str) -> dict[str, Any]:
        normalized = "".join(license_key.split()).replace("-", "").upper()
        if len(normalized) != 16:
            raise LicenseError("La clave debe tener formato XXXX-XXXX-XXXX-XXXX.")
        self.verify_server()
        installation_id = self._installation_id()
        response = self._request("/api/v1/licenses/activate", {
            "product_code": PRODUCT_CODE, "license_key": normalized, "installation_id": installation_id,
            "device_label": "eShokFix Desktop",
        })
        license_id = response.get("license_id")
        activation_id = response.get("activation_id")
        if not isinstance(license_id, str) or not isinstance(activation_id, str):
            raise LicenseError("App Manager devolvió una activación incompleta.")
        state = self._verify_artifacts(response, license_id, installation_id, activation_id)
        if not isinstance(state.get("activation_token"), str):
            raise LicenseError("Falta el token de activación.")
        self._save(state)
        keyring.set_password(SERVICE_NAME, SERVER_KEY, self.server_url)
        return state

    def validate_online(self) -> tuple[bool, str]:
        state = self._load_verified()
        if state is None:
            return False, "Primero activa una licencia."
        response = self._request(f"/api/v1/licenses/{state['license_id']}/validate", {"activation_token": state["activation_token"]})
        if response.get("valid") is not True or response.get("status") != "active":
            state["server_status"] = str(response.get("status", "invalid"))
            self._save(state)
            return False, "App Manager informó que la licencia no está activa."
        updated = self._verify_artifacts(response, state["license_id"], state["installation_id"], state["activation_id"])
        updated["activation_token"] = state["activation_token"]
        self._save(updated)
        return True, "Licencia validada en línea."
