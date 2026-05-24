"""Orchestrator: combine LLM translation with heuristic cross-check."""

from __future__ import annotations

import json

from pydantic import ValidationError

from regexplorer.client import RegexplorerClient
from regexplorer.prompts import SYSTEM_PROMPT, build_user_prompt
from regexplorer.schema import Translation, heuristic_redos_check


class TranslationError(Exception):
    """Raised when the model returns malformed or invalid output."""


class Regexplorer:
    def __init__(self, client: RegexplorerClient | None = None) -> None:
        self.client = client or RegexplorerClient()

    def translate(self, description: str) -> tuple[Translation, list[str]]:
        """Translate NL to regex with ReDoS analysis.

        Returns (validated_translation, defense_in_depth_warnings).
        Warnings is a list of strings flagging cases where the deterministic
        heuristic disagreed with the LLM's analysis.
        """
        raw = self.client.complete(SYSTEM_PROMPT, build_user_prompt(description))
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            raise TranslationError(f"model returned invalid JSON: {e}") from e

        try:
            tr = Translation.model_validate(data)
        except ValidationError as e:
            raise TranslationError(f"model output failed schema validation: {e}") from e

        warnings: list[str] = []
        check = heuristic_redos_check(tr.regex)
        if not check["compile_ok"]:
            warnings.append(f"regex does not compile: {check['compile_error']}")
        if check["heuristic_findings"] and tr.redos_analysis.risk_level == "safe":
            warnings.append(
                "LLM said 'safe' but heuristics flagged: "
                + "; ".join(check["heuristic_findings"])
            )

        return tr, warnings
