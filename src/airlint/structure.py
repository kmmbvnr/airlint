"""Document structure as pauses (#16): Markdown block ends become breaks in a segmented text.

Language-independent: works on any :class:`~airlint.phonetics.Text` by offsets, after
segmentation and before stress. A ``PARAGRAPH`` break splits the paragraph there (a full
breath reset, like a blank line); a ``FULL_STOP`` break splits the sentence there and adds a
full stop unless the sentence already ends with one («Пункт один» in a list).
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Iterable
from dataclasses import dataclass, field

from airlint.phonetics import Item, Paragraph, Pause, PauseKind, Sentence, Text, Token

# A blank line (only spaces/tabs on it) separates paragraphs.
_PARAGRAPH_BREAK = re.compile(r"(?>\r\n|\r|\n)[ \t\f\v]*(?:\r\n|\r|\n)\s*")


def split_paragraphs(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    pos = 0
    for m in [*_PARAGRAPH_BREAK.finditer(text), None]:
        end = m.start() if m else len(text)
        chunk = text[pos:end]
        stripped = chunk.strip()
        if stripped:
            lead = len(chunk) - len(chunk.lstrip())
            spans.append((pos + lead, pos + lead + len(stripped)))
        if m:
            pos = m.end()
    return spans


TERMINAL = frozenset(
    {
        PauseKind.FULL_STOP,
        PauseKind.QUESTION,
        PauseKind.EXCLAMATION,
        PauseKind.ELLIPSIS,
        PauseKind.PARAGRAPH,
    }
)


# «1. Сдать…», «2) Проверить…» at a line start in plain text (#29). One or two digits, so a
# year («2026. Год…») is not a marker.
_LIST_MARKER = re.compile(r"[ \t]*(\d{1,2}[.)]|→)(?=[ \t]+\S)")


@dataclass(slots=True)
class PlainList:
    markers: list[tuple[int, int]] = field(default_factory=list)  # not read aloud
    breaks: list[tuple[int, PauseKind]] = field(default_factory=list)  # item ends
    items: list[tuple[int, int]] = field(default_factory=list)  # spans, for list mode


def plain_list(text: str) -> PlainList:
    """Find numbered items and consecutive arrow bullets, preserving source offsets."""
    numbered = []
    arrow_runs: list[list[tuple[int, int, int, int]]] = []
    offset = 0
    for line_no, line in enumerate(text.splitlines(keepends=True)):
        marker = _LIST_MARKER.match(line)
        if marker:
            item = (
                line_no,
                offset + marker.start(1),
                offset + marker.end(1),
                offset + len(line.rstrip()),
            )
            if marker[1] == "→":
                if not arrow_runs or arrow_runs[-1][-1][0] + 1 != line_no:
                    arrow_runs.append([])
                arrow_runs[-1].append(item)
            else:
                numbered.append(item)
        offset += len(line)
    items = numbered if len(numbered) >= 2 else []
    items.extend(item for run in arrow_runs if len(run) >= 2 for item in run)
    out = PlainList()
    previous_line = -1
    for line_no, marker_start, marker_end, item_end in sorted(items):
        if line_no != previous_line + 1:
            intro_end = len(text[:marker_start].rstrip())
            if intro_end:
                out.breaks.append((intro_end, PauseKind.FULL_STOP))
        out.markers.append((marker_start, marker_end))
        out.breaks.append((item_end, PauseKind.FULL_STOP))
        out.items.append((marker_start, item_end))
        previous_line = line_no
    return out


def _split_sentence(sentence: Sentence, at: int) -> list[Sentence]:
    before = [i for i in sentence.items if i.end <= at]
    after = [i for i in sentence.items if i.end > at]
    if (
        not any(isinstance(i, Token) for i in before)
        or not any(isinstance(i, Token) for i in after)  # trailing pauses stay where they are
        or after[0].start < at
    ):
        return [sentence]
    return [
        Sentence(items=before, start=sentence.start, end=before[-1].end),
        Sentence(items=after, start=after[0].start, end=sentence.end),
    ]


def _ends_with_terminal(items: list[Item]) -> bool:
    """The sentence already ends with a stop, or with a colon that introduces a list."""
    if items and isinstance(items[-1], Pause) and items[-1].kind is PauseKind.COLON:
        return True
    pauses = []
    for item in reversed(items):
        if not isinstance(item, Pause):
            break
        pauses.append(item.kind)
    return any(k in TERMINAL for k in pauses)


def apply_breaks(
    doc: Text,
    breaks: Iterable[tuple[int, PauseKind]],
    skip: Iterable[tuple[int, int]] = (),
) -> Text:
    """Split ``doc`` at block ends; ``breaks`` are (offset, PARAGRAPH | FULL_STOP).

    Items inside a ``skip`` span (plain-text list markers, #29) are dropped.
    """
    skip = list(skip)
    if skip:
        for para in doc.paragraphs:
            for s in para.sentences:
                s.items[:] = [
                    i for i in s.items if not any(a <= i.start and i.end <= b for a, b in skip)
                ]
                if s.items:  # razdel's bounds may still cover a dropped marker
                    s.start, s.end = s.items[0].start, s.items[-1].end
            para.sentences[:] = [s for s in para.sentences if s.items]
        doc.paragraphs[:] = [p for p in doc.paragraphs if p.sentences]
    breaks = list(breaks)
    if not breaks:
        return doc
    kinds: dict[int, PauseKind] = {}
    for b, kind in breaks:  # at the same offset, a paragraph break wins over a full stop
        if kinds.get(b) is not PauseKind.PARAGRAPH:
            kinds[b] = kind
    offsets = sorted(kinds)

    paragraphs: list[Paragraph] = []
    for para in doc.paragraphs:
        sentences: list[Sentence] = []
        for s in para.sentences:
            pieces = [s]
            for b in offsets:
                if s.start < b < s.end:
                    pieces = [p for piece in pieces for p in _split_sentence(piece, b)]
            sentences.extend(pieces)
        # Group sentences into paragraphs at PARAGRAPH breaks.
        current: list[Sentence] = []
        for s in sentences:
            if current:
                gap = [b for b in offsets if current[-1].end <= b <= s.start]
                if any(kinds[b] is PauseKind.PARAGRAPH for b in gap):
                    paragraphs.append(Paragraph(current, current[0].start, current[-1].end))
                    current = []
                elif gap and not _ends_with_terminal(current[-1].items):
                    b = gap[0]
                    current[-1].items.append(Pause(PauseKind.FULL_STOP, b, b))
            current.append(s)
        if current:
            paragraphs.append(Paragraph(current, current[0].start, para.end))

    # Paragraph pauses between paragraphs that did not have one (new splits).
    for here, nxt in itertools.pairwise(paragraphs):
        last = here.sentences[-1]
        if not any(isinstance(i, Pause) and i.kind is PauseKind.PARAGRAPH for i in last.items):
            last.items.append(Pause(PauseKind.PARAGRAPH, here.end, nxt.start))
    # The text's last sentence ends a block too: a list item with no full stop.
    if paragraphs:
        last = paragraphs[-1].sentences[-1]
        if any(last.end <= b for b in offsets) and not _ends_with_terminal(last.items):
            b = next(b for b in offsets if b >= last.end)
            last.items.append(Pause(PauseKind.FULL_STOP, b, b))
    doc.paragraphs[:] = paragraphs
    return doc


def plain_line_pauses(doc: Text) -> None:
    """Read consecutive short lines as separate utterances and longer wraps with a pause."""
    for para in doc.paragraphs:
        lines = doc.text[para.start : para.end].splitlines(keepends=True)
        if len(lines) < 2:
            continue
        pauses = {}
        offset = para.start
        for line, following in itertools.pairwise(lines):
            offset += len(line)
            stop = max(len(line.split()), len(following.split())) <= 5 or re.match(
                r"\s*\d+[.)]\s", following
            )
            pauses[offset] = PauseKind.FULL_STOP if stop else PauseKind.COMMA

        sentences = []
        for sentence in para.sentences:
            pieces: list[Item] = []
            previous = None
            for item in sentence.items:
                if previous is not None and previous.end <= item.start:
                    # Only inspect the gap between spoken items, never split an expansion.
                    gap = doc.text[previous.end : item.start]
                    if "\n" in gap or "\r" in gap:
                        at = previous.end + max(gap.rfind("\n"), gap.rfind("\r")) + 1
                        kind = pauses.get(at)
                        if kind is PauseKind.FULL_STOP:
                            if not _ends_with_terminal(pieces):
                                pieces.append(Pause(kind, previous.end, previous.end))
                            sentences.append(Sentence(pieces, pieces[0].start, previous.end))
                            pieces = []
                        elif kind is PauseKind.COMMA and not isinstance(previous, Pause):
                            pieces.append(Pause(kind, previous.end, previous.end))
                pieces.append(item)
                previous = item
            if pieces:
                sentences.append(Sentence(pieces, pieces[0].start, sentence.end))
        para.sentences[:] = sentences
