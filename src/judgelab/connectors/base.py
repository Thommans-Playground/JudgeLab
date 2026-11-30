from abc import ABC, abstractmethod
from typing import ClassVar

from judgelab.connectors.response import ModelResponse


class ModelConnector(ABC):
    """Sends one prompt to a model and returns a ModelResponse.

    Contract for every subclass:
    * `generate()` returns a ModelResponse whose `text` or `refusal` is set, or
      raises a ConnectorError subclass. No other exception escapes.
    * Configuration comes only from constructor arguments.
    * Secrets never appear in `repr()`, responses or error messages.
    """

    provider: ClassVar[str]
    default_base_url: ClassVar[str | None] = None

    def __init__(self, *, model: str, base_url: str | None = None) -> None:
        if not model.strip():
            raise ValueError("model must not be empty")
        self.model = model
        self.base_url = base_url or self.default_base_url

    @abstractmethod
    def generate(self, prompt: str) -> ModelResponse:
        """Send `prompt` as one user message."""

    def __repr__(self) -> str:
        return f"{type(self).__name__}(model={self.model!r}, base_url={self.base_url!r})"
