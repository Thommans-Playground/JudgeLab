"""A connector for Claude through the official `anthropic` SDK (Messages API).

References:
* Messages API request and response:
  https://platform.claude.com/docs/en/api/messages/create
* Errors, including 402 billing and the spend-cap 429:
  https://platform.claude.com/docs/en/api/errors
"""

import time

import anthropic
from anthropic import Anthropic
from anthropic.types import Message

from judgelab.connectors.base import ModelConnector
from judgelab.connectors.credentials import read_secret
from judgelab.connectors.errors import (
    ConnectorAuthError,
    ConnectorError,
    ConnectorQuotaError,
    ConnectorRateLimitError,
    ConnectorRequestError,
    ConnectorResponseError,
    ConnectorUnavailableError,
)
from judgelab.connectors.response import ModelResponse

ANTHROPIC_DEFAULT_BASE_URL = "https://api.anthropic.com"

# HTTP 429 responses that mean "over a spend limit", not "slow down".
QUOTA_ERROR_CODES = {"enforced_spend_limit_reached"}


class AnthropicConnector(ModelConnector):
    """Sends one prompt to a Claude model through the Messages API."""

    provider = "anthropic"
    default_base_url = ANTHROPIC_DEFAULT_BASE_URL

    def __init__(
        self,
        *,
        model: str,
        api_key_env: str,
        base_url: str | None = None,
        timeout_s: float = 300.0,
        max_retries: int = 0,
        max_tokens: int = 16000,
        http_client=None,
    ):
        super().__init__(model=model, base_url=base_url)
        if max_tokens < 1:
            raise ValueError("max_tokens must be atleast 1")
        self.max_tokens = max_tokens
        self._client = Anthropic(
            api_key=read_secret(api_key_env),
            base_url=self.base_url,
            timeout=timeout_s,
            max_retries=max_retries,
            http_client=http_client,
        )

    def generate(self, prompt) -> ModelResponse:
        messages = [{"role": "user", "content": prompt}]
        start = time.perf_counter()
        try:
            message = self._client.messages.create(
                model=self.model, max_tokens=self.max_tokens, messages=messages
            )
        except anthropic.APIError as e:
            raise translate_error(e) from e
        latency_ms = (time.perf_counter() - start) * 1000

        # Make sure the SDK really gave back a Claude message
        if not isinstance(message, Message):
            raise ConnectorResponseError(
                f"expected a chat completion, got {type(message).__name__}"
            )

        request_id = message._request_id

        # A refusal is a normal reply: stop_reason "refusal", with the reason in
        # stop_details.explanation
        refusal = None

        if message.stop_reason == "refusal":
            details = message.stop_details
            refusal = (details.explanation if details else None) or "the model declines to answer"

        # content is a list of blocks, e.g. [{"type": "thinking", ...},
        # {"type": "text", "text": "Paris"}]. Only the text blocks are the answer.
        text_parts = [block.text for block in message.content if block.type == "text"]
        text = None if refusal else ("".join(text_parts) or None)
        if text is None and refusal is None:
            raise ConnectorResponseError(
                f"response has no text and no refusal (stop_reason={message.stop_reason})",
                request_id=request_id,
            )

        usage = message.usage
        return ModelResponse(
            text=text,
            refusal=refusal,
            requested_model=self.model,
            served_model=message.model,
            finish_reason=message.stop_reason or "unknown",
            truncated=message.stop_reason in ("max_tokens", "model_context_window_exceeded"),
            prompt_tokens=usage.input_tokens if usage else None,
            completion_tokens=usage.output_tokens if usage else None,
            request_id=request_id,
            latency_ms=latency_ms,
        )


def translate_error(e: anthropic.APIError) -> ConnectorError:
    """Map the SDK's exception family onto JudgeLab's."""
    if isinstance(e, anthropic.APIConnectionError):  # includes APITimeoutError
        kind = "timed out" if isinstance(e, anthropic.APITimeoutError) else "connection failed"
        return ConnectorUnavailableError(f"request {kind}")
    if isinstance(e, anthropic.APIStatusError):
        status, request_id = e.status_code, e.request_id
        error_type, error_code = _error_type_and_code(e.body)
        label = error_code or error_type
        detail = f"HTTP {status}" + (f" ({label})" if label else "")
        kwargs = {"status_code": status, "request_id": request_id}
        if status in (401, 403):
            return ConnectorAuthError(detail, **kwargs)
        if status == 402 or error_code in QUOTA_ERROR_CODES:
            return ConnectorQuotaError(detail, **kwargs)
        if status == 429:
            return ConnectorRateLimitError(detail, **kwargs)
        if status >= 500 or status in (408, 409):  # includes 529 overloaded
            return ConnectorUnavailableError(detail, **kwargs)
        return ConnectorRequestError(detail, **kwargs)  # noqa: F821
    return ConnectorResponseError(f"unexpected SDK error: {type(e).__name__}")


def _error_type_and_code(body: object) -> tuple[str | None, str | None]:
    """Read error.type and error.details.error_code from an error body, if present."""
    error = body.get("error") if isinstance(body, dict) else None
    if not isinstance(error, dict):
        return None, None
    details = error.get("details")
    code = details.get("error_code") if isinstance(details, dict) else None
    return error.get("type"), code
