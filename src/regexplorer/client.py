"""OpenAI-compatible client wrapper.

Configured via env vars so the package works against MiMo's hosted endpoint,
a local vLLM server, or any OpenAI-compatible relay without code changes.
"""

from __future__ import annotations

import os

from openai import OpenAI


class RegexplorerClient:
    """Thin OpenAI-compat wrapper. Override `complete` in tests."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
    ) -> None:
        self.api_key = api_key or os.environ.get("REGEXPLORER_API_KEY", "EMPTY")
        self.base_url = base_url or os.environ.get(
            "REGEXPLORER_BASE_URL", "https://api.mimo.xiaomi.com/v1"
        )
        self.model = model or os.environ.get("REGEXPLORER_MODEL", "mimo-v2.5-pro")
        self._sdk = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def complete(self, system: str, user: str, *, seed: int = 42) -> str:
        """Return raw assistant text. Deterministic by default."""
        resp = self._sdk.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0,
            seed=seed,
            response_format={"type": "json_object"},
        )
        return resp.choices[0].message.content or ""
