"""Rhythm rules (#7): telegraph, pause-heavy, cadence hammering, metronome.

They read the breath-group timeline of the air-tank engine (#6). The detectors are plain
functions over numbers so they can be tested on synthetic timelines; the ``check_*`` wrappers
feed them the real reading.

Decisions applied: D5 (a question is a fall only with a question word), D6 (telegraph run of 4;
a run of 3 only when not framed by long groups), D7 (dialogue lines starting with a dash are
left out), D14 (all rhythm thresholds in seconds, independent of the tank; supersedes D10's
tank share).
"""

from __future__ import annotations

import itertools
import re
import statistics
from bisect import bisect_right
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import groupby
from typing import TYPE_CHECKING

from airlint.diagnostics import Diagnostic
from airlint.engine import BreathGroup, Segment
from airlint.rules.registry import REGISTRY, Rule, register

if TYPE_CHECKING:
    from airlint.linter import LintContext

FULL_RESETS = frozenset({"full_stop", "question", "exclamation", "paragraph", None})
_SIGN_OFF = re.compile(
    r"^[ \t]*(?:с уважением|с наилучшими пожеланиями|всего доброго),?[ \t]*\r?\n"
    r"(?:[^\r\n]+\r?\n){0,2}[^\r\n]+\s*\Z",
    re.I | re.M,
)
_DIALOGUE_LINE = re.compile(r"^[ \t]*[—–]", re.MULTILINE)


# --- shared helpers ----------------------------------------------------------------------


def dialogue_lines(text: str) -> list[tuple[int, int]]:
    """Spans of lines that start with «—» or «–» after optional spaces (decision D7)."""
    spans = []
    for m in _DIALOGUE_LINE.finditer(text):
        end = text.find("\n", m.start())
        spans.append((m.start(), len(text) if end < 0 else end))
    return spans


def _in_spans(offset: int, spans: list[tuple[int, int]]) -> bool:
    return any(a <= offset < b for a, b in spans)


