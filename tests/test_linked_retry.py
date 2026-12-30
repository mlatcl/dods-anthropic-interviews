"""Retry 429s on the 07_linked chat call site."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from _compute import linked


class _FakeRateLimit(Exception):
    def __init__(self, message="Rate limit reached. Please try again in 12ms."):
        super().__init__(message)
        self.response = SimpleNamespace(headers={"retry-after": "0"})


def test_chat_create_retries_rate_limit_then_succeeds(monkeypatch):
    monkeypatch.setattr(linked, "_retryable_openai_errors", lambda: (_FakeRateLimit,))
    sleeps = []
    monkeypatch.setattr(linked.time, "sleep", lambda seconds: sleeps.append(seconds))

    calls = {"n": 0}

    class Completions:
        def create(self, **kwargs):
            calls["n"] += 1
            if calls["n"] < 3:
                raise _FakeRateLimit()
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="{}"))])

    client = SimpleNamespace(chat=SimpleNamespace(completions=Completions()))
    response = linked._chat_create_with_retry(client, model="gpt-4o-mini", messages=[])
    assert response.choices[0].message.content == "{}"
    assert calls["n"] == 3
    assert len(sleeps) == 2


def test_chat_create_gives_up_after_retry_budget(monkeypatch):
    monkeypatch.setattr(linked, "_retryable_openai_errors", lambda: (_FakeRateLimit,))
    monkeypatch.setattr(linked.time, "sleep", lambda seconds: None)

    class Completions:
        def create(self, **kwargs):
            raise _FakeRateLimit()

    client = SimpleNamespace(chat=SimpleNamespace(completions=Completions()))
    with pytest.raises(_FakeRateLimit):
        linked._chat_create_with_retry(client, model="gpt-4o-mini", messages=[])


QUOTE = "I trust the advice but I always check it against my own notes."


def _complete_with_link(_messages):
    return (
        '{"links": [{'
        '"benefit": "accessible expert advice",'
        '"concern": "misplaced trust in confident answers",'
        '"link_type": "same_mechanism",'
        '"relationship": "The same help is also a risk.",'
        '"response": "checks notes",'
        '"response_type": "verification",'
        '"basis": "own_experience",'
        f'"evidence": ["{QUOTE}"]'
        "}]}"
    )


def test_extract_linked_one_interview_success():
    result = linked.extract_linked_evaluations(
        interview_id="iv1",
        questions=["What helped?"],
        answers=[QUOTE],
        sections=["better"],
        complete=_complete_with_link,
    )
    assert result["n_links"] == 1
    assert result["n_verified"] == 1
    assert result["links"][0]["link_id"] == "iv1::L0"
    assert result["links"][0]["interview_id"] == "iv1"


def test_extract_linked_empty_links():
    result = linked.extract_linked_evaluations(
        interview_id=["iv2", "iv2"],
        questions=["Q"],
        answers=["No connection here."],
        sections=["worse"],
        complete=lambda _messages: '{"links": []}',
    )
    assert result["n_links"] == 0
    assert result["n_verified"] == 0
    assert result["links"] == []


def test_extract_linked_raises_when_complete_fails():
    def boom(_messages):
        raise _FakeRateLimit()

    with pytest.raises(_FakeRateLimit):
        linked.extract_linked_evaluations(
            interview_id="iv3",
            questions=["Q"],
            answers=["text"],
            sections=["uneasy"],
            complete=boom,
        )


def test_both_prompt_copies_have_the_same_examples():
    from dialogue_interviews import linked as notebook_copy

    examples = linked.prompt_examples()
    assert len(examples) == 4
    assert linked.prompt_examples(notebook_copy.LINKED_PROMPT) == examples
    assert linked.prompt_examples(notebook_copy.LINKED_PROMPT_REPORT) == examples


def test_a_copied_example_is_counted_and_kept_but_a_near_match_is_not():
    example = "quicker journeys to work"
    assert example in linked.prompt_examples()

    def run(benefit):
        reply = json.dumps({"links": [{"benefit": benefit, "concern": "more to check", "evidence": [QUOTE]}]})
        return linked.extract_linked_evaluations(
            interview_id="iv1", questions=["Q"], answers=[QUOTE], sections=["better"], complete=lambda _m: reply
        )

    copied, near = run(example.capitalize()), run(example + " and home")
    assert (copied["n_links"], copied["n_prompt_examples"]) == (1, 1)
    assert (near["n_links"], near["n_prompt_examples"]) == (1, 0)
