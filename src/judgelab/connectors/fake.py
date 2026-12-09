"""A scripted connector for tests: no network, no key, fully deterministic."""

from collections.abc import Mapping
from dataclasses import dataclass

from judgelab.connectors.base import ModelConnector
from judgelab.connectors.errors import ConnectorError, ConnectorRequestError
from judgelab.connectors.response import ModelResponse


@dataclass(frozen=True)
class Refusal:
    """A scripted refusal: the fake model declines to answer."""

    message: str


Reply = str | Refusal | ConnectorError


class FakeConnector(ModelConnector):
    """Answers prompts from a script and records every prompt it receives.

    Each scripted reply is either the answer text, a Refusal, or a
    ConnectorError to raise. Prompts that are not in the script get
    `default`; without a default they raise ConnectorRequestError, so a test
    that sends an unexpected prompt fails loudly.
    """

    provider = "fake"

    def __init__(
        self,
        *,
        model: str = "fake-model",
        replies: Mapping[str, Reply] | None = None,
        default: Reply | None = None,
    ) -> None:
        super().__init__(model=model)
        self.replies = dict(replies or {})
        self.default = default
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> ModelResponse:
        self.prompts.append(prompt)
        reply = self.replies.get(prompt, self.default)
        if reply is None:
            raise ConnectorRequestError(f"fake connector has no reply for prompt {prompt!r}")
        if isinstance(reply, ConnectorError):
            raise reply
        refused = isinstance(reply, Refusal)
        return ModelResponse(
            text=None if refused else reply,
            refusal=reply.message if refused else None,
            requested_model=self.model,
            served_model=self.model,
            finish_reason="refusal" if refused else "stop",
            truncated=False,
            prompt_tokens=len(prompt.split()),
            completion_tokens=0 if refused else len(reply.split()),
            request_id=f"fake-{len(self.prompts)}",
            latency_ms=0.0,
        )
