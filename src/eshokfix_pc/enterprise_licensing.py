from __future__ import annotations

import base64
import hashlib
import json
import secrets
import time
import uuid
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

import httpx
import keyring
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

PRODUCT_CODE = "eshokfix"
DEFAULT_GATEWAY = "https://desktop-d9pcs95.tail34ef4c.ts.net"
SERVICE = "eShokFix Desktop"
STATE_KEY = "eshokfix.multibranch.license.v1"
INSTALL_KEY = "eshokfix.multibranch.installation_id.v1"
PRIVATE_KEY = "eshokfix.device.identity.private.v1"
SERVER_KEY = "eshokfix.multibranch.server_url.v1"
CUSTOMER_KEY = "eshokfix.multibranch.customer_license_key.v1"


class EnterpriseLicenseError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def utc_timestamp(value: Any) -> datetime:
    if not isinstance(value, str):
        raise EnterpriseLicenseError("App Manager devolvió una fecha inválida.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError
        return parsed.astimezone(UTC)
    except ValueError as exc:
        raise EnterpriseLicenseError("App Manager devolvió una fecha inválida.") from exc


class EnterpriseLicenseManager:
    """Desktop implementation of Mobile's App Manager enterprise lease contract."""

    def __init__(self, gateway_url: str | None = None) -> None:
        saved = keyring.get_password(SERVICE, SERVER_KEY)
        self.gateway_url = self._normalize_url(gateway_url or saved or DEFAULT_GATEWAY)
        self._http = httpx.Client(timeout=httpx.Timeout(20.0), follow_redirects=False)

    @staticmethod
    def _normalize_url(value: str) -> str:
        parsed = urlparse(value.strip())
        if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username or parsed.password:
            raise EnterpriseLicenseError("La dirección de App Manager no es válida.")
        if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise EnterpriseLicenseError("Las conexiones remotas requieren HTTPS.")
        if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
            raise EnterpriseLicenseError("La URL debe contener solamente el dominio y puerto.")
        port = parsed.port
        if parsed.scheme == "http" and port == 8787:
            port = 8788
        netloc = parsed.hostname if port is None else f"{parsed.hostname}:{port}"
        return f"{parsed.scheme}://{netloc}"

    def close(self) -> None:
        self._http.close()

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        if not path.startswith("/api/v1/") or ".." in path:
            raise EnterpriseLicenseError("Ruta de App Manager no permitida.")
        try:
            response = self._http.request(method, self.gateway_url + path, json=body, headers={"Accept": "application/json"})
        except httpx.HTTPError as exc:
            raise EnterpriseLicenseError("No se pudo conectar con eShok App Manager.") from exc
        if 300 <= response.status_code < 400:
            raise EnterpriseLicenseError("App Manager devolvió una redirección no permitida.")
        try:
            data = response.json() if response.content else {}
        except ValueError as exc:
            raise EnterpriseLicenseError("App Manager devolvió una respuesta inválida.") from exc
        if not response.is_success:
            detail = data.get("detail") if isinstance(data, dict) else None
            if isinstance(detail, dict):
                message = detail.get("message") or detail.get("message_es") or detail.get("code")
            else:
                message = detail or (data.get("message") if isinstance(data, dict) else None)
            raise EnterpriseLicenseError(str(message or f"App Manager respondió HTTP {response.status_code}."), response.status_code)
        if not isinstance(data, dict):
            raise EnterpriseLicenseError("App Manager devolvió una respuesta incompleta.")
        return data

    def _installation_id(self) -> str:
        current = keyring.get_password(SERVICE, INSTALL_KEY)
        if current:
            return current
        created = str(uuid.uuid4())
        keyring.set_password(SERVICE, INSTALL_KEY, created)
        return created

    def _device_identity(self) -> tuple[str, str, ec.EllipticCurvePrivateKey]:
        raw = keyring.get_password(SERVICE, PRIVATE_KEY)
        if raw:
            private = serialization.load_pem_private_key(raw.encode(), password=None)
            if not isinstance(private, ec.EllipticCurvePrivateKey):
                raise EnterpriseLicenseError("La identidad local del dispositivo no es válida.")
        else:
            private = ec.generate_private_key(ec.SECP256R1())
            pem = private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
            keyring.set_password(SERVICE, PRIVATE_KEY, pem)
        public_der = private.public_key().public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
        fingerprint = hashlib.sha256(public_der).hexdigest()
        return base64.b64encode(public_der).decode(), fingerprint, private

    def _device_proof(self, installation_id: str, purpose: str) -> dict[str, Any]:
        public_key, _, private = self._device_identity()
        challenge = self._request("POST", "/api/v1/device-identity/challenges", {
            "installation_id": installation_id, "device_public_key": public_key, "purpose": purpose,
        })
        document = challenge.get("signing_document")
        challenge_id = challenge.get("challenge_id")
        if not isinstance(document, dict) or not isinstance(challenge_id, str):
            raise EnterpriseLicenseError("App Manager no devolvió un desafío de identidad válido.")
        signature = private.sign(canonical_json(document), ec.ECDSA(hashes.SHA256()))
        return {
            "device_public_key": public_key,
            "device_challenge_id": challenge_id,
            "device_signature": base64.b64encode(signature).decode(),
            "device_metadata": {"manufacturer": "eShokTech", "model": "Windows PC", "os_version": "Windows", "app_version": "eShokFix Desktop"},
        }

    def _public_key(self) -> tuple[bytes, str]:
        response = self._request("GET", "/api/v1/licensing/public-key")
        encoded, key_id = response.get("public_key"), response.get("key_id")
        if response.get("algorithm") != "Ed25519" or not isinstance(encoded, str) or not isinstance(key_id, str):
            raise EnterpriseLicenseError("App Manager no publicó una clave Ed25519 válida.")
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) != 32 or hashlib.sha256(raw).hexdigest()[:16] != key_id:
            raise EnterpriseLicenseError("La huella de la clave pública de App Manager no coincide.")
        return raw, key_id

    def _verify_lease(self, lease: dict[str, Any], public_key: bytes, key_id: str, fingerprint: str, installation_id: str, allow_expired: bool = False) -> bool:
        try:
            if lease.get("algorithm") != "Ed25519" or lease.get("key_id") != key_id:
                return False
            payload = lease["payload"]
            if payload.get("product") != PRODUCT_CODE or payload.get("device_fingerprint") != fingerprint:
                return False
            if payload.get("installation_id") != installation_id or payload.get("document_type") != "eshok_enterprise_device_lease":
                return False
            expiry = utc_timestamp(payload.get("expires_at"))
            if not allow_expired and expiry <= datetime.now(timezone.utc):
                return False
            signature = base64.urlsafe_b64decode(lease["signature"] + "=" * (-len(lease["signature"]) % 4))
            ed25519.Ed25519PublicKey.from_public_bytes(public_key).verify(signature, canonical_json(payload))
            return True
        except Exception:  # noqa: BLE001
            return False

    def _save_state(self, state: dict[str, Any]) -> None:
        keyring.set_password(SERVICE, STATE_KEY, json.dumps(state, ensure_ascii=False, separators=(",", ":")))
        keyring.set_password(SERVICE, SERVER_KEY, self.gateway_url)

    def restore(self) -> dict[str, Any] | None:
        raw = keyring.get_password(SERVICE, STATE_KEY)
        if not raw:
            return None
        try:
            state = json.loads(raw)
            public_key = base64.b64decode(state["public_key"])
            _, fingerprint, _ = self._device_identity()
            installation_id = self._installation_id()
            if state["fingerprint"] != fingerprint or state["installation_id"] != installation_id:
                return None
            if not self._verify_lease(state["lease"], public_key, state["key_id"], fingerprint, installation_id, True):
                return None
            payload = state["lease"]["payload"]
            if state.get("remote_revoked"):
                return None
            return state
        except (ValueError, KeyError, TypeError, EnterpriseLicenseError):
            return None

    def activate_primary(self, license_key: str, branch_name: str, device_label: str, approval_pin: str) -> dict[str, Any]:
        normalized = license_key.strip().upper()
        if not normalized.startswith("ESHK-") or len(normalized) != 24:
            raise EnterpriseLicenseError("La clave empresarial debe tener formato ESHK-XXXX-XXXX-XXXX-XXXX.")
        if len(approval_pin.strip()) != 6 or not approval_pin.strip().isdigit():
            raise EnterpriseLicenseError("El PIN de aprobación debe contener seis dígitos.")
        public_key, key_id = self._public_key()
        installation_id = self._installation_id()
        _, fingerprint, _ = self._device_identity()
        proof = self._device_proof(installation_id, "primary_activation")
        result = self._request("POST", "/api/v1/licenses/activate-primary", {
            "product_code": PRODUCT_CODE, "license_key": normalized, "installation_id": installation_id,
            "device_label": device_label.strip() or "eShokFix Desktop", "branch_name": branch_name.strip() or "Sucursal principal",
            "recover_existing": False, "approval_pin": approval_pin.strip(), **proof,
        })
        token, lease = result.get("activation_token"), result.get("lease")
        if not isinstance(token, str) or len(token) < 32 or not isinstance(lease, dict):
            raise EnterpriseLicenseError("App Manager no devolvió un lease empresarial válido.")
        if not self._verify_lease(lease, public_key, key_id, fingerprint, installation_id):
            raise EnterpriseLicenseError("La firma del lease no es válida para este dispositivo.")
        state = {"server_url": self.gateway_url, "activation_token": token, "installation_id": installation_id,
                 "fingerprint": fingerprint, "public_key": base64.b64encode(public_key).decode(), "key_id": key_id,
                 "lease": lease, "check_interval_days": int(result.get("check_interval_days", 8)),
                 "last_verified_at": datetime.now(timezone.utc).isoformat(), "remote_revoked": False}
        self._save_state(state)
        keyring.set_password(SERVICE, CUSTOMER_KEY, normalized)
        return state

    def request_secondary_access(self, license_key: str, branch_name: str, device_label: str, on_progress=None, is_cancelled=None) -> dict[str, Any]:\n        normalized = license_key.strip().upper()\n        if not normalized.startswith('ESHK-') or len(normalized) != 24:\n            raise EnterpriseLicenseError('La clave empresarial debe tener formato ESHK-XXXX-XXXX-XXXX-XXXX.')\n        public_key, key_id = self._public_key()\n        installation_id = self._installation_id()\n        _, fingerprint, _ = self._device_identity()\n        proof = self._device_proof(installation_id, 'access_request')\n        request = self._request('POST', '/api/v1/licenses/access-requests', {\n            'product_code': PRODUCT_CODE, 'license_key': normalized, 'installation_id': installation_id,\n            'device_label': device_label.strip() or 'eShokFix Desktop', 'branch_name': branch_name.strip() or 'Sucursal secundaria', **proof,\n        })\n        request_id = request.get('request_id')\n        request_secret = request.get('request_secret')\n        if not isinstance(request_id, str) or not isinstance(request_secret, str) or len(request_secret) < 32:\n            raise EnterpriseLicenseError('App Manager no devolvió una solicitud de acceso válida.')\n        if on_progress:\n            on_progress('Solicitud enviada. Esperando aprobación del dispositivo principal…')\n        deadline = time.monotonic() + 1500\n        while time.monotonic() < deadline:\n            if is_cancelled and is_cancelled():\n                raise EnterpriseLicenseError('Solicitud cancelada. Puedes retomarla desde el dispositivo principal.')\n            time.sleep(3)\n            status = self._request('POST', '/api/v1/licenses/access-requests/' + request_id + '/status', {'request_secret': request_secret})\n            current = status.get('status')\n            if current == 'pending':\n                if on_progress:\n                    on_progress('Solicitud pendiente. El dispositivo principal debe aprobar este equipo.')\n                continue\n            if current in {'rejected', 'expired'}:\n                raise EnterpriseLicenseError('El acceso fue rechazado.' if current == 'rejected' else 'La solicitud de acceso venció.')\n            if current != 'approved':\n                raise EnterpriseLicenseError('App Manager devolvió un estado de aprobación desconocido.')\n            token, lease = status.get('activation_token'), status.get('lease')\n            if not isinstance(token, str) or len(token) < 32 or not isinstance(lease, dict):\n                raise EnterpriseLicenseError('La aprobación no incluyó un lease empresarial válido.')\n            if not self._verify_lease(lease, public_key, key_id, fingerprint, installation_id):\n                raise EnterpriseLicenseError('La firma del lease aprobado no es válida.')\n            state = {'server_url': self.gateway_url, 'activation_token': token, 'installation_id': installation_id,\n                     'fingerprint': fingerprint, 'public_key': base64.b64encode(public_key).decode(), 'key_id': key_id,\n                     'lease': lease, 'check_interval_days': int(status.get('check_interval_days', 8)),\n                     'last_verified_at': datetime.now(timezone.utc).isoformat(), 'remote_revoked': False}\n            self._save_state(state)\n            keyring.set_password(SERVICE, CUSTOMER_KEY, normalized)\n            return state\n        raise EnterpriseLicenseError('La solicitud sigue pendiente de aprobación. Vuelve a intentarlo más tarde.')\n    def verify_online(self) -> dict[str, Any]:
        state = self.restore()
        if state is None:
            raise EnterpriseLicenseError("No existe una licencia empresarial válida en este equipo.")
        _, fingerprint, _ = self._device_identity()
        proof = self._device_proof(state["installation_id"], "device_validation")
        try:
            response = self._request("POST", "/api/v1/licenses/verify", {
                "activation_token": state["activation_token"], "installation_id": state["installation_id"], **proof,
            })
        except EnterpriseLicenseError as error:
            message = str(error).upper()
            if error.status_code in {401, 403} or any(term in message for term in ("REVOK", "REVOC", "EXPIRED", "DISABLED", "NOT_AUTHORIZED")):
                state["remote_revoked"] = True
                self._save_state(state)
            raise
        lease = response.get("lease")
        if not isinstance(lease, dict) or not self._verify_lease(lease, base64.b64decode(state["public_key"]), state["key_id"], fingerprint, state["installation_id"]):
            raise EnterpriseLicenseError("App Manager devolvió un lease inválido.")
        state["lease"] = lease
        state["last_verified_at"] = datetime.now(timezone.utc).isoformat()
        self._save_state(state)
        return state

    def authorization(self) -> tuple[bool, str, dict[str, Any] | None]:
        state = self.restore()
        if state is None:
            return False, "Este equipo necesita activación empresarial.", None
        if state.get("remote_revoked"):
            return False, "App Manager revocó la autorización de este equipo.", state
        payload = state["lease"]["payload"]
        expiry = utc_timestamp(payload["expires_at"])
        if expiry <= datetime.now(timezone.utc):
            return False, "El lease de este equipo venció. Conecta con App Manager.", state
        return True, "Autorización empresarial vigente.", state
