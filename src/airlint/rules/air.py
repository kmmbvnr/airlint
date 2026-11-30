"""Breath rules (#6)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import replace
from typing import TYPE_CHECKING

from airlint.diagnostics import Diagnostic, Severity
from airlint.engine import BreathGroup
from airlint.rules.registry import REGISTRY, Rule, register

if TYPE_CHECKING:
    from airlint.linter import LintContext

PAUSE_NAMES = {
    "semicolon": "semicolon",
    "colon": "colon",
    "dash": "dash",
    "ellipsis": "ellipsis",
}
_WORD = re.compile(r"\w[\w-]*")


def _quote(text: str, limit: int = 40) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _word_before(text: str, offset: int) -> str:
    words = _WORD.findall(text[:offset])
    return words[-1] if words else ""


def _first_words(text: str, offset: int, n: int = 3) -> str:
    return " ".join(_WORD.findall(text[offset : offset + 200])[:n])


def _message(ctx: LintContext, g: BreathGroup, max_seconds: float) -> tuple[int, str]:
    """(span start, message). A group that starts with partial air is explained by the
    stretch since the last full breath, which is what the reader actually lives through."""
    text = ctx.source.text
    runs_out = ""
    if g.overflow_token is not None:
        a, b = g.overflow_token
        runs_out = f"«{_quote(text[a:b])}»"
    if g.air_at_start < 0.999 and g.overflow_token is not None:
        pause = PAUSE_NAMES.get(g.after_pause or "", "pause")
        after = _word_before(text, g.after_pause_at) if g.after_pause_at is not None else ""
        return g.full_breath_start, (
            f"Air runs out at {runs_out}: this breath group starts at "
            f"{round(g.air_at_start * 100)}% air after the {pause} at «{after}», with no full "
            f"breath since «{_first_words(text, g.full_breath_start)}» "
            f"({g.seconds_since_full_breath:.1f} s ago)"
        )
    if g.overflow_token is not None:
        return g.start, f"Breath group lasts {g.duration:.1f} s; air runs out at {runs_out}"
    return g.start, f"Breath group lasts {g.duration:.1f} s (longer than {max_seconds:g} s)"


def check_breath_overflow(ctx: LintContext) -> Iterator[Diagnostic]:
    max_seconds = float(ctx.params["max_breath_seconds"])
    error_seconds = float(ctx.params["error_breath_seconds"])
    for group in ctx.analysis.breath_groups:
        if group.overflow_at is None and group.duration <= max_seconds:
            continue
        start, message = _message(ctx, group, max_seconds)
        stretch = max(group.duration, group.seconds_since_full_breath)
        diag = ctx.diagnostic(
            start,
            group.end,
            message,
            {
                "duration": round(group.duration, 2),
                "air_used": round(group.air_used, 3),
                "air_at_start": round(group.air_at_start, 3),
                "seconds_since_full_breath": round(group.seconds_since_full_breath, 2),
                "overflow_at": group.overflow_at,
            },
        )
        # «error» for a long stretch without a full breath, unless the user pinned a severity.
        if stretch >= error_seconds and ctx.rule_config.severity is None:
            diag = replace(diag, severity=Severity.ERROR)
        yield diag


register(
    Rule(
        "AIR001",
        "breath-overflow",
        REGISTRY["AIR001"].default_severity,
        "Speech unit too long for one breath",
        check_breath_overflow,
    ),
    replace=True,
)
