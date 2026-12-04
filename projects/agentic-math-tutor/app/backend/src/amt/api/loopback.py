"""Defense in depth for D-S1-01: even if something starts the app on a non-loopback address, refuse remote clients."""

from __future__ import annotations

from starlette.types import ASGIApp, Receive, Scope, Send

ALLOWED_CLIENTS = {
    "127.0.0.1",
    "::1",
    "localhost",
    "testclient",
}  # "testclient" is Starlette's in-process client


class LoopbackOnly:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in {"http", "websocket"}:
            client = scope.get("client")
            if client is None or client[0] not in ALLOWED_CLIENTS:
                if scope["type"] == "http":
                    await send(
                        {"type": "http.response.start", "status": 403, "headers": [(b"content-length", b"0")]}
                    )
                    await send({"type": "http.response.body", "body": b""})
                else:
                    await send({"type": "websocket.close", "code": 1008})
                return
        await self.app(scope, receive, send)
