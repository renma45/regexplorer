"""Tests for regexplorer schema + orchestrator + ReDoS heuristics."""

from __future__ import annotations

import json
from collections.abc import Callable  # noqa: F401  # used by fixture types

import pytest

from regexplorer.core import TranslationError
from regexplorer.schema import Translation, heuristic_redos_check


def make_response_fn(payload):
    def _resp(system: str, user: str) -> str:  # noqa: ARG001
        return json.dumps(payload)
    return _resp


def test_well_formed_translation(make_explorer, good_payload):
    explorer = make_explorer(make_response_fn(good_payload))
    tr, warnings = explorer.translate("US zip code")
    assert isinstance(tr, Translation)
    assert tr.regex == r"\b\d{5}(?:-\d{4})?\b"
    assert tr.redos_analysis.risk_level == "safe"
    assert warnings == []


def test_invalid_json_raises(make_explorer):
    def _bad(system: str, user: str) -> str:  # noqa: ARG001
        return "not json at all"

    explorer = make_explorer(_bad)
    with pytest.raises(TranslationError, match="invalid JSON"):
        explorer.translate("anything")


def test_schema_validation_failure(make_explorer):
    bad = {"intent": "x"}  # missing required fields
    explorer = make_explorer(make_response_fn(bad))
    with pytest.raises(TranslationError, match="schema validation"):
        explorer.translate("anything")


def test_invalid_risk_level_rejected(make_explorer, good_payload):
    payload = json.loads(json.dumps(good_payload))  # deep copy
    payload["redos_analysis"]["risk_level"] = "catastrophic"  # not in Literal
    explorer = make_explorer(make_response_fn(payload))
    with pytest.raises(TranslationError, match="schema validation"):
        explorer.translate("anything")


def test_vulnerable_pattern_passes(make_explorer, vulnerable_payload):
    explorer = make_explorer(make_response_fn(vulnerable_payload))
    tr, warnings = explorer.translate("repeating words")
    assert tr.redos_analysis.risk_level == "high"
    assert tr.safer_alternative is not None
    # LLM correctly identified the vuln, so heuristic warnings should be empty
    # (no disagreement between LLM and heuristic).
    assert warnings == []


def test_heuristic_catches_llm_lying(make_explorer, vulnerable_payload):
    """If LLM says 'safe' but heuristic finds nested quantifiers, warn."""
    payload = json.loads(json.dumps(vulnerable_payload))
    payload["redos_analysis"]["risk_level"] = "safe"
    payload["redos_analysis"]["vulnerable_constructs"] = []
    explorer = make_explorer(make_response_fn(payload))
    tr, warnings = explorer.translate("repeating words")
    assert tr.redos_analysis.risk_level == "safe"
    assert any("heuristics flagged" in w for w in warnings)


def test_heuristic_redos_safe_pattern():
    result = heuristic_redos_check(r"\d{5}")
    assert result["compile_ok"] is True
    assert result["heuristic_findings"] == []


def test_heuristic_redos_nested_quantifier():
    result = heuristic_redos_check(r"(a+)+")
    assert result["compile_ok"] is True
    assert any("nested quantifier" in f for f in result["heuristic_findings"])


def test_heuristic_redos_invalid_pattern():
    result = heuristic_redos_check(r"(a+")
    assert result["compile_ok"] is False
    assert result["compile_error"] is not None


def test_uncompilable_regex_warns(make_explorer, good_payload):
    payload = json.loads(json.dumps(good_payload))
    payload["regex"] = r"(invalid"
    explorer = make_explorer(make_response_fn(payload))
    tr, warnings = explorer.translate("bad regex")
    assert any("does not compile" in w for w in warnings)
