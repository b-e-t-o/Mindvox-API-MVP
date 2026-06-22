from __future__ import annotations

import json
import re
import socket
import time
from dataclasses import dataclass
from urllib import error, request

from settings import Settings

LLM_RESPONSE_BYTES_PER_OUTPUT_TOKEN = 16
MIN_LLM_RESPONSE_BYTES = 65536
MINDVOX_USER_AGENT = "Mindvox-API-MVP/0.1"
LLM_RATE_LIMIT_MAX_ATTEMPTS = 8
LLM_RATE_LIMIT_DEFAULT_RETRY_SECONDS = 10.0
LLM_RATE_LIMIT_MAX_RETRY_SECONDS = 240.0


class LLMClientUnavailableError(Exception):
    """Raised when the configured LLM endpoint cannot be reached."""


class LLMClientTimeoutError(Exception):
    """Raised when the configured LLM endpoint times out."""


@dataclass(frozen=True)
class LLMCompletion:
    content: str


class OpenAICompatibleClient:
    def __init__(self, settings: Settings):
        self._settings = settings

    def complete_json(self, *, messages: list[dict[str, str]]) -> LLMCompletion:
        payload = {
            "model": self._settings.llm_model,
            "max_tokens": self._settings.llm_max_output_tokens,
            "messages": messages,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        if self._settings.postprocessing_mode == "local":
            payload["chat_template_kwargs"] = {"enable_thinking": False}

        payload_bytes = json.dumps(payload).encode("utf-8")
        req = request.Request(
            _chat_completions_url(self._settings.llm_base_url),
            data=payload_bytes,
            headers=self._headers(),
            method="POST",
        )

        try:
            response_payload = self._send_with_rate_limit_retry(req)
        except TimeoutError as exc:
            raise LLMClientTimeoutError("LLM request timed out.") from exc
        except socket.timeout as exc:
            raise LLMClientTimeoutError("LLM request timed out.") from exc
        except error.HTTPError as exc:
            if exc.code == 504:
                raise LLMClientTimeoutError("LLM request timed out.") from exc
            raise LLMClientUnavailableError("LLM endpoint returned an error.") from exc
        except error.URLError as exc:
            if isinstance(exc.reason, TimeoutError | socket.timeout):
                raise LLMClientTimeoutError("LLM request timed out.") from exc
            raise LLMClientUnavailableError("LLM endpoint is unavailable.") from exc
        except json.JSONDecodeError as exc:
            raise LLMClientUnavailableError("LLM endpoint returned invalid JSON.") from exc

        try:
            content = response_payload["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMClientUnavailableError("LLM endpoint returned an invalid payload.") from exc

        return LLMCompletion(content=str(content))

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": MINDVOX_USER_AGENT,
        }
        if self._settings.llm_api_key:
            headers["Authorization"] = f"Bearer {self._settings.llm_api_key}"
        return headers

    def _send_with_rate_limit_retry(self, req: request.Request) -> dict:
        last_rate_limit_error: error.HTTPError | None = None
        for attempt in range(1, LLM_RATE_LIMIT_MAX_ATTEMPTS + 1):
            try:
                return self._send(req)
            except error.HTTPError as exc:
                if exc.code != 429 or attempt == LLM_RATE_LIMIT_MAX_ATTEMPTS:
                    raise
                last_rate_limit_error = exc
                time.sleep(_retry_after_seconds(exc))

        raise LLMClientUnavailableError("LLM endpoint returned an error.") from (
            last_rate_limit_error
        )

    def _send(self, req: request.Request) -> dict:
        with request.urlopen(
            req,
            timeout=self._settings.llm_timeout_seconds,
        ) as response:
            max_response_bytes = _max_response_bytes(
                self._settings.llm_max_output_tokens
            )
            response_body = response.read(max_response_bytes + 1)
            if len(response_body) > max_response_bytes:
                raise LLMClientUnavailableError("LLM endpoint returned too much data.")
            return json.loads(response_body.decode("utf-8"))


def _chat_completions_url(base_url: str) -> str:
    return f"{base_url.rstrip('/')}/chat/completions"


def _max_response_bytes(max_output_tokens: int) -> int:
    return max(
        MIN_LLM_RESPONSE_BYTES,
        max_output_tokens * LLM_RESPONSE_BYTES_PER_OUTPUT_TOKEN,
    )


def _retry_after_seconds(exc: error.HTTPError) -> float:
    retry_after_header = exc.headers.get("Retry-After") if exc.headers else None
    if retry_after_header:
        try:
            return min(
                LLM_RATE_LIMIT_MAX_RETRY_SECONDS,
                max(0.0, float(retry_after_header)),
            )
        except ValueError:
            pass

    detail = _http_error_body(exc)
    match = re.search(
        r"try again in\s+(?:(?P<minutes>[0-9.]+)m)?(?P<seconds>[0-9.]+)s",
        detail,
        flags=re.IGNORECASE,
    )
    if match:
        minutes = float(match.group("minutes") or 0.0)
        seconds = float(match.group("seconds") or 0.0)
        return min(
            LLM_RATE_LIMIT_MAX_RETRY_SECONDS,
            max(0.0, minutes * 60.0 + seconds + 1.0),
        )
    return LLM_RATE_LIMIT_DEFAULT_RETRY_SECONDS


def _http_error_body(exc: error.HTTPError) -> str:
    try:
        return exc.read().decode("utf-8", errors="replace")
    except (OSError, ValueError):
        return ""
