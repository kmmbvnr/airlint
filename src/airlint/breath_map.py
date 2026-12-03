"""Self-contained breath maps for the check command."""

from __future__ import annotations

from collections import defaultdict
from html import escape
from itertools import chain, pairwise

from airlint.engine import BreathGroup
from airlint.linter import LintResult


def _tooltip(group: BreathGroup) -> str:
    return (
        f"{group.duration:.2f} s · air {group.air_at_start:.0%} → {group.air_at_end:.0%}"
        f" · reset: {group.reset or 'end of text'}"
    )


def format_svg(results: list[LintResult]) -> str:
    """One row per input, sharing a time scale. SVG titles supply native tooltips."""
    rows = [r.analysis.breath_groups if r.analysis else [] for r in results]
    longest = max((sum(g.duration for g in row) for row in rows), default=0)
    scale = 800 / (longest or 1)
    height = 60 * max(1, len(rows))
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {height}" role="img">',
        "<title>Breath timeline</title>",
        "<style>@media(prefers-color-scheme:dark){svg{color:white}}</style>",
    ]
    for index, (result, groups) in enumerate(zip(results, rows, strict=True)):
        baseline = (index + 1) * 60 - 2
        out.append(f"<g><title>{escape(result.path)}</title>")
        x = 0.0
        findings = iter(result.diagnostics)
        upcoming = next(findings, None)
        active = []
        for group in groups:
            active = [d for d in active if d.end > group.start]
            while upcoming is not None and upcoming.start < group.end:
                if upcoming.end > group.start:
                    active.append(upcoming)
                upcoming = next(findings, None)
            tip = " · ".join(
                chain(
                    (group.text.strip(), _tooltip(group)),
                    (f"{d.rule_id} {d.message}" for d in active),
                )
            )
            width = group.duration * scale
            h = 5 + 50 * min(1.0, group.air_used)
            fill = "#d95a40" if group.overflow_at is not None else "currentColor"
            out.append(
                f'<rect x="{x:.4f}" y="{baseline - h:.2f}" width="{width:.4f}" height="{h:.2f}" '
                f'fill="{fill}" fill-opacity="{0.35 + 0.65 * min(1.0, group.air_used):.2f}">'
                f"<title>{escape(tip)}</title></rect>"
            )
            if active:
                out.append(f'<path d="M{x:.4f} {baseline + 1}h{width:.4f}" stroke="currentColor"/>')
            x += width
        out.append("</g>")
    return "\n".join([*out, "</svg>", ""])


def _passage(result: LintResult) -> str:
    """Split only at group and diagnostic boundaries; findings may overlap."""
    text = result.source_text
    groups = result.analysis.breath_groups if result.analysis else []
    starts = defaultdict(list)
    ends = defaultdict(list)
    boundaries = {0, len(text)}
    for i, d in enumerate(result.diagnostics):
        starts[d.start].append(i)
        ends[d.end].append(i)
        boundaries.update((d.start, d.end))
    for group in groups:
        boundaries.update((group.start, group.end))
    offsets = sorted(boundaries)
    out = []
    active = {}
    group_index = 0
    for left, right in pairwise(offsets):
        for i in starts[left]:
            d = result.diagnostics[i]
            active[i] = f"{d.rule_id} {d.message}"
        for i in ends[left]:
            active.pop(i, None)
        while group_index < len(groups) and groups[group_index].end <= left:
            group_index += 1
        chunk = escape(text[left:right])
        hints = list(active.values())
        style = ""
        if group_index < len(groups) and groups[group_index].start <= left:
            group = groups[group_index]
            hue = 0 if group.overflow_at is not None else 120 * (1 - min(1.0, group.air_used))
            style = f' style="background-color:hsl({hue:.0f} 65% 50% / 26%)"'
            hints.append(_tooltip(group))
        if hints:
            tag = "u" if active else "span"
            tip = escape("\n".join(hints), quote=True)
            chunk = f'<{tag}{style} title="{tip}">{chunk}</{tag}>'
        out.append(chunk)
    return "".join(out)


def format_html(results: list[LintResult]) -> str:
    out = [
        '<!doctype html><html lang="en"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>Breath map</title><style>:root{color-scheme:light dark}body{font:1rem/1.6 "
        "system-ui;margin:2rem auto;max-width:60rem;padding:0 1rem}p{white-space:pre-wrap;"
        "overflow-wrap:anywhere}svg{width:100%}u{text-decoration-style:wavy}</style><main>",
    ]
    for result in results:
        out.append(f"<section><h2>{escape(result.path)}</h2><p>{_passage(result)}</p>")
        out.append(format_svg([result]) + "</section>")
    return "\n".join([*out, "</main></html>", ""])
