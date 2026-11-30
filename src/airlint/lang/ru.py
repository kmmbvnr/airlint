"""Russian backend. The pipeline itself is implemented in #5."""

from __future__ import annotations

from typing import Any

from airlint.lang.base import LanguageBackend


class RussianBackend(LanguageBackend):
    code = "ru"

    def segment(self, text: str) -> Any:
        raise NotImplementedError("Russian segmentation lands in #5")

    def stress(self, segmented: Any) -> Any:
        raise NotImplementedError("Russian stress placement lands in #5")

    def phonemize(self, stressed: Any) -> Any:
        raise NotImplementedError("Russian G2P lands in #5")

    def parse(self, segmented: Any) -> Any:
        raise NotImplementedError("Russian dependency parsing lands in #8")
