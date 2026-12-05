"""Minimal HTTP seam for the live provider. Production uses the stdlib; tests inject a fake (agents never call the real API)."""

from __future__ import annotations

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
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:  # noqa: S310
                return HttpResponse(int(resp.status), resp.read())
        except urllib.error.HTTPError as exc:
            return HttpResponse(int(exc.code), b"")  # the error body is never kept
        except (urllib.error.URLError, TimeoutError, OSError):
            raise HttpError("transport") from None
