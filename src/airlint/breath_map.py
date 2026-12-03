"""Self-contained breath maps for the check command."""

from __future__ import annotations

import re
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
    panel_height = 64 if any(rows) else 0
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {height + panel_height}" '
        'role="group" aria-label="Breath timeline">',
        "<title>Breath timeline</title>",
        "<style>svg{background:#fff;color:#273645}"
        "@media(prefers-color-scheme:dark){svg{background:#171b20;color:#eaf0f6}}"
        ".bar:focus{outline:none}.bar:focus-visible rect{stroke:currentColor;stroke-width:2}"
        ".bar foreignObject{visibility:hidden}.bar:focus-within foreignObject{visibility:visible}"
        ".details{box-sizing:border-box;height:100%;overflow:auto;overflow-wrap:anywhere;"
        "font:16px/1.3 system-ui;padding:2px 6px}</style>",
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
                '<g class="bar" tabindex="0" role="group">'
                f"<title>{escape(tip)}</title>"
                f'<rect x="{x:.4f}" y="{baseline - h:.2f}" width="{width:.4f}" height="{h:.2f}" '
                f'fill="{fill}" fill-opacity="{0.60 + 0.40 * min(1.0, group.air_used):.2f}"/>'
                f'<foreignObject x="0" y="{height}" width="800" height="{panel_height}">'
                '<div xmlns="http://www.w3.org/1999/xhtml" class="details" tabindex="0">'
                f"{escape(tip)}</div></foreignObject></g>"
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
    # The engine includes the full duration of an end-of-block pause in its group.
    # That pause may span masked code or markup before the next spoken word.
    masked = result.analysis.text.text if result.analysis else text
    silent = {}
    if masked != text:
        for gap in re.finditer(r"\s+", masked):
            if gap.group() != text[gap.start() : gap.end()]:
                boundaries.update(gap.span())
                silent[gap.start()] = gap.end()
    silent_until = 0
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
        silent_until = silent.get(left, silent_until)
        if left < silent_until:
            out.append(chunk)
            continue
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
            chunk = (
                f'<{tag}{style} tabindex="0" role="group" title="{tip}" '
                f'aria-label="{chunk} {tip}">{chunk}</{tag}>'
            )
        out.append(chunk)
    return "".join(out)


def format_html(results: list[LintResult]) -> str:
    out = [
        '<!doctype html><html lang="en"><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>Breath map</title><style>:root{color-scheme:light dark}body{font:1rem/1.6 "
        "system-ui;margin:2rem auto;max-width:60rem;padding:0 1rem}h2{overflow-wrap:anywhere}"
        "p [tabindex]:focus-visible{outline:2px solid currentColor}"
        "p [tabindex]:focus-visible::after{content:attr(title);display:block;padding:.4rem;"
        "background:Canvas;color:CanvasText;border:1px solid currentColor;white-space:pre-wrap}"
        "p{white-space:pre-wrap;"
        "overflow-wrap:anywhere}svg{width:100%}u{text-decoration-style:wavy}</style><main>",
    ]
    for result in results:
        out.append(f"<section><h2>{escape(result.path)}</h2><p>{_passage(result)}</p>")
        out.append(format_svg([result]) + "</section>")
    return "\n".join([*out, "</main></html>", ""])
