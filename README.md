# regexplorer

[![CI](https://github.com/renma45/regexplorer/actions/workflows/ci.yml/badge.svg)](https://github.com/renma45/regexplorer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

Natural-language to regex translator with **ReDoS safety reasoning**, powered by Xiaomi MiMo's reasoning models.

Most NL-to-regex tools stop at "here's your pattern." regexplorer goes further: MiMo reasons through the regex's backtracking behavior and flags catastrophic-backtracking risks (ReDoS) before they hit production. Output is a Pydantic-validated card with the pattern, intent, explanation, match examples, ReDoS risk level, and a safer rewrite when applicable.

## Why MiMo

ReDoS analysis is a reasoning task, not a pattern-match task:

- **Nested quantifiers** like `(a+)+` are obvious — but `([^"]+)+"` is the same trap and harder to spot.
- **Overlapping alternation under a quantifier** — `(a|ab)+` blows up on `aaaaa...!`. Detecting this requires reasoning about which alternatives can match the same prefix.
- **Worst-case input synthesis** — the model has to imagine an adversarial string that triggers exponential paths through the NFA.

Tools like `safe-regex` use brittle character heuristics; static analyzers like `regexploit` use NFA simulation but miss high-level intent. MiMo combines both: it reads the pattern AND the user's stated intent, reasons about backtracking, and proposes a semantically-equivalent but linear-time rewrite.

## Defense in depth

The LLM's analysis is the primary signal. A deterministic Python heuristic in `schema.heuristic_redos_check` cross-checks it: if MiMo claims "safe" but our heuristic finds nested quantifiers, the discrepancy surfaces as a warning. This catches model drift and silent regressions on production patterns.

## Install

```bash
pip install regexplorer
```

## Configure

```bash
export REGEXPLORER_API_KEY="your-mimo-key"
export REGEXPLORER_BASE_URL="https://api.mimo.xiaomi.com/v1"  # default
export REGEXPLORER_MODEL="mimo-v2.5-pro"                       # default
```

Any OpenAI-compatible endpoint works: local vLLM, OpenRouter, llama.cpp server, etc.

## Use

```bash
regexplorer "match an email address but reject quoted local parts"
```

Sample output:

```
╭─────────────────────────────── Regex ───────────────────────────────╮
│ \b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b                  │
╰─────────────────────────────────────────────────────────────────────╯

Intent: match an email address but reject quoted local parts
Flags: (none)

╭─ Explanation ────────────────────────────────────────────────────────
│ \b is a word boundary. [A-Za-z0-9._%+-]+ matches the local part
│ without quotes. @ is literal. [A-Za-z0-9.-]+ matches the domain.
│ \. matches a literal dot. [A-Za-z]{2,} matches the TLD.
╰──────────────────────────────────────────────────────────────────────

         ReDoS Analysis
┌────────────────────────┬─────────────┐
│ Field                  │ Value       │
├────────────────────────┼─────────────┤
│ Risk                   │ safe        │
│ Worst-case             │ O(n)        │
│ Vulnerable constructs  │ (none)      │
└────────────────────────┴─────────────┘
```

## How it compares

| Tool | NL input | ReDoS analysis | Reasoning trace | Suggests rewrite |
|------|---------|----------------|-----------------|------------------|
| regex101.com | ❌ | ❌ | ❌ | ❌ |
| `safe-regex` (npm) | ❌ | heuristic | ❌ | ❌ |
| `regexploit` | ❌ | NFA | ❌ | ❌ |
| ChatGPT plain | ✅ | sometimes | ❌ | sometimes |
| **regexplorer** | ✅ | reasoning + heuristic | ✅ | ✅ |

## Development

```bash
git clone https://github.com/renma45/regexplorer.git
cd regexplorer
python -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
ruff check src tests
pytest
```

## Roadmap

- [ ] Side-by-side MiMo model comparison (`mimo-v2.5-pro` vs `mimo-7b-rl`)
- [ ] PCRE / Go-style regex dialect output
- [ ] Library of curated ReDoS attack vectors for fuzz testing
- [ ] VS Code extension hook
- [ ] Export to `re2` (linear-time alternative when MiMo flags exponential risk)

## License

MIT — see `LICENSE`.

## Acknowledgments

Powered by [XiaomiMiMo](https://huggingface.co/XiaomiMiMo) reasoning models.
