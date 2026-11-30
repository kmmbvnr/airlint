"""Output formats."""

from __future__ import annotations

import json

from airlint import __version__
from airlint.linter import LintResult


def format_text(results: list[LintResult]) -> str:
    lines = [
        f"{d.path}:{d.line}:{d.column}: {d.rule_id} {d.message}"
        for r in results
        for d in r.diagnostics
    ]
    return "\n".join(lines) + ("\n" if lines else "")


def format_json(results: list[LintResult]) -> str:
    payload = {
        "version": __version__,
        "diagnostics": [d.to_dict() for r in results for d in r.diagnostics],
        "texts": [{"path": r.path, "summary": r.summary} for r in results],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
