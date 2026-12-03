"""US English front end. Imported lazily so Russian runs do not load the dictionary."""

from __future__ import annotations

from airlint.lang.base import LanguageBackend
from airlint.phonetics import Text


class EnglishBackend(LanguageBackend):
    code = "en"

    def __init__(self, stress_backend="auto", pronunciations=()):
        self.overrides = dict(pronunciations)

    def segment(self, text: str) -> Text:
        from .segment import segment

        return segment(text)

    def stress(self, segmented: Text) -> Text:
        from .pronunciation import dictionary, guess, select_readings

        entries = dictionary()
        for sentence in segmented.sentences:
            previous = ""
            for t in sentence.tokens:
                word = t.norm
                lookup = word.replace(".", "")
                if word in self.overrides:
                    t.pronunciations = (tuple(self.overrides[word].split()),)
                    t.pronunciation_source = "override"
                else:
                    readings = select_readings(lookup, previous, entries.get(lookup, ()))
                    # A written initialism can have several lexical stresses without a clash.
                    initialism = "." in word or (
                        t.text.isupper()
                        and (
                            lookup in {"us", "uk", "eu", "un", "fbi", "cia", "cpu", "html", "sql"}
                            or (len(lookup) > 1 and not any(c in "aeiouy" for c in lookup))
                        )
                    )
                    if initialism and lookup.isascii() and lookup.isalpha():
                        if all(c in entries for c in lookup) and (
                            not readings or "." in word or lookup in {"us", "uk", "eu", "un"}
                        ):
                            readings = (tuple(p for c in lookup for p in entries[c][-1]),)
                        t.pronunciation_source = "initialism"
                    elif readings:
                        t.pronunciation_source = "cmudict" if len(readings) == 1 else "variants"
                    else:
                        prediction = guess(lookup)
                        readings = (prediction,) if prediction else ()
                        t.pronunciation_source = "estimated" if prediction else "unknown"
                    t.pronunciations = readings
                previous = word
        return segmented

    def phonemize(self, stressed: Text) -> Text:
        from .pronunciation import syllabify

        for t in stressed.tokens:
            if t.pronunciations:
                t.syllables = syllabify(t, t.pronunciations[0])
        return stressed

    def parse(self, segmented: Text) -> Text:
        # English AIR002 checks tightly delimited insertions in the original text.
        return segmented
