"""Quiet intervals in the pinned af_heart predictor, aligned to the source sentence."""

from __future__ import annotations

from itertools import accumulate

from airlint.phonetics import Pause, PauseKind, Token

# One noise-envelope sample per 12.5 ms. The cutoff estimates quiet in this
# synthesized voice. It was calibrated against independent waveform RMS, not F0.
FRAME_SECONDS = 0.0125
QUIET_CUTOFF = 1.6
MARGIN = 12  # Up to 150 ms of the neighboring words on either side.


def _quiet_run(energy, lo, hi, start, end):
    """Longest contiguous quiet interval intersecting the anchor symbol."""
    best = (0, 0)
    first = lo
    for i in range(lo, hi + 1):
        if i == hi or energy[i] >= QUIET_CUTOFF:
            if first < end and i > start and i - first > best[1] - best[0]:
                best = (first, i)
            first = i + 1
    return best


def apply_quiet_intervals(chunk, predictions, pauses):
    """Move qualified quiet frames from neighboring words into a single existing pause."""
    offsets = list(accumulate((len(energy) for _, _, energy in predictions), initial=0))
    energy = [sample for _, _, samples in predictions for sample in samples]
    claimed_until = 0
    for j, (symbol, _, _) in enumerate(chunk):
        if symbol != " " or j == 0 or j + 1 == len(chunk):
            continue
        right = chunk[j + 1][1]
        before = j - 1
        mark = chunk[before][1]
        if isinstance(mark, Pause):
            before -= 1
        if before < 0:
            continue
        left = chunk[before][1]
        if not isinstance(left, Token) or not isinstance(right, Token) or left.end > right.start:
            continue
        key = (id(left), id(right))
        if key not in pauses:
            continue
        pause = pauses[key]
        anchor = j - 1 if isinstance(mark, Pause) else j
        first = before
        while first > 0 and chunk[first - 1][1] is left and chunk[first - 1][0] != " ":
            first -= 1
        last = j + 1
        while last + 1 < len(chunk) and chunk[last + 1][1] is right and chunk[last + 1][0] != " ":
            last += 1
        lo = max(offsets[first], offsets[anchor] - MARGIN, claimed_until)
        hi = min(offsets[last + 1], offsets[j + 1] + MARGIN)
        start, end = _quiet_run(energy, lo, hi, offsets[anchor], offsets[anchor + 1])
        if end - start < MARGIN:
            continue
        claimed_until = end
        quiet = (end - start) * FRAME_SECONDS
        left.following_model_quiet = (right.start, quiet)
        # Only strong punctuation cues improved reader-pause recall at acceptable
        # precision on the development recordings. Bare cues are descriptive.
        if end - start < 20 or not isinstance(mark, Pause) or mark is not pause:
            continue
        overlap_mark = 0.0
        for k in range(first, last + 1):
            span = max(0, min(end, offsets[k + 1]) - max(start, offsets[k])) * FRAME_SECONDS
            owner = chunk[k][1]
            if span and isinstance(owner, Token):
                owner.tts_seconds = max(0.0, owner.tts_seconds - span)
            elif owner is pause:
                overlap_mark += span
        pause.tts_seconds = (pause.tts_seconds or 0.0) + quiet - overlap_mark


def word_pauses(items):
    pairs = {}
    for i, left in enumerate(items[:-1]):
        if not isinstance(left, Token):
            continue
        right = items[i + 1]
        if isinstance(right, Token):
            pairs[id(left), id(right)] = None
        elif (
            i + 2 < len(items)
            and isinstance(items[i + 2], Token)
            and right.kind
            in {
                PauseKind.COMMA,
                PauseKind.COLON,
                PauseKind.SEMICOLON,
                PauseKind.DASH,
                PauseKind.SYNTAX,
            }
        ):
            pairs[id(left), id(items[i + 2])] = right
    return pairs
