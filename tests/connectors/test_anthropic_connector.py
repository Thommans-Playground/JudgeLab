"""AnthropicConnector tests against a fake HTTP server (httpx2.MockTransport)."""

import httpx2
import pytest

from judgelab.connectors import AnthropicConnector

KEY_ENV = "JUDGELAB_TEST_ANTHROPIC_KEY"
SECRET = "sk-ant-test-SECRET-5678"


def message(*blocks, stop="end_turn", stop_details=None):
    body = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-served-2026",
        "content": list(blocks),
        "stop_reason": stop,
        "stop_sequence": None,
        "usage": {"input_tokens": 20, "output_tokens": 5},
    }
    if stop_details:
        body["stop_details"] = stop_details
    return body


def text(value):
    return {"type": "text", "text": value}


THINKING = {"type": "thinking", "thinking": "", "signature": "sig"}


def server(status=200, *, body=None, raises=None, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        if raises:
            raise raises(request)
        return httpx2.Response(status, json=body, headers={"request-id": "req_anth_1"})

    return httpx2.Client(transport=httpx2.MockTransport(handler))


@pytest.fixture
def connect(monkeypatch):
    monkeypatch.setenv(KEY_ENV, SECRET)

    def make(client, **kwargs):
        return AnthropicConnector(
            model="claude-asked",
            api_key_env=KEY_ENV,
            base_url="http://stub.local",
            http_client=client,
            **kwargs,
        )

    return make


@pytest.mark.acceptance("AC-001-03")
def test_returns_text_skipping_thinking_blocks(connect):
    response = connect(server(body=message(THINKING, text("Par"), text("is")))).generate("hi")
    assert response.text == "Paris"
    assert (response.requested_model, response.served_model) == (
        "claude-asked",
        "claude-served-2026",
    )
    assert (response.finish_reason, response.truncated) == (
        "end_turn",
        False,
    )
    assert (response.prompt_tokens, response.completion_tokens) == (
        20,
        5,
    )
    assert (response.request_id) == ("req_anth_1")


@pytest.mark.acceptance("AC-001-11")
@pytest.mark.parametrize("stop", ["max_tokens", "model_context_window_exceeded"])
def test_length_limits_are_truncated(connect, stop):
    response = connect(server(body=message(text("Par"), stop=stop))).generate("hi")
    assert (response.text, response.finish_reason, response.truncated) == ("Par", stop, True)
