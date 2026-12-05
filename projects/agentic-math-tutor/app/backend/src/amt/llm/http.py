"""Minimal HTTP seam for the live provider. Production uses the stdlib; tests inject a fake (agents never call the real API)."""

from __future__ import annotations

import threading
import time
import urllib.error
import urllib.request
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
    """Blocking stdlib client; the provider runs it in a worker thread."""

    def post(self, url: str, headers: dict[str, str], body: bytes, timeout_s: float) -> HttpResponse:
        if not url.startswith("https://"):
            raise HttpError("https_only")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")  # noqa: S310 - https checked above
        # urllib's timeout bounds each socket operation, so a slow-drip response could run far past it. A watchdog closes the
        # response at the total deadline; the blocked read then fails and surfaces as the fixed "transport" error.
        deadline = time.monotonic() + timeout_s
        holder: list[object] = []
        timer = threading.Timer(timeout_s, lambda: [r.close() for r in holder if hasattr(r, "close")])
        timer.daemon = True
        timer.start()
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:  # noqa: S310
                holder.append(resp)
                data = resp.read()
                if time.monotonic() > deadline:
                    raise HttpError("transport")
                return HttpResponse(int(resp.status), data)
        except urllib.error.HTTPError as exc:
            return HttpResponse(int(exc.code), b"")  # the error body is never kept
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            raise HttpError("transport") from None
        finally:
            timer.cancel()
