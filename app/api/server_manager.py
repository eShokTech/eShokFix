"""Manage the mobile API lifecycle alongside the eShokFix desktop app.

The API is bound to the trusted local network by default so phones on the
same LAN can connect. Do not expose this development HTTP service to the
public internet; production deployments need HTTPS and network controls.
"""
from __future__ import annotations

import logging
import os
import threading
from typing import Any

import uvicorn

from app.api.lan_discovery import LanDiscoveryServer

logger = logging.getLogger(__name__)


class MobileApiServer:
    """Run Uvicorn in a background thread and stop it with Desktop."""

    def __init__(self, host: str | None = None, port: int | None = None) -> None:
        self.host = (host or os.environ.get("MOBILE_API_HOST", "0.0.0.0")).strip()
        self.port = int(port or os.environ.get("MOBILE_API_PORT", "8765"))
        self._server: Any | None = None
        self._thread: threading.Thread | None = None
        self._discovery_thread: threading.Thread | None = None
        self._discovery = LanDiscoveryServer(api_port=self.port)

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        """Start once; API failures are logged and must not crash Desktop."""
        if self.is_running:
            return

        config = uvicorn.Config(
            "app.api.mobile_api:app",
            host=self.host,
            port=self.port,
            log_level="warning",
            access_log=False,
            reload=False,
        )
        server = uvicorn.Server(config)
        self._server = server

        def serve() -> None:
            try:
                server.run()
            except Exception:
                logger.exception("No se pudo iniciar la API móvil de eShokFix.")

        self._thread = threading.Thread(
            target=serve,
            name="eShokFix-Mobile-API",
            daemon=True,
        )
        self._thread.start()

        def start_discovery_after_api() -> None:
            # Do not advertise a server that failed to bind its TCP port.
            deadline = threading.Event()
            while not deadline.wait(0.1):
                if server.started:
                    self._discovery.start()
                    logger.info(
                        "API móvil de eShokFix disponible en %s:%s",
                        self.host,
                        self.port,
                    )
                    return
                if not self._thread or not self._thread.is_alive():
                    logger.warning(
                        "No se anuncia eShokFix en la red porque la API no inició."
                    )
                    return

        self._discovery_thread = threading.Thread(
            target=start_discovery_after_api,
            name="eShokFix-Mobile-Discovery-Waiter",
            daemon=True,
        )
        self._discovery_thread.start()
        logger.info("Inicio de API móvil solicitado en %s:%s", self.host, self.port)

    def stop(self, timeout: float = 5.0) -> None:
        """Ask Uvicorn to shut down without blocking Desktop indefinitely."""
        self._discovery.stop()
        server = self._server
        thread = self._thread
        if server is not None:
            server.should_exit = True
        if thread is not None and thread.is_alive():
            thread.join(timeout=max(0.0, timeout))
        discovery_thread = self._discovery_thread
        if discovery_thread is not None and discovery_thread.is_alive():
            discovery_thread.join(timeout=min(max(0.0, timeout), 1.0))
        self._thread = None
        self._discovery_thread = None
        self._server = None
