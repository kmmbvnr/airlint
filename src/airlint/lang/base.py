"""Language layer interface.

Rules never touch language-specific code directly; they get a :class:`LanguageBackend`
from the lint context. Adding a language means adding a backend, not changing rules.

The data types these methods return (tokens, syllables, phonemes, parse trees) are defined
by the phonetic pipeline (#5); until then they are typed loosely.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from typing import Any


class ParserUnavailable(Exception):
    """The dependency parser cannot be loaded (model missing and not downloadable, #74)."""


class LanguageBackend(ABC):
    code: str

    @abstractmethod
    def segment(self, text: str) -> Any:
        """Split text into paragraphs, sentences, tokens and pause marks with offsets."""

    @abstractmethod
    def stress(self, segmented: Any) -> Any:
        """Place lexical stress on the tokens of a segmented text."""

    @abstractmethod
    def phonemize(self, stressed: Any) -> Any:
        """Turn stressed tokens into syllables and classed phonemes, keeping offsets."""

    @abstractmethod
    def parse(self, segmented: Any) -> Any:
        """Dependency-parse each sentence (used by syntax-aware rules)."""

    def analyze(self, text: str, breaks: Iterable[tuple[int, Any]] = ()) -> Any:
        """Segment, stress and phonemize in one call.

        ``breaks`` are document-structure pauses (offset, PauseKind) from Markdown (#16).
        """
        from airlint.structure import apply_breaks, plain_line_pauses, plain_list

        segmented = self.segment(text)
        numbered = plain_list(text)  # «1. …» lines in plain text (#29)
        if breaks or numbered.markers:
            segmented = apply_breaks(segmented, [*breaks, *numbered.breaks], numbered.markers)
        if not breaks:
            plain_line_pauses(segmented)
        return self.phonemize(self.stress(segmented))
