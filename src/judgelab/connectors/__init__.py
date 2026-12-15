"""Connectors: adapters that let JudgeLab call foundation models."""

from judgelab.connectors.anthropic_connector import AnthropicConnector
from judgelab.connectors.base import ModelConnector
from judgelab.connectors.errors import (
    ConnectorAuthError,
    ConnectorError,
    ConnectorQuotaError,
    ConnectorRateLimitError,
    ConnectorRequestError,
    ConnectorResponseError,
    ConnectorUnavailableError,
)
from judgelab.connectors.fake import FakeConnector, Refusal
from judgelab.connectors.openai_connector import OpenAIConnector
from judgelab.connectors.response import ModelResponse

__all__ = [
    "ConnectorAuthError",
    "ConnectorError",
    "ConnectorQuotaError",
    "ConnectorRateLimitError",
    "ConnectorRequestError",
    "ConnectorResponseError",
    "ConnectorUnavailableError",
    "ModelResponse",
    "OpenAIConnector",
    "AnthropicConnector",
    "ModelConnector",
    "Refusal",
    "FakeConnector",
]
