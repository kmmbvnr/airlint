"""Breath rules (#6)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import TYPE_CHECKING

from airlint.diagnostics import Diagnostic, Severity
from airlint.rules.registry import REGISTRY, Rule, register

if TYPE_CHECKING:
    from airlint.linter import LintContext


def _quote(text: str, limit: int = 40) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def check_breath_overflow(ctx: LintContext) -> Iterator[Diagnostic]:
    max_seconds = float(ctx.params["max_breath_seconds"])
    error_ratio = float(ctx.params["error_air_ratio"])
    for group in ctx.analysis.breath_groups:
        too_long = group.duration > max_seconds
        if group.overflow_at is None and not too_long:
            continue
        message = f"Breath group lasts {group.duration:.1f} s"
        if group.overflow_token is not None:
            a, b = group.overflow_token
            message += f"; air runs out at «{_quote(ctx.source.text[a:b])}»"
        else:
            message += f" (longer than {max_seconds:g} s)"
        diag = ctx.diagnostic(
            group.start,
            group.end,
            message,
            {
                "duration": round(group.duration, 2),
                "air_used": round(group.air_used, 3),
                "air_at_start": round(group.air_at_start, 3),
                "overflow_at": group.overflow_at,
            },
        )
        # «error» when the group needs error_air_ratio tanks, unless the user pinned a severity.
        if group.air_used >= error_ratio * group.air_at_start and ctx.rule_config.severity is None:
            diag = _with_severity(diag, Severity.ERROR)
        yield diag


def _with_severity(diag: Diagnostic, severity: Severity) -> Diagnostic:
    from dataclasses import replace

    return replace(diag, severity=severity)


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
