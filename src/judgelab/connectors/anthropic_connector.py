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
from judgelab.connectors.errors import ConnectorError, ConnectorResponseError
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

        # Check if it a instance of reply from Claude
        if not isinstance(message, Message):
            raise ConnectorResponseError(
                f"expected a chat completion, got {type(message).__name__}"
            )

        request_id = message._request_id

        """
        "model": "claude-sonnet-5-5",
        "content": [],
        "stop_reason": "refusal",
        "stop_details": { "type": "refusal", "explanation": "..." },
        "usage": { "input_tokens": 20, "output_tokens": 1 }
        """
        # check for refusal
        refusal = None

        if message.stop_reason == "refusal":
            details = message.stop_details
            refusal = (details.explanation if details else None) or "the model declines to answer"

        """
        "model": "claude-sonnet-5-5",
        "content": [
            { "type": "thinking", "thinking": "", "signature": "EqQB..." },
            { "type": "text", "text": "The capital of France " },
            { "type": "text", "text": "is Paris." }
            ],
        "stop_reason": "end_turn",
        """
        text_parts = [block.text for block in message.content if block.type == "text"]
        text = None if refusal else ("".join(text_parts) or None)
        if text is None and refusal is None:
            raise ConnectorResponseError(
                f"response has no text and no refusal (stop_reason={message.stop_reason})",
                request_id=request_id,
            )

        """
        "usage": {
        "input_tokens": 10,
        "output_tokens": 12,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
        "cache_creation": {
            "ephemeral_5m_input_tokens": 0,
            "ephemeral_1h_input_tokens": 0
        },
        "server_tool_use": null,
        "service_tier": "standard"
        }
        """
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
    return ConnectorError("Error")
