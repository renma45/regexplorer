"""Pydantic schema + ReDoS heuristic detector.

The schema acts as the contract between the LLM output and downstream code.
The detector is a deterministic Python oracle that cross-checks the LLM's
ReDoS analysis against well-known vulnerable patterns, so the model can't
silently mark a vulnerable regex as 'safe'.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field

RiskLevel = Literal["safe", "low", "medium", "high"]


class Examples(BaseModel):
    should_match: list[str] = Field(min_length=1)
    should_not_match: list[str] = Field(min_length=1)


class RedosAnalysis(BaseModel):
    risk_level: RiskLevel
    vulnerable_constructs: list[str]
    worst_case_complexity: str
    attack_input_example: str | None = None
    mitigation: str | None = None


class Translation(BaseModel):
    intent: str
    regex: str
    flags: list[str] = Field(default_factory=list)
    explanation: str
    examples: Examples
    redos_analysis: RedosAnalysis
    safer_alternative: str | None = None


# ---- deterministic ReDoS heuristics ----

# Patterns known to cause catastrophic backtracking. We err on the side of
# false positives — the LLM analysis is the primary signal, this is a
# defense-in-depth check.
_NESTED_QUANTIFIER = re.compile(r"\([^()]*[+*][^()]*\)[+*]")
_OVERLAPPING_ALT_UNDER_QUANT = re.compile(r"\([^()]*\|[^()]*\)[+*]")


def heuristic_redos_check(pattern: str) -> dict:
    """Return list of suspect constructs the heuristic finds.

    NOT a proof of vulnerability — the LLM's analysis is the richer signal.
    Used to flag cases where the LLM said 'safe' but heuristics disagree.
    """
    findings: list[str] = []

    if _NESTED_QUANTIFIER.search(pattern):
        findings.append("nested quantifier (e.g. (a+)+)")
    if _OVERLAPPING_ALT_UNDER_QUANT.search(pattern):
        findings.append("alternation under quantifier (e.g. (a|b)+ — verify no overlap)")

    # Try compiling — invalid regex is its own failure mode
    compile_ok = True
    compile_error = None
    try:
        re.compile(pattern)
    except re.error as e:
        compile_ok = False
        compile_error = str(e)

    return {
        "compile_ok": compile_ok,
        "compile_error": compile_error,
        "heuristic_findings": findings,
    }