def _merge(ranges: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for a, b in sorted(ranges):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    return merged


def _skipped(ctx: LintContext) -> bool:
    return ctx.config.mode in ctx.params.get("skip_in_modes", [])


def _quote(ctx: LintContext, start: int, end: int, limit: int = 50) -> str:
    text = " ¶ ".join(" ".join(p.split()) for p in re.split(r"\n\s*\n", ctx.text[start:end]))
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _excluded(ctx: LintContext) -> list[tuple[int, int]]:
    """Dialogue lines (D7); Markdown list items, table rows and headings when the rule skips
    list mode (#16)."""
    spans = dialogue_lines(ctx.source.text)
    signature = _SIGN_OFF.search(ctx.text)
    if signature is not None and all(
        len(line.split()) <= 6 for line in signature[0].splitlines()[1:]
    ):
        spans.append(signature.span())
    if "list" in ctx.params.get("skip_in_modes", []):
        # +1: the pause that closes an item starts at its last character's end; it goes too,
        # or the prose around the list collects a stack of orphan pauses.
        spans = _merge([*spans, *((a, b + 1) for a, b in ctx.source.list_spans)])
    return _merge(spans)


def _prose_groups(ctx: LintContext) -> list[list[BreathGroup]]:
    """Breath groups split into runs at dialogue lines (D7) and list items: those are left out."""
    spans = _excluded(ctx)
    runs: list[list[BreathGroup]] = [[]]
    for g in ctx.analysis.breath_groups:
        if _in_spans(g.start, spans):
            if runs[-1]:
                runs.append([])
        else:
            runs[-1].append(g)
    return [r for r in runs if r]


def _prose_timelines(ctx: LintContext) -> Iterator[list[Segment]]:
    """Each uninterrupted prose passage has its own window clock."""
    spans = _excluded(ctx)
    ends = [end for _, end in spans]
    kept = (s for s in ctx.analysis.reading.timeline if not _in_spans(s.start, spans))
    for _, passage in itertools.groupby(kept, key=lambda s: bisect_right(ends, s.start)):
        timeline = []
        clock = 0.0
        for s in passage:
            timeline.append(Segment(clock, s.duration, s.pause, s.start, s.end, s.sentence))
            clock += s.duration
        yield timeline


# --- RHY001 telegraph --------------------------------------------------------------------


def telegraph_runs(
    durations: Sequence[float],
    full_reset: Sequence[bool],
    *,
    idle_seconds: float,
    run: int,
    frame_seconds: float,
) -> list[tuple[int, int]]:
    """Index ranges [i, j) of idle-reset runs that should fire.

    A group is an idle reset when it ends in a full reset and lasts under ``idle_seconds``
    (D14). A run of ``run`` or more fires; a run of ``run - 1`` fires only when it is not
    framed by long groups (> ``frame_seconds``) on both sides (D6, D14).
    """
    idle = [r and d < idle_seconds for d, r in zip(durations, full_reset, strict=True)]
    out = []
    i = 0
    while i < len(idle):
        if not idle[i]:
            i += 1
            continue
        j = i
        while j < len(idle) and idle[j]:
            j += 1
        length = j - i
        framed = i > 0 and j < len(idle) and durations[i - 1] > frame_seconds < durations[j]
        if length >= run or (length == run - 1 and not framed):
            out.append((i, j))
        i = j
    return out


def check_telegraph(ctx: LintContext) -> Iterator[Diagnostic]:
    if _skipped(ctx):
        return
    p = ctx.params
    for groups in _prose_groups(ctx):
        runs = telegraph_runs(
            [g.duration for g in groups],
            [g.reset in FULL_RESETS for g in groups],
            idle_seconds=float(p["idle_seconds"]),
            run=int(p["telegraph_run"]),
            frame_seconds=float(p["frame_seconds"]),
        )
        for i, j in runs:
            if j - i < p["telegraph_run"] and not p.get("unframed_short_run", True):
                continue
            run = groups[i:j]
            start, end = run[0].start, run[-1].end
            longest = max(g.duration for g in run)
            yield ctx.diagnostic(
                start,
                end,
                f"Telegraph: {len(run)} short sentences in a row, each under "
                f"{longest:.1f} s, reset the breath every time: «{_quote(ctx, start, end)}»",
                {"run": len(run), "durations": [round(g.duration, 2) for g in run]},
            )


# --- RHY002 pause-heavy ------------------------------------------------------------------


def pause_heavy_windows(
    timeline: Sequence[Segment], *, window: float, max_share: float
) -> list[tuple[float, float, float]]:
    """(start time, end time, pause share) of windows whose pause share is too high.

    Texts shorter than one window are not judged.
    """
    if not timeline:
        return []
    total = timeline[-1].end_time
    if total < window:
        return []
    starts = sorted({s.time for s in timeline if s.time <= total - window} | {total - window})
    out = []
    for t0 in starts:
        t1 = t0 + window
        paused = sum(max(0.0, min(s.end_time, t1) - max(s.time, t0)) for s in timeline if s.pause)
        share = paused / window
        if share > max_share:
            out.append((t0, t1, share))
    return out


def check_pause_heavy(ctx: LintContext) -> Iterator[Diagnostic]:
    if _skipped(ctx):
        return
    for timeline in _prose_timelines(ctx):
        yield from _check_pause_window(ctx, timeline)


def _check_pause_window(ctx: LintContext, timeline: list[Segment]) -> Iterator[Diagnostic]:
    while timeline and timeline[-1].pause is not None:  # the reader stops after the last word
        timeline.pop()
    windows = pause_heavy_windows(
        timeline,
        window=float(ctx.params["window_seconds"]),
        max_share=float(ctx.params["max_duty_cycle"]),
    )
    spans = []
    for t0, t1, share in windows:
        speech = [s for s in timeline if s.pause is None and s.end_time > t0 and s.time < t1]
        if speech:
            spans.append((speech[0].start, speech[-1].end, share))
    for start, end in _merge([(a, b) for a, b, _ in spans]):
        share = max(sh for a, b, sh in spans if start <= a < end)
        yield ctx.diagnostic(
            start,
            end,
            f"Pause-heavy: pauses take {share:.0%} of the reading time here (natural speech "
            f"15–25%); too many stops: «{_quote(ctx, start, end)}»",
            {"pause_share": round(share, 3)},
        )


# --- RHY003 cadence hammering ------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Fall:
    speech_time: float  # seconds of speech before this fall
    start: int  # start of the sentence that ends here
    end: int  # end of the falling punctuation


def hammering_windows(
    falls: Sequence[Fall], *, window: float, max_falls: int
) -> list[tuple[int, int, int]]:
    """(first index, last index, count) of windows of ``window`` s of speech with more than
    ``max_falls`` terminal falls."""
    out = []
    for i, f in enumerate(falls):
        j = i
        while j + 1 < len(falls) and falls[j + 1].speech_time - f.speech_time <= window:
            j += 1
        if j - i + 1 > max_falls:
            out.append((i, j, j - i + 1))
    return out


def _falls(ctx: LintContext, timeline: Sequence[Segment], question_words: set[str]) -> list[Fall]:
    sentences = list(ctx.analysis.text.sentences)
    falls: list[Fall] = []
    speech = 0.0
    sentence_start: dict[int, int] = {}
    prev: Segment | None = None
    for s in timeline:
        if s.pause is None:
            speech += s.duration
            sentence_start.setdefault(s.sentence, s.start)
        else:
            is_fall = s.pause in ("full_stop", "exclamation")
            if s.pause == "question":
                sentence = sentences[s.sentence]
                words = sentence.tokens
                if ctx.config.lang == "en":
                    # Embedded wh-words, single-word echoes and tagged questions
                    # are insufficient evidence for an English terminal fall.
                    is_fall = (
                        len(words) > 1
                        and words[0].norm in question_words
                        and "," not in ctx.text[sentence.start : sentence.end]
                    )
                else:
                    is_fall = any(t.norm in question_words for t in words)
            # A paragraph break is a fall only after unpunctuated text (a heading).
            is_fall |= s.pause == "paragraph" and prev is not None and prev.pause is None
            if is_fall:
                falls.append(Fall(speech, sentence_start.get(s.sentence, s.start), s.end))
        prev = s
    return falls


def check_cadence_hammering(ctx: LintContext) -> Iterator[Diagnostic]:
    if _skipped(ctx):
        return
    for timeline in _prose_timelines(ctx):
        yield from _check_cadence_window(ctx, timeline)


def _check_cadence_window(ctx: LintContext, timeline: list[Segment]) -> Iterator[Diagnostic]:
    window = float(ctx.params["window_seconds"])
    max_falls = int(ctx.params["max_falls_per_10s"])
    falls = _falls(ctx, timeline, set(ctx.params["question_words"]))
    hits = hammering_windows(falls, window=window, max_falls=max_falls)
    spans = [(falls[i].start, falls[j].end, n, falls[j].speech_time - falls[i].speech_time)
             for i, j, n in hits]  # fmt: skip
    for left, right in _merge([(a, b) for a, b, _, _ in spans]):
        start, end, n, secs = max(
            (span for span in spans if left <= span[0] < right),
            key=lambda span: (span[2], -span[3]),
        )
        yield ctx.diagnostic(
            start,
            end,
            f"Cadence hammering: {n} sentence-final falls within {max(secs, 0.1):.1f} s of "
            f"speech (more than {max_falls} per {window:g} s): «{_quote(ctx, start, end)}»",
            {"falls": n},
        )


# --- RHY004 metronome --------------------------------------------------------------------


def metronome_windows(
    durations: Sequence[float],
    sizes: Sequence[float],
    *,
    window: int,
    min_cv: float,
    band: tuple[float, float],
) -> list[tuple[int, int, float]]:
    """[i, j) windows of ``window`` groups with coefficient of variation < ``min_cv`` and a
    mean ``size`` (tank share or seconds) inside ``band``."""
    out = []
    for i in range(len(durations) - window + 1):
        chunk = durations[i : i + window]
        mean = statistics.fmean(chunk)
        cv = statistics.pstdev(chunk) / mean if mean else 0.0
        size = statistics.fmean(sizes[i : i + window])
        if cv < min_cv and band[0] <= size <= band[1]:
            out.append((i, i + window, cv))
    return out


def check_metronome(ctx: LintContext) -> Iterator[Diagnostic]:
    p = ctx.params
    band = (float(p["band"][0]), float(p["band"][1]))
    # A menu or table is not one continuous passage. Each entry can still
    # contain enough prose to produce an independent metronome window.
    edges = sorted(edge for span in ctx.source.list_spans for edge in span)
    passages = (
        list(passage)
        for run in _prose_groups(ctx)
        for _, passage in groupby(run, key=lambda g: bisect_right(edges, g.start))
    )
    for groups in passages:
        sizes = (
            [g.duration for g in groups]
            if p["band_unit"] == "seconds"
            else [g.air_used for g in groups]
        )
        hits = metronome_windows(
            [g.duration for g in groups],
            sizes,
            window=int(p["window"]),
            min_cv=float(p["min_cv"]),
            band=band,
        )
        ranges = [(groups[i].start, groups[j - 1].end) for i, j, _ in hits]
        for start, end in _merge(ranges):
            run = [g for g in groups if start <= g.start < end]
            cv = min(c for i, j, c in hits if start <= groups[i].start < end)
            lo, hi = min(g.duration for g in run), max(g.duration for g in run)
            yield ctx.diagnostic(
                start,
                end,
                f"Metronome: {len(run)} breath groups in a row of {lo:.1f}–{hi:.1f} s "
                f"(variation {cv:.0%}); vary sentence length: «{_quote(ctx, start, end)}»",
                {"groups": len(run), "cv": round(cv, 3)},
            )


for _rule_id, _check in (
    ("RHY001", check_telegraph),
    ("RHY002", check_pause_heavy),
    ("RHY003", check_cadence_hammering),
    ("RHY004", check_metronome),
):
    _old = REGISTRY[_rule_id]
    register(
        Rule(_old.id, _old.name, _old.default_severity, _old.summary.split(" (#")[0], _check),
        replace=True,
    )
