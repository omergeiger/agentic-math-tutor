"""Minimal HTTP seam for the live provider. Production uses the stdlib; tests inject a fake (agents never call the real API)."""

from __future__ import annotations

import contextlib
import http.client
import socket
import threading
import time
import urllib.parse
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class HttpResponse:
    status: int
    body: bytes


class HttpError(RuntimeError):
    """Transport failure (DNS, refused, timeout). The message is a fixed code, never a URL, header or body."""


class HttpClient(Protocol):
    def post(self, url: str, headers: dict[str, str], body: bytes, timeout_s: float) -> HttpResponse: ...


class UrllibClient:
    """Blocking stdlib client (http.client); the provider runs it in a worker thread.
    The timeout is a TOTAL deadline over connect, headers and body: every socket operation gets only the time that is left,
    the body is read in chunks, and a watchdog shuts the socket down at the deadline to unblock a stalled read."""

    _conn_cls: type[http.client.HTTPConnection] = (
        http.client.HTTPSConnection
    )  # tests swap in plain HTTP for loopback

    def post(self, url: str, headers: dict[str, str], body: bytes, timeout_s: float) -> HttpResponse:
        if not url.startswith("https://"):
            raise HttpError("https_only")
        deadline = time.monotonic() + timeout_s
        parts = urllib.parse.urlsplit(url)
        conn = self._conn_cls(parts.hostname or "", parts.port, timeout=timeout_s)

        def left() -> float:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise HttpError("transport")
            return remaining

        def expire() -> None:
            sock = conn.sock
            if sock is not None:
                with contextlib.suppress(OSError):
                    sock.shutdown(socket.SHUT_RDWR)

        timer = threading.Timer(timeout_s, expire)
        timer.daemon = True
        timer.start()
        try:
            conn.timeout = left()
            conn.connect()
            conn.sock.settimeout(left())
            path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
            conn.request("POST", path, body=body, headers=headers)
            resp = conn.getresponse()
            status = int(resp.status)
            if status >= 400:
                return HttpResponse(status, b"")  # the error body is never kept
            chunks: list[bytes] = []
            while True:
                conn.sock.settimeout(left())
                chunk = resp.read(8192)
                if not chunk:
                    break
                chunks.append(chunk)
            left()
            return HttpResponse(status, b"".join(chunks))
        except HttpError:
            raise
        except (http.client.HTTPException, TimeoutError, OSError, ValueError, AttributeError):
            raise HttpError("transport") from None  # includes a socket shut down by the watchdog
        finally:
            timer.cancel()
            conn.close()
