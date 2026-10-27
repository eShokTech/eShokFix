"""Small UDP responder used by the mobile app to find eShokFix on the same LAN.

Discovery reveals only the desktop's LAN address and API port. Authentication is
still required by the HTTP API. Keep this service bound to the local network and
never expose it as an internet-facing discovery protocol.
"""
from __future__ import annotations

import json
import logging
import socket
import threading
from typing import Any

logger = logging.getLogger(__name__)

DISCOVERY_PORT = 45876
SERVICE_NAME = "eshokfix-discovery"
DISCOVERY_REQUEST = {"service": SERVICE_NAME, "action": "discover", "version": 1}


def _local_address_for(peer_ip: str, peer_port: int) -> str:
    """Return the interface address the OS would use to reach a LAN peer."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect((peer_ip, peer_port))
        return str(probe.getsockname()[0])
    finally:
        probe.close()


def build_discovery_response(host: str, api_port: int) -> dict[str, Any]:
    """Pure response builder, kept separate for reliable protocol tests."""
    return {
        "service": SERVICE_NAME,
        "version": 1,
        "host": host,
        "port": int(api_port),
        "scheme": "http",
    }


class LanDiscoveryServer:
    """Answer discovery broadcasts while the desktop API is running."""

    def __init__(self, api_port: int = 8765, discovery_port: int = DISCOVERY_PORT):
        self.api_port = int(api_port)
        self.discovery_port = int(discovery_port)
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._socket: socket.socket | None = None

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.is_running:
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._serve,
            name="eShokFix-LAN-Discovery",
            daemon=True,
        )
        self._thread.start()

    def _serve(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._socket = sock
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("0.0.0.0", self.discovery_port))
            sock.settimeout(0.5)
            logger.info("Descubrimiento LAN activo en UDP %s", self.discovery_port)
            while not self._stop_event.is_set():
                try:
                    payload, peer = sock.recvfrom(2048)
                except socket.timeout:
                    continue
                except OSError:
                    if self._stop_event.is_set():
                        break
                    raise
                try:
                    request = json.loads(payload.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    continue
                if not isinstance(request, dict) or request != DISCOVERY_REQUEST:
                    continue
                try:
                    host = _local_address_for(peer[0], peer[1])
                    response = build_discovery_response(host, self.api_port)
                    sock.sendto(json.dumps(response).encode("utf-8"), peer)
                except OSError:
                    logger.debug("No se pudo responder a descubrimiento LAN de %s", peer[0], exc_info=True)
        except OSError:
            if not self._stop_event.is_set():
                logger.exception("No se pudo iniciar el descubrimiento LAN de eShokFix.")
        finally:
            try:
                sock.close()
            finally:
                self._socket = None

    def stop(self, timeout: float = 2.0) -> None:
        self._stop_event.set()
        sock = self._socket
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=max(0.0, timeout))
        self._thread = None
