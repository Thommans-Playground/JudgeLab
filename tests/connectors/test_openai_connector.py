"""OpenAIConnector tests against a fake HTTP server (httpx2.MockTransport).

The real `openai` SDK runs unchanged; only the network is replaced.
"""

import json

import httpx2
import pytest

from judgelab.connectors import (
    OpenAIConnector,
)
from judgelab.connectors.errors import (
    ConnectorAuthError,
    ConnectorQuotaError,
    ConnectorRateLimitError,
    ConnectorRequestError,
    ConnectorResponseError,
    ConnectorUnavailableError,
)
from judgelab.connectors.response import ModelResponse

KEY_ENV = "JUDGELAB_TEST_OPENAI_KEY"
SECRET = "sk-test-SECRET-VALUE-1234"


def completion(content="Paris", *, refusal=None, finish="stop", choices=True, usage=True):
    message = {"role": "assistant", "content": content, "refusal": refusal}
    body = {
        "id": "chatcmpl-1",
        "object": "chat.completion",
        "created": 0,
        "model": "served-model-v2",
        "choices": [{"index": 0, "finish_reason": finish, "message": message}] if choices else [],
    }
    if usage:
        body["usage"] = {"prompt_tokens": 12, "completion_tokens": 1, "total_tokens": 13}
    return body


def server(status=200, *, body=None, text=None, raises=None, seen=None):
    """A fake OpenAI server. Records each request in `seen` if given."""

    def handler(request):
        if seen is not None:
            seen.append(request)
        if raises:
            raise raises(request)
        headers = {"x-request-id": "req_1"}
        if text is not None:
            return httpx2.Response(status, text=text, headers=headers)
        return httpx2.Response(status, json=body, headers=headers)

    return httpx2.Client(transport=httpx2.MockTransport(handler))


def error_body(code=None):
    return {"error": {"message": f"Incorrect key: {SECRET[:7]}****", "type": "x", "code": code}}


@pytest.fixture
def connect(monkeypatch):
    monkeypatch.setenv(KEY_ENV, SECRET)

    def make(client, **kwargs):
        return OpenAIConnector(
            model="asked-model",
            api_key_env=KEY_ENV,
            base_url="http://stub.local/v1",
            http_client=client,
            **kwargs,
        )

    return make


# --- construction ---------------------------------------------------------------


