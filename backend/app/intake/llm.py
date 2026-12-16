"""Minimal Groq chat-completions client (OpenAI-compatible API). Backend only: the key never leaves here."""

from __future__ import annotations

import ssl
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import httpx

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
#: Groq model id. gpt-oss-120b is used because Groq's Llama models need an enterprise contract
#: (no public price), and this one supports strict JSON-schema output.
INTAKE_MODEL_API_ID = "openai/gpt-oss-120b"
#: Same model in our pricing catalogue, so the spend cap uses the cited list price.
INTAKE_MODEL_CATALOG_ID = "gpt-oss-120b"
MAX_COMPLETION_TOKENS = 3_000
TIMEOUT_SECONDS = 15.0

FailureKind = Literal["timeout", "upstream", "refused", "invalid_output"]


class LLMError(Exception):
    def __init__(self, kind: FailureKind, message: str, *, may_have_billed: bool) -> None:
        super().__init__(message)
        self.kind = kind
        self.may_have_billed = may_have_billed


@dataclass(frozen=True)
class Completion:
    content: str
    prompt_tokens: int
    completion_tokens: int


class LLMClient(Protocol):
    def complete(self, system: str, user: str, schema: dict[str, Any]) -> Completion: ...


class GroqClient:
    def __init__(self, api_key: str, *, system_certs: bool = False) -> None:
        self._api_key = api_key
        self._verify: ssl.SSLContext | bool = ssl.create_default_context() if system_certs else True

    def complete(self, system: str, user: str, schema: dict[str, Any]) -> Completion:
        body = {
            "model": INTAKE_MODEL_API_ID,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "workload_lines", "strict": True, "schema": schema},
            },
            "reasoning_effort": "low",
            "temperature": 0,
            "max_completion_tokens": MAX_COMPLETION_TOKENS,
        }
        try:
            response = httpx.post(
                GROQ_URL,
                json=body,
                headers={"Authorization": f"Bearer {self._api_key}"},
                timeout=TIMEOUT_SECONDS,
                verify=self._verify,
            )
        except httpx.TimeoutException as exc:
            raise LLMError("timeout", "The AI service timed out.", may_have_billed=True) from exc
        except httpx.HTTPError as exc:
            raise LLMError("upstream", "Could not reach the AI service.", may_have_billed=False) from exc
        if response.status_code == 429:
            raise LLMError("refused", "The AI service is at its rate limit.", may_have_billed=False)
        if response.status_code == 400 and _error_code(response) == "json_validate_failed":
            # Groq checks the schema after generating, so the tokens were produced (and billed).
            raise LLMError("invalid_output", "The AI reply broke the schema.", may_have_billed=True)
        if response.status_code != 200:
            raise LLMError(
                "upstream", f"The AI service returned {response.status_code}.", may_have_billed=False
            )
        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage") or {}
            return Completion(
                content=content if isinstance(content, str) else "",
                prompt_tokens=int(usage.get("prompt_tokens", 0)),
                completion_tokens=int(usage.get("completion_tokens", 0)),
            )
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError(
                "upstream", "The AI service sent a malformed reply.", may_have_billed=True
            ) from exc


def _error_code(response: httpx.Response) -> str | None:
    try:
        error = response.json().get("error") or {}
    except ValueError:
        return None
    code = error.get("code") if isinstance(error, dict) else None
    return code if isinstance(code, str) else None
