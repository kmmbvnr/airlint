"""Russian backend: razdel segmentation, RUAccent / silero stress, rule-based G2P (#5)."""

from __future__ import annotations

from typing import Any

from airlint.lang.base import LanguageBackend
from airlint.phonetics import Text


class RussianBackend(LanguageBackend):
    code = "ru"

    def __init__(self, stress_backend: str = "auto") -> None:
        self.stress_backend_name = stress_backend
        self._stress: Any = None  # loaded on first use, then reused

    def segment(self, text: str) -> Text:
        from airlint.lang.ru.segment import segment

        return segment(text)

    def stress(self, segmented: Text) -> Text:
        from airlint.lang.ru.stress import apply_stress, load_stress_backend

        if self._stress is None:
            self._stress = load_stress_backend(self.stress_backend_name)
        return apply_stress(segmented, self._stress)

    def phonemize(self, stressed: Text) -> Text:
        from airlint.lang.ru.g2p import phonemize

        return phonemize(stressed)

    def parse(self, segmented: Any) -> Any:
        raise NotImplementedError("Russian dependency parsing lands in #8")

    def analyze(self, text: str) -> Text:
        """Segment, stress and phonemize in one call."""
        return self.phonemize(self.stress(self.segment(text)))
