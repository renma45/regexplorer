"""Test fixtures: FakeClient subclass."""

from __future__ import annotations

import json
from collections.abc import Callable

import pytest

from regexplorer.client import RegexplorerClient
from regexplorer.core import Regexplorer


class FakeClient(RegexplorerClient):
    """Returns canned responses without hitting the network."""

    def __init__(self, response_fn: Callable[[str, str], str]) -> None:
        self._response_fn = response_fn
        self.api_key = "FAKE"
        self.base_url = "FAKE"
        self.model = "FAKE"

    def complete(self, system: str, user: str, *, seed: int = 42) -> str:  # noqa: ARG002
        return self._response_fn(system, user)


@pytest.fixture
def make_explorer() -> Callable[[Callable[[str, str], str]], Regexplorer]:
    def _factory(response_fn: Callable[[str, str], str]) -> Regexplorer:
        return Regexplorer(client=FakeClient(response_fn))
    return _factory


@pytest.fixture
def good_payload() -> dict:
    return {
        "intent": "match a US-style ZIP code",
        "regex": r"\b\d{5}(?:-\d{4})?\b",
        "flags": [],
        "explanation": "\\b is a word boundary, \\d{5} matches 5 digits, "
                       "(?:-\\d{4})? is an optional 4-digit suffix.",
        "examples": {
            "should_match": ["12345", "12345-6789"],
            "should_not_match": ["1234", "abcde"],
        },
        "redos_analysis": {
            "risk_level": "safe",
            "vulnerable_constructs": [],
            "worst_case_complexity": "O(n)",
            "attack_input_example": None,
            "mitigation": None,
        },
        "safer_alternative": None,
    }


@pytest.fixture
def vulnerable_payload() -> dict:
    return {
        "intent": "match repeating words",
        "regex": r"(\w+\s?)+",
        "flags": [],
        "explanation": "Matches one or more word-and-space groups.",
        "examples": {
            "should_match": ["hello world"],
            "should_not_match": [""],
        },
        "redos_analysis": {
            "risk_level": "high",
            "vulnerable_constructs": ["nested quantifier (\\w+\\s?)+"],
            "worst_case_complexity": "O(2^n)",
            "attack_input_example": "a" * 30 + "!",
            "mitigation": "Use possessive quantifier or atomic group: (?>\\w+\\s?)+",
        },
        "safer_alternative": r"\w+(?:\s\w+)*",
    }


def make_response_fn(payload: dict) -> Callable[[str, str], str]:
    def _resp(system: str, user: str) -> str:  # noqa: ARG001
        return json.dumps(payload)
    return _resp
