"""Address of the site as seen by the current request."""

from __future__ import annotations

from aiohttp import web
from ingress import TAILSCALE, current_ingress
from settings import ADMIN_URI, URI


def site_uri() -> str:
    """The private address on requests from Tailscale, the public one otherwise.

    Always taken from the configuration, never from the Host header.
    """
    if ADMIN_URI and current_ingress() == TAILSCALE:
        return ADMIN_URI
    return URI


async def site_uri_context(_request: web.Request) -> dict[str, str]:
    return {"home": site_uri()}
