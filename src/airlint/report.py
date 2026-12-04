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


BAR_CELLS = 10


def _bar(air_used: float) -> str:
    """Tank use as 10 cells; "!" marks a group that needs more than one tank."""
    filled = min(BAR_CELLS, round(air_used * BAR_CELLS))
    return "▇" * filled + "▁" * (BAR_CELLS - filled) + ("!" if air_used > 1.0 else "")


def format_explain(results: list[LintResult]) -> str:
    """Breath-group timeline: one line per run of groups that ends in a full reset."""
    out: list[str] = []
    for r in results:
        if r.analysis is None:
            continue
        out.append(f"== {r.path} (duration backend: {r.analysis.duration_backend})")
        parser = r.analysis.syntax_backend
        if parser is not None:
            detail = (
                " (install with: airlint models download spacy-en-core-web-sm)"
                if parser == "english-rules"
                else ""
            )
            out.append(f"English syntax: {parser}{detail}")
        line: list[str] = []
        for g in r.analysis.breath_groups:
            text = " ".join(g.text.split())
            line.append(f"[{g.duration:.1f}s {_bar(g.air_used)}] {text}")
            if g.reset in (None, "full_stop", "question", "exclamation", "paragraph"):
                out.append(" | ".join(line))
                line = []
        if line:
            out.append(" | ".join(line))
    return "\n".join(out) + ("\n" if out else "")
