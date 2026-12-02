"""The connector contract: every ModelConnector must pass these tests.

To add a connector to the contract, write a factory that returns two
connectors, one that answers PROMPT with "Paris" and one whose call fails,
and add it to FACTORIES.
"""

import httpx2
import pytest

from judgelab.connectors import (
    ConnectorUnavailableError,
    FakeConnector,
    ModelConnector,
    OpenAIConnector,
)
from judgelab.connectors.errors import ConnectorError
from judgelab.connectors.response import ModelResponse

PROMPT = "What is the capital of France?"
SECRET = "sk-contract-SECRET-0000"


def fake_connectors(monkeypatch):
    # monkeypatch is unused, but every factory must be callable the same way.
    answering = FakeConnector(replies={PROMPT: "Paris"})
    failing = FakeConnector(default=ConnectorUnavailableError("fake outage"))
    return answering, failing


def openai_connectors(monkeypatch):
    monkeypatch.setenv("CONTRACT_OPENAI_KEY", SECRET)

    def connector(status, body):
        transport = httpx2.MockTransport(lambda request: httpx2.Response(status, json=body))
        return OpenAIConnector(
            model="gpt-test",
            api_key_env="CONTRACT_OPENAI_KEY",
            base_url="http://stub.local/v1",
            http_client=httpx2.Client(transport=transport),
        )

    answer = {
        "id": "c",
        "object": "chat.completion",
        "created": 0,
        "model": "gpt-test-2026",
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": "Paris"},
            }
        ],
    }
    return connector(200, answer), connector(500, {"error": {"message": "down"}})


FACTORIES = {"fake": fake_connectors, "open_ai": openai_connectors}


@pytest.fixture(params=FACTORIES.values(), ids=FACTORIES.keys())
def connectors(request, monkeypatch):
    return request.param(monkeypatch)


@pytest.mark.acceptance("AC-001-09")
def test_is_a_model_connector(connectors):
    for connector in connectors:
        assert isinstance(connector, ModelConnector)


@pytest.mark.acceptance("AC-001-09")
def test_answers_with_a_model_response(connectors):
    answering, _ = connectors
    response = answering.generate(PROMPT)
    assert isinstance(response, ModelResponse)
    assert response.text == "Paris"
    assert response.requested_model == answering.model
    assert response.served_model
    assert response.finish_reason
    assert response.latency_ms >= 0


@pytest.mark.acceptance("AC-001-09")
def test_failures_are_connector_errors(connectors):
    _, failing = connectors
    with pytest.raises(ConnectorError):
        failing.generate(PROMPT)


@pytest.mark.acceptance("AC-001-09")
def test_repr_names_the_model_and_hides_secrets(connectors):
    for connector in connectors:
        assert connector.model in repr(connector)
        assert SECRET not in repr(connector)


@pytest.mark.acceptance("AC-001-09")
def test_the_port_cannot_be_used_directly():
    with pytest.raises(TypeError):
        ModelConnector(model="m")
