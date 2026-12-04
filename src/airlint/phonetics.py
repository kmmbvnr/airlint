"""Language-independent phonetic data model (#5).

``Text → Paragraph → Sentence → (Token | Pause)``, ``Token → Syllable → Phoneme``.
Every item carries ``start``/``end`` character offsets into the **original** text.

A number or abbreviation that expands into several spoken words becomes several tokens that
share the offsets of the written source (``expanded=True``). Their phonemes span the whole
source too, because there is no letter-by-letter mapping for them.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum


class PhonemeClass(StrEnum):
    VOWEL = "vowel"
    VOICED_STOP = "voiced_stop"
    VOICELESS_STOP = "voiceless_stop"
    VOICED_FRICATIVE = "voiced_fricative"
    VOICELESS_FRICATIVE = "voiceless_fricative"
    AFFRICATE = "affricate"
    NASAL = "nasal"
    LIQUID = "liquid"
    GLIDE = "glide"


class PauseKind(StrEnum):
    COMMA = "comma"
    SEMICOLON = "semicolon"
    COLON = "colon"
    DASH = "dash"
    ELLIPSIS = "ellipsis"
    FULL_STOP = "full_stop"
    QUESTION = "question"
    EXCLAMATION = "exclamation"
    PARAGRAPH = "paragraph"
    QUOTE = "quote"
    BRACKET = "bracket"
    SYNTAX = "syntax"  # an inhale point without punctuation, inserted by the syntax pass (#8)


@dataclass(slots=True)
class Phoneme:
    symbol: str  # IPA, espeak-ng inventory (e.g. "a", "ɐ", "tʲ", "ʂ", "j")
    cls: PhonemeClass
    start: int
    end: int
    stressed: bool = False  # vowels only

    @property
    def is_vowel(self) -> bool:
        return self.cls is PhonemeClass.VOWEL


@dataclass(slots=True)
class Syllable:
    phonemes: list[Phoneme]
    stressed: bool
    start: int
    end: int


@dataclass(slots=True)
class Token:
    text: str  # surface form as written (a slice of the original text)
    norm: str  # normalised spoken word, lower case, with ё restored ("четыре", "её")
    start: int
    end: int
    is_function_word: bool = False
    expanded: bool = False  # produced by number / abbreviation / Latin expansion
    stress: int | None = None  # index into ``norm`` of the stressed vowel; None = unstressed
    pos: str | None = None  # UD part of speech, filled by the parser (#8)
    dep: str | None = None  # UD relation to the head
    head: int | None = None  # index of the head in Sentence.tokens; None for the root
    feats: dict[str, str] = field(default_factory=dict)  # UD morphological features
    tts_seconds: float | None = None  # predicted speech time, level-2 backend (#10)
    pitch: list[float] = field(default_factory=list)  # predicted pitch per vowel (#10)
    syllables: list[Syllable] = field(default_factory=list)

    secondary_stresses: tuple[int, ...] = ()  # vowel offsets in preceding compound parts

    stress_unknown: bool = False  # the model supplied no stress for a multisyllabic word
    stress_guessed: bool = False  # duration uses a heuristic rather than a lexical stress
    pronunciations: tuple[tuple[str, ...], ...] = ()  # English ARPAbet, including stress 0/1/2
    pronunciation_source: str | None = None
    estimated_seconds: float | None = None  # duration-only fallback when no phones are known

    # Source end and duration of Kokoro quiet at the following word boundary.
    following_model_quiet: tuple[int, float] | None = None
    lemma: str | None = None  # English parser lemma for lexical subject/verb evidence

    @property
    def stressed_form(self) -> str:
        """``norm`` with "+" before the stressed vowel, e.g. "зам+ок"."""
        if self.stress is None:
            return self.norm
        form = self.norm[: self.stress] + "+" + self.norm[self.stress :]
        for offset in reversed(self.secondary_stresses):
            form = form[:offset] + "+" + form[offset:]
        return form

    @property
    def phonemes(self) -> list[Phoneme]:
        return [p for s in self.syllables for p in s.phonemes]


@dataclass(slots=True)
class Pause:
    kind: PauseKind
    start: int
    end: int
    refill: float | None = None  # overrides the configured refill (syntax pass, #8)
    optional: bool = False  # an inhale the reader takes only when the tank is low enough (#8)
    tts_seconds: float | None = None  # predicted duration, level-2 backend (#10)


Item = Token | Pause


@dataclass(slots=True)
class Sentence:
    items: list[Item]
    start: int
    end: int

    @property
    def tokens(self) -> list[Token]:
        return [i for i in self.items if isinstance(i, Token)]


@dataclass(slots=True)
class Paragraph:
    sentences: list[Sentence]
    start: int
    end: int


@dataclass(slots=True)
class Text:
    text: str
    paragraphs: list[Paragraph]

    @property
    def sentences(self) -> Iterator[Sentence]:
        for p in self.paragraphs:
            yield from p.sentences

    @property
    def tokens(self) -> Iterator[Token]:
        for s in self.sentences:
            yield from s.tokens
