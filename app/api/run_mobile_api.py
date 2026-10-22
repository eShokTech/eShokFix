"""Development entry point for the eShokFix mobile API.

By default the API listens only on localhost. Set MOBILE_API_HOST=0.0.0.0
only when access from a trusted LAN is intended and the host firewall is set.
Use a TLS reverse proxy before exposing the API outside a trusted network.
"""
import os

import uvicorn


def main() -> None:
    host = os.environ.get("MOBILE_API_HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = int(os.environ.get("MOBILE_API_PORT", "8765"))
    uvicorn.run("app.api.mobile_api:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
