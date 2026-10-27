"""UDP broadcast discovery for the eShokFix Mobile API on a trusted LAN."""
from __future__ import annotations

import json
import logging
import socket
import threading

logger = logging.getLogger(__name__)

DISCOVERY_PORT = 45876
DISCOVERY_SERVICE = "eshokfix-discovery"
DISCOVERY_VERSION = 1


def _local_ip_for_peer(peer_ip: str) -> str | None:
    """Return the local interface address used to reach a peer on the LAN."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect((peer_ip, 9))
        address = probe.getsockname()[0]
        if address and not address.startswith("127."):
            return address
        return None
    except OSError:
        return None
    finally:
        probe.close()


def _serve(port: int) -> None:
    server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("0.0.0.0", DISCOVERY_PORT))
        logger.info("eShokFix UDP discovery listening on port %s", DISCOVERY_PORT)
        while True:
            try:
                packet, peer = server.recvfrom(2048)
            except OSError:
                break
            try:
                request = json.loads(packet.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            if not isinstance(request, dict):
                continue
            if (
                request.get("service") != DISCOVERY_SERVICE
                or request.get("action") != "discover"
                or request.get("version") != DISCOVERY_VERSION
            ):
                continue
            host = _local_ip_for_peer(peer[0])
            if not host:
                continue
            response = json.dumps(
                {
                    "service": DISCOVERY_SERVICE,
                    "version": DISCOVERY_VERSION,
                    "host": host,
                    "port": port,
                },
                separators=(",", ":"),
            ).encode("utf-8")
            try:
                server.sendto(response, peer)
            except OSError:
                logger.debug("Could not send UDP discovery response to %s", peer)
    except OSError:
        logger.exception("eShokFix UDP discovery could not start")
    finally:
        server.close()


def start_discovery_server(api_port: int = 8765) -> threading.Thread:
    """Start the LAN discovery responder in a daemon thread."""
    thread = threading.Thread(
        target=_serve,
        args=(api_port,),
        name="eshokfix-udp-discovery",
        daemon=True,
    )
    thread.start()
    return thread
