"""Which door a request came through, and the powers that depend on it.

nginx sets the header on every request, replacing whatever the client sent.
Site administrators have their powers only on requests from the private network.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Iterator
from contextvars import ContextVar

from aiohttp import web

INGRESS_HEADER = "X-Banzai-Ingress"
INTERNAL = "internal"
TAILSCALE = "tailscale"

_ingress: ContextVar[str | None] = ContextVar("ingress", default=None)


def current_ingress() -> str | None:
    return _ingress.get()


@web.middleware
async def ingress_middleware(
    request: web.Request, handler: Callable[[web.Request], Awaitable[web.StreamResponse]]
) -> web.StreamResponse:
    values = request.headers.getall(INGRESS_HEADER, [])
    # A repeated header means that someone else added one: trust neither.
    token = _ingress.set(values[0] if len(values) == 1 else None)
    try:
        return await handler(request)
    finally:
        _ingress.reset(token)


class PrivilegedNames:
    """User names that look like an empty list unless the request came from Tailscale."""

    def __init__(self, names: Iterable[str], *, enforced: bool) -> None:
        self._names = tuple(name.strip() for name in names if name.strip())
        self._enforced = enforced

    @property
    def all_names(self) -> tuple[str, ...]:
        """Every configured name, wherever the request came from."""
        return self._names

    def _visible(self) -> tuple[str, ...]:
        if self._enforced and current_ingress() != TAILSCALE:
            return ()
        return self._names

    def __iter__(self) -> Iterator[str]:
        return iter(self._visible())

    def __contains__(self, name: object) -> bool:
        return name in self._visible()

    def __len__(self) -> int:
        return len(self._visible())


def all_names(names: Iterable[str]) -> tuple[str, ...]:
    return names.all_names if isinstance(names, PrivilegedNames) else tuple(names)
