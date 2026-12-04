"""PRO001 pitch-monotony (#10): sentences that all sing the same melody.

Needs the level-2 backend (``--backend tts``), which predicts a pitch value per vowel. Under
the rules backend there is no pitch and the rule does not run (see ``check_pitch_monotony``).

Over a sliding window of ``window`` consecutive sentences, the rule compares:
- the pitch **contour**: each sentence's vowel pitch values averaged over ``points`` equal
  stretches; the mean pairwise Pearson correlation must be at least ``min_correlation``;
- the pitch **range** (max − min): the smallest must be at least ``min_range_ratio`` of the
  largest;
- the **length**: the coefficient of variation of sentence durations below ``max_length_cv``.
All three together = "neural monotony" (CONCEPT.md, level 2).

Calibration (#10, corpus): with the defaults the rule fires on 6 of the 9 even-rhythm samples
(``defects/rhy004-01..09``), on none of the 20 ``defects/none-*`` samples nor on
``rhy004-10-contrast-ok``; 0.7 per 1000 words on ``human/literary``, 3.8 on ``ai/``.
"""

from __future__ import annotations

import itertools
import statistics
from bisect import bisect_right
from collections.abc import Iterable, Iterator, Sequence
from typing import TYPE_CHECKING

from airlint.diagnostics import Diagnostic
from airlint.rules.registry import REGISTRY, Rule, register
from airlint.rules.rhy import dialogue_lines

if TYPE_CHECKING:
    from airlint.linter import LintContext
    from airlint.phonetics import Sentence


def contour(values: Sequence[float], points: int) -> list[float]:
    """Mean pitch over ``points`` equal stretches of the sentence (its melody, coarsely).

    Bin means instead of per-vowel values: one vowel's pitch is noisy, the shape of the
    sentence (rise, peak, fall) is what a listener hears (#10 calibration).
    """
    out = []
    for k in range(points):
        lo = len(values) * k // points
        hi = max(lo + 1, len(values) * (k + 1) // points)
        out.append(statistics.fmean(values[lo:hi]))
    return out


def correlation(a: Sequence[float], b: Sequence[float]) -> float:
    try:
        return statistics.correlation(a, b)
    except statistics.StatisticsError:  # a flat contour has no shape to compare
        return 0.0


def monotone_windows(
    contours: Sequence[Sequence[float]],
    durations: Sequence[float],
    *,
    window: int,
    min_vowels: int = 1,
    points: int,
    min_correlation: float,
    min_range_ratio: float,
    max_length_cv: float,
) -> list[tuple[int, int, float]]:
    """[i, j) windows of sentences with the same melody, with their mean correlation."""
    out = []
    for i in range(len(contours) - window + 1):
        chunk = contours[i : i + window]
        if any(len(c) < min_vowels for c in chunk):
            continue
        shapes = [contour(c, points) for c in chunk]
        corr = statistics.fmean(correlation(a, b) for a, b in itertools.combinations(shapes, 2))
        ranges = [max(c) - min(c) for c in chunk]
        span_ok = max(ranges) > 0 and min(ranges) / max(ranges) >= min_range_ratio
        lengths = durations[i : i + window]
        cv = statistics.pstdev(lengths) / statistics.fmean(lengths)
        if corr >= min_correlation and span_ok and cv < max_length_cv:
            out.append((i, i + window, corr))
    return out


def check_pitch_monotony(ctx: LintContext) -> Iterator[Diagnostic]:
    # Source boundaries survive Markdown masking, including gaps with no spoken sentence.
    if ctx.source.kind in {"markdown", "rst"}:
        cuts = {b.offset for b in ctx.source.boundaries}
        if ctx.config.lang == "en":
            from airlint.structure import plain_list

            # Arrow bullets remain ordinary Markdown paragraph text after masking.
            cuts.update(edge for span in plain_list(ctx.source.lint_text).items for edge in span)
    else:
        # Paragraphs delimit prose passages. Each dash-led dialogue line is one turn.
        cuts = {p.start for p in ctx.analysis.text.paragraphs}
        for left, right in dialogue_lines(ctx.source.text.replace("\r", "\n")):
            cuts.update((left, right))
        if ctx.config.lang == "en":
            cuts.update(edge for span in ctx.source.list_spans for edge in span)
    ends = sorted(cuts)

    def passage(s: Sentence) -> tuple[int, int]:
        # A sentence spanning a turn boundary cannot join a window on either side.
        return bisect_right(ends, s.start), bisect_right(ends, s.end - 1)

    blocks = itertools.groupby(ctx.analysis.text.sentences, key=passage)
    for _, block in blocks:
        yield from _check_block(ctx, block)


def _check_block(ctx: LintContext, block: Iterable[Sentence]) -> Iterator[Diagnostic]:
    p = ctx.params
    min_vowels = int(p["min_vowels"])
    sentences = []
    for s in block:
        tokens = s.tokens
        contour = [v for t in tokens for v in t.pitch]
        if ctx.config.lang == "en":
            from airlint.lang.en.pronunciation import syllable_counts

            if any(
                t.tts_seconds is None
                or t.pronunciation_source == "estimated"
                or (t.pronunciation_source == "variants" and len(syllable_counts(t)) > 1)
                for t in tokens
            ):
                # A guessed pronunciation or ambiguous syllable count changes the F0 contour.
                contour = []
        seconds = sum(t.tts_seconds or 0.0 for t in tokens)
        start = tokens[0].start if tokens else s.start
        end = tokens[-1].end if tokens else s.end
        sentences.append((start, end, contour, seconds))
    if len(sentences) < int(p["window"]):
        return  # no pitch (rules backend) or too few sentences
    hits = monotone_windows(
        [c for _, _, c, _ in sentences],
        [d for _, _, _, d in sentences],
        window=int(p["window"]),
        min_vowels=min_vowels,
        points=int(p["points"]),
        min_correlation=float(p["min_correlation"]),
        min_range_ratio=float(p["min_range_ratio"]),
        max_length_cv=float(p["max_length_cv"]),
    )
    merged: list[tuple[int, int, float]] = []
    for i, j, corr in hits:
        if merged and i < merged[-1][1]:
            first, _, best = merged[-1]
            merged[-1] = (first, j, max(best, corr))
        else:
            merged.append((i, j, corr))
    for i, j, corr in merged:
        n = j - i
        yield ctx.diagnostic(
            sentences[i][0],
            sentences[j - 1][1],
            f"Pitch monotony: {n} sentences in a row with the same melody (contour correlation "
            f"{corr:.2f}) and similar length; vary sentence shape",
            {"sentences": n, "correlation": round(corr, 3)},
        )


_old = REGISTRY["PRO001"]
register(
    Rule(
        _old.id,
        _old.name,
        _old.default_severity,
        "Same pitch melody across sentences",
        check_pitch_monotony,
        backend="tts",
    ),
    replace=True,
)
