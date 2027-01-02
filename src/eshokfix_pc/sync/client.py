from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import httpx

from eshokfix_pc.enterprise_licensing import EnterpriseLicenseError


class LecturaClient:
    """Authenticated transport for the same Lectura eShok gateway used by Mobile."""

    def __init__(self, base_url: str, activation_token: str, installation_id: str) -> None:
        self.base_url = self._normalize(base_url)
        if not activation_token.strip() or not installation_id.strip():
            raise EnterpriseLicenseError("Lectura necesita una autorización empresarial activa.")
        self.activation_token = activation_token
        self.installation_id = installation_id
        self.http = httpx.Client(timeout=httpx.Timeout(20.0), follow_redirects=False)

    @staticmethod
    def _normalize(value: str) -> str:
        parsed = urlparse(value.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password:
            raise EnterpriseLicenseError("La dirección de Lectura no es válida.")
        if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise EnterpriseLicenseError("Lectura remoto requiere HTTPS.")
        if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
            raise EnterpriseLicenseError("La URL de Lectura no debe incluir rutas ni parámetros.")
        port = parsed.port
        if parsed.scheme == "http" and port == 8787:
            port = 8788
        return f"{parsed.scheme}://{parsed.hostname}" + (f":{port}" if port else "")

    def close(self) -> None:
        self.http.close()

    def _post(self, route: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not route.startswith("/api/v1/lectura/"):
            raise EnterpriseLicenseError("Ruta Lectura no permitida.")
        body = {
            "activation_token": self.activation_token,
            "installation_id": self.installation_id,
            **payload,
        }
        try:
            response = self.http.post(self.base_url + route, json=body, headers={"Accept": "application/json"})
        except httpx.HTTPError as exc:
            raise EnterpriseLicenseError("No se pudo conectar con Lectura eShok.") from exc
        if 300 <= response.status_code < 400:
            raise EnterpriseLicenseError("Lectura devolvió una redirección no permitida.")
        try:
            data = response.json() if response.content else {}
        except ValueError as exc:
            raise EnterpriseLicenseError("Lectura devolvió una respuesta inválida.") from exc
        if not response.is_success:
            detail = data.get("detail") if isinstance(data, dict) else None
            if isinstance(detail, dict):
                message = detail.get("message") or detail.get("code")
            else:
                message = detail
            raise EnterpriseLicenseError(str(message or f"Lectura respondió HTTP {response.status_code}."))
        if not isinstance(data, dict):
            raise EnterpriseLicenseError("Lectura devolvió una respuesta incompleta.")
        if data.get("revoked") is True or data.get("device_revoked") is True or data.get("license_revoked") is True:
            raise EnterpriseLicenseError("App Manager revocó la autorización de este dispositivo.")
        return data

    def status(self) -> dict[str, Any]:
        return self._post("/api/v1/lectura/status", {})

    def push_operation(self, operation: dict[str, Any]) -> dict[str, Any]:
        return self._post("/api/v1/lectura/operations", {"operation": operation})

    def pull_changes(self, after: int = 0, limit: int = 200) -> dict[str, Any]:
        if after < 0 or not 1 <= limit <= 500:
            raise ValueError("Cursor o tamaño de página no válido.")
        return self._post("/api/v1/lectura/changes", {"after": after, "limit": limit})
