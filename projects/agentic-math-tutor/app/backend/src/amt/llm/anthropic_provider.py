"""Anthropic provider behind the LLMProvider interface (ADR-0002), enabled by AMT_PROVIDER=live.

One call per tutoring turn: system prompt plus the student's current message, structured JSON back (`output_config.format`).
No conversation history is kept or sent (no transcript, minors-privacy). Every call passes the spend guard first; any failure
returns a coded status, never an exception with content. The API key lives only in a private attribute and is sent only in the
`x-api-key` header.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

from amt.llm.http import HttpClient, HttpError
from amt.llm.mock import tokenize
from amt.llm.schema import REPLY_JSON_SCHEMA
from amt.llm.spend import GLOBAL_CAP, OK, SESSION_CAP, SpendGuard

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
DEFAULT_MODEL = "claude-sonnet-5-5"
MAX_OUTPUT_TOKENS = 1500
CHARS_PER_TOKEN_ESTIMATE = 2  # conservative for Hebrew; only sizes the worst-case reservation

# Completion statuses
DONE = "ok"
CAPPED_SESSION = SESSION_CAP
CAPPED_GLOBAL = GLOBAL_CAP
FAILED = "error"


@dataclass(frozen=True)
class Completion:
    status: str  # ok | session_cap | global_cap | error
    text: str = ""
    tokens: int = 0  # in + out, a count only
    cost_usd: float = 0.0
    error_code: str = ""  # fixed code, never a body or message


class AnthropicProvider:
    is_scripted = False

    def __init__(
        self,
        api_key: str,
        http: HttpClient,
        guard: SpendGuard,
        model: str = DEFAULT_MODEL,
        timeout_s: float = 20.0,
        api_url: str = API_URL,
    ) -> None:
        self.__key = api_key
        self._http, self.guard, self.model = http, guard, model
        self._timeout, self._url = timeout_s, api_url

    def __repr__(self) -> str:
        return f"AnthropicProvider(model={self.model!r})"  # never the key

    # ---- LLMProvider surface: scripted openings belong to the mock scenario book; this provider only paces text ----------
    def opening(self, lang: str) -> str:
        raise NotImplementedError("openings come from the scenario book, not the live model")

    def stream_reply(self, turn_index: int, lang: str) -> AsyncIterator[str]:
        raise NotImplementedError("replies come from the scenario book or complete()")

    async def stream_text(self, text: str) -> AsyncIterator[str]:
        for tok in tokenize(text):
            yield tok

    # ---- the model call ---------------------------------------------------------------------------------------------
    def _request_body(self, system: str, user: str) -> dict[str, Any]:
        return {
            "model": self.model,
            "max_tokens": MAX_OUTPUT_TOKENS,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "output_config": {
                "effort": "low",
                "format": {"type": "json_schema", "schema": REPLY_JSON_SCHEMA},
            },
        }

    async def complete(self, session_key: str, system: str, user: str) -> Completion:
        est_in = (len(system) + len(user)) // CHARS_PER_TOKEN_ESTIMATE + 50
        status, res = self.guard.reserve(session_key, est_in, MAX_OUTPUT_TOKENS)
        if status != OK or res is None:
            return Completion(status)  # no call is made once a cap is reached
        body = json.dumps(self._request_body(system, user)).encode()
        headers = {
            "x-api-key": self.__key,
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        }
        try:
            resp = await asyncio.to_thread(self._http.post, self._url, headers, body, self._timeout)
        except HttpError:
            self.guard.release(res, charge=True)  # a timeout may still have been billed: keep the reservation
            return Completion(FAILED, error_code="transport")
        except Exception:  # noqa: BLE001 - nothing from the exception may reach a log
            self.guard.release(res, charge=True)
            return Completion(FAILED, error_code="unexpected")
        if resp.status != 200:
            self.guard.release(res, charge=False)
            return Completion(FAILED, error_code=f"http_{resp.status}")
        try:
            doc = json.loads(resp.body)
            usage = doc["usage"]
            tin, tout = int(usage["input_tokens"]), int(usage["output_tokens"])
        except (ValueError, KeyError, TypeError):
            self.guard.release(res, charge=True)
            return Completion(FAILED, error_code="bad_response")
        self.guard.settle(res, tin, tout)
        cost = self.guard.limits.cost(tin, tout)
        if doc.get("stop_reason") in ("refusal", "max_tokens"):
            return Completion(FAILED, tokens=tin + tout, cost_usd=cost, error_code=str(doc["stop_reason"]))
        text = "".join(
            b.get("text", "")
            for b in doc.get("content", [])
            if isinstance(b, dict) and b.get("type") == "text"
        )
        return Completion(DONE, text=text, tokens=tin + tout, cost_usd=cost)
