"""Development entry point for the eShokFix mobile API.

The API listens on the LAN interface by default so the Android app can reach it.
Use only on a trusted private network and allow TCP MOBILE_API_PORT plus UDP
45876 through the host firewall. Do not expose this development API publicly;
use a properly secured HTTPS deployment for access outside the local network.
"""
import os

import uvicorn

from app.api.discovery import start_discovery_server


def main() -> None:
    host = os.environ.get("MOBILE_API_HOST", "0.0.0.0").strip() or "0.0.0.0"
    port = int(os.environ.get("MOBILE_API_PORT", "8765"))
    start_discovery_server(port)
    uvicorn.run("app.api.mobile_api:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
