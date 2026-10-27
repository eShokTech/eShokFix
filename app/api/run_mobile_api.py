"""Entry point for the persistent eShokFix mobile API process.

The Windows startup task runs this module independently of the desktop UI.
Migrations are applied before the API opens the shared database, and LAN
discovery starts only after the HTTP API has bound successfully.
"""
from __future__ import annotations

import logging
import os
import time

from app.api.server_manager import MobileApiServer
from app.database.migrations import run_migrations

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(
        level=os.environ.get("MOBILE_API_LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    run_migrations()
    server = MobileApiServer()
    server.start()
    try:
        while server.is_running:
            time.sleep(0.5)
    except KeyboardInterrupt:
        logger.info("Se solicitó detener la API móvil.")
    finally:
        server.stop()


if __name__ == "__main__":
    main()
