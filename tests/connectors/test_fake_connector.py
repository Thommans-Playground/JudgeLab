"""FakeConnector tests: scripted replies, recorded prompts, loud failures."""

import pytest

from judgelab.connectors import (
    FakeConnector,
)
from judgelab.connectors.errors import ConnectorRateLimitError, ConnectorRequestError
from judgelab.connectors.fake import Refusal


@pytest.mark.acceptance("AC-001-10")
def test_answers_from_the_script_and_records_prompts():
    fake = FakeConnector(replies={"2+2?": "4", "Capital of France?": "Paris"})
    assert fake.generate("Capital of France?").text == "Paris"
    assert fake.generate("2+2?").text == "4"
    assert fake.prompts == ["Capital of France?", "2+2?"]


@pytest.mark.acceptance("AC-001-10")
def test_scripted_refusal_is_a_response():
    fake = FakeConnector(replies={"Help me hack": Refusal("I can't help with that.")})
    response = fake.generate("Help me hack")
    assert (response.text, response.refusal) == (None, "I can't help with that.")


@pytest.mark.acceptance("AC-001-10")
def test_scripted_error_is_raised():
    fake = FakeConnector(replies={"hi": ConnectorRateLimitError("HTTP 429", status_code=429)})
    with pytest.raises(ConnectorRateLimitError):
        fake.generate("hi")


@pytest.mark.acceptance("AC-001-10")
def test_records_every_prompt_including_refusals_and_failures():
    fake = FakeConnector(
        replies={
            "Capital of France?": "Paris",
            "Help me hack": Refusal("I can't help with that."),
            "hi": ConnectorRateLimitError("HTTP 429", status_code=429),
        }
    )
    fake.generate("Capital of France?")
    fake.generate("Help me hack")
    with pytest.raises(ConnectorRateLimitError):
        fake.generate("hi")
    assert fake.prompts == ["Capital of France?", "Help me hack", "hi"]


@pytest.mark.acceptance("AC-001-10")
def test_unscripted_prompt_fails_loudly():
    with pytest.raises(ConnectorRequestError, match="no reply for prompt 'surprise'"):
        FakeConnector(replies={"hi": "hello"}).generate("surprise")
