"""Caller identification for requests forwarded by the local Security Server.

The header is NOT authentication by itself. Restrict the provider connection
with network controls and, preferably, mutual TLS at a trusted gateway.
"""

from ipaddress import ip_address, ip_network

from flask import current_app, request


ALLOWED_AGENCIES = {"akstovan", "taks"}


def get_requesting_agency():
    """Return an authorized agency, or None. Ignore query params and X-Forwarded-For."""
    try:
        peer = ip_address(request.remote_addr or "")
    except ValueError:
        return None

    trusted_peers = current_app.config.get("XROAD_TRUSTED_PROXIES", ())
    if not any(peer in ip_network(value, strict=False) for value in trusted_peers):
        return None

    client_id = request.headers.get("X-Road-Client", "")
    agency = current_app.config.get("XROAD_CLIENT_AGENCIES", {}).get(client_id)
    return agency if agency in ALLOWED_AGENCIES else None