@pytest.mark.acceptance("AC-001-01", "AC-001-08")
@pytest.mark.parametrize("value", [None, "", "   "])
def test_missing_key_names_the_variable(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("NOT_SET_ANYWHERE", raising=False)
    else:
        monkeypatch.setenv("NOT_SET_ANYWHERE", value)
    with pytest.raises(ConnectorAuthError, match="NOT_SET_ANYWHERE is not set"):
        OpenAIConnector(model="m", api_key_env="NOT_SET_ANYWHERE")


@pytest.mark.acceptance("AC-001-02")
def test_environment_defaults_have_no_effect(connect, monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "http://somewhere-else.example/v1")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-wrong-key-from-env")
    seen = []
    connect(server(body=completion(), seen=seen)).generate("hi")
    assert str(seen[0].url) == "http://stub.local/v1/chat/completions"
    assert seen[0].headers["authorization"] == f"Bearer {SECRET}"


@pytest.mark.acceptance("AC-001-02")
def test_default_base_url_is_openai(monkeypatch):
    monkeypatch.setenv(KEY_ENV, SECRET)
    monkeypatch.setenv("OPENAI_BASE_URL", "http://somewhere-else.example/v1")
    connector = OpenAIConnector(model="m", api_key_env=KEY_ENV)
    assert connector.base_url == "https://api.openai.com/v1"


@pytest.mark.acceptance("AC-001-08")
def test_repr_shows_model_and_url_only(connect):
    connector = connect(server(body=completion()))
    assert (
        repr(connector) == "OpenAIConnector(model='asked-model', base_url='http://stub.local/v1')"
    )


# --- successful replies --------------------------------------------------------------
@pytest.mark.acceptance("AC-001-03")
def test_returns_answer_and_metadata(connect):
    response = connect(server(body=completion())).generate("Capital of France?")
    assert response == ModelResponse(
        text="Paris",
        refusal=None,
        requested_model="asked-model",
        served_model="served-model-v2",
        finish_reason="stop",
        truncated=False,
        prompt_tokens=12,
        completion_tokens=1,
        request_id="req_1",
        latency_ms=response.latency_ms,
    )
    assert response.latency_ms >= 0


@pytest.mark.acceptance("AC-001-03")
def test_sends_one_user_message(connect):
    seen = []
    connect(server(body=completion(), seen=seen)).generate("hello")
    assert json.loads(seen[0].content) == {
        "model": "asked-model",
        "messages": [{"role": "user", "content": "hello"}],
    }


@pytest.mark.acceptance("AC-001-03")
def test_missing_usage_gives_unknown_token_counts(connect):
    response = connect(server(body=completion(usage=False))).generate("hi")
    assert (response.prompt_tokens, response.completion_tokens) == (None, None)


@pytest.mark.acceptance("AC-001-03", "AC-001-11")
def test_truncated_answer_keeps_its_finish_reason(connect):
    response = connect(server(body=completion("Par", finish="length"))).generate("hi")
    assert (response.text, response.finish_reason, response.truncated) == ("Par", "length", True)


@pytest.mark.acceptance("AC-001-04")
def test_refusal_is_a_response(connect):
    body = completion(None, refusal="I can't help with that.", finish="content_filter")
    response = connect(server(body=body)).generate("hi")
    assert (response.text, response.refusal) == (None, "I can't help with that.")


@pytest.mark.acceptance("AC-001-05")
@pytest.mark.parametrize(
    "client_args, message",
    [
        ({"text": "<html>gateway</html>"}, "expected a chat completion"),
        ({"body": completion(choices=False)}, "no choices"),
        ({"body": completion(None, finish="tool_calls")}, "neither content nor refusal"),
    ],
    ids=["not-json", "no-choices", "no-content"],
)
def test_untrustworthy_replies_raise(connect, client_args, message):
    with pytest.raises(ConnectorResponseError, match=message):
        connect(server(**client_args)).generate("hi")


# --- failures --------------------------------------------------------------------------


@pytest.mark.acceptance("AC-001-06")
@pytest.mark.parametrize(
    "status, code, expected",
    [
        (401, "invalid_api_key", ConnectorAuthError),
        (403, None, ConnectorAuthError),
        (402, None, ConnectorQuotaError),
        (429, "credit_balance_exhausted", ConnectorQuotaError),
        (429, "project_spend_limit_exceeded", ConnectorQuotaError),
        (429, None, ConnectorRateLimitError),
        (429, "slow_down", ConnectorRateLimitError),
        (500, None, ConnectorUnavailableError),
        (503, "server_is_overloaded", ConnectorUnavailableError),
        (400, None, ConnectorRequestError),
        (404, "model_not_found", ConnectorRequestError),
    ],
)
def test_http_errors_are_translated(connect, status, code, expected):
    with pytest.raises(expected) as caught:
        connect(server(status, body=error_body(code))).generate("hi")
    assert caught.value.status_code == status
    assert caught.value.request_id == "req_1"


@pytest.mark.acceptance("AC-001-06")
@pytest.mark.parametrize(
    "exception, message",
    [(httpx2.ReadTimeout, "timed out"), (httpx2.ConnectError, "connection failed")],
)
def test_network_failures_are_unavailable(connect, exception, message):
    client = server(raises=lambda request: exception("boom", request=request))
    with pytest.raises(ConnectorUnavailableError, match=message):
        connect(client).generate("hi")


@pytest.mark.acceptance("AC-001-07")
def test_no_hidden_retries(connect):
    seen = []
    with pytest.raises(ConnectorUnavailableError):
        connect(server(500, body=error_body(), seen=seen)).generate("hi")
    assert len(seen) == 1


@pytest.mark.acceptance("AC-001-08")
def test_errors_never_contain_the_key(connect):
    with pytest.raises(ConnectorAuthError) as caught:
        connect(server(401, body=error_body("invalid_api_key"))).generate("hi")
    assert SECRET[:7] not in str(caught.value)
    assert "invalid_api_key" in str(caught.value)
