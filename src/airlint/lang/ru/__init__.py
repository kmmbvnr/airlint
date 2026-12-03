"""Russian backend: razdel segmentation, RUAccent / silero stress, rule-based G2P (#5)."""

from __future__ import annotations

from typing import Any

from airlint.lang.base import LanguageBackend
from airlint.phonetics import Text


class RussianBackend(LanguageBackend):
    code = "ru"

    def __init__(self, stress_backend: str = "auto", parser: str = "spacy") -> None:
        self.stress_backend_name = stress_backend
        self._stress: Any = None  # loaded on first use, then reused
        self.parser_name = parser
        self._parser: Any = None

    def segment(self, text: str) -> Text:
        from airlint.lang.ru.segment import segment

        return segment(text)

    def stress(self, segmented: Text) -> Text:
        if not any(segmented.tokens):
            return segmented

        from airlint.lang.ru.stress import apply_stress, load_stress_backend

        if self._stress is None:
            self._stress = load_stress_backend(self.stress_backend_name)
        return apply_stress(segmented, self._stress)

    def phonemize(self, stressed: Text) -> Text:
        from airlint.lang.ru.g2p import phonemize

        return phonemize(stressed)

    def parse(self, segmented: Text) -> Text:
        if not any(segmented.tokens):
            return segmented

        from airlint.lang.base import ParserUnavailable
        from airlint.lang.ru.parse import SpacyParser, StanzaParser, parse

        if self._parser is False:  # failed before: do not retry (or warn) for every file
            raise ParserUnavailable("syntax model unavailable")
        if self._parser is None:
            try:
                self._parser = StanzaParser() if self.parser_name == "stanza" else SpacyParser()
            except ParserUnavailable:
                self._parser = False
                raise
        return parse(segmented, self._parser)
