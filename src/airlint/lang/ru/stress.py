"""Stress placement and ё restoration behind a :class:`StressBackend` interface.

Backends (#5, PM decision):
- ``ruaccent``: RUAccent ``tiny2.1`` + dictionary (onnxruntime). Base install, no torch.
- ``silero``: silero-stress (torch). Installed with the extra ``airlint[neural]``.
- ``auto``: silero when importable, otherwise ruaccent.

Both mark stress with "+" before the vowel and restore ё. We feed them whole sentences
(context resolves homographs such as замок/замок), then map the marks back onto tokens.
"""

from __future__ import annotations

import importlib.util
import os
import warnings
from functools import cache
from typing import Protocol

from airlint.config import STRESS_BACKENDS
from airlint.lang.ru.normalize import CYRILLIC_VOWELS
from airlint.lang.ru.segment import CLITICS
from airlint.phonetics import Pause, PauseKind, Sentence, Text, Token


def quiet_third_party() -> None:
    """Keep stderr for airlint: no progress bars or advisories from Hugging Face libraries
    (e.g. transformers' "PyTorch was not found" on the base install)."""
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
    os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")
    try:
        from transformers.utils import logging as hf_logging
    except ImportError:
        return
    hf_logging.set_verbosity_error()
    hf_logging.disable_progress_bar()


class StressBackend(Protocol):
    name: str

    def accentuate(self, text: str) -> str:
        """Return ``text`` with "+" before each stressed vowel (ё may be restored)."""
        ...


class RuAccentStress:
    name = "ruaccent"

    def __init__(self, model: str = "tiny2.1") -> None:
        quiet_third_party()
        from ruaccent import RUAccent

        self._acc = RUAccent()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self._acc.load(omograph_model_size=model, use_dictionary=True)

    def accentuate(self, text: str) -> str:
        return self._acc.process_all(text)


class SileroStress:
    name = "silero"

    def __init__(self) -> None:
        quiet_third_party()
        from silero_stress import load_accentor

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self._acc = load_accentor("ru")

    def accentuate(self, text: str) -> str:
        return self._acc(text)


class StressBackendError(Exception):
    pass


def silero_available() -> bool:
    return importlib.util.find_spec("silero_stress") is not None


def load_stress_backend(name: str = "auto") -> StressBackend:
    if name not in STRESS_BACKENDS:
        raise StressBackendError(
            f"unknown stress backend {name!r} (choose from {', '.join(STRESS_BACKENDS)})"
        )
    if name == "silero" or (name == "auto" and silero_available()):
        try:
            return SileroStress()
        except ImportError as exc:
            raise StressBackendError(
                "stress_backend 'silero' needs the extra: pip install 'airlint[neural]'"
            ) from exc
    return RuAccentStress()


# --- mapping model output back onto tokens ---------------------------------------------


def _same_letter(a: str, b: str) -> bool:
    a, b = a.lower(), b.lower()
    return a == b or {a, b} == {"е", "ё"}


def align_marks(source: str, marked: str) -> tuple[str, set[int]] | None:
    """Strip "+" from ``marked`` and check it spells ``source``.

    Returns (restored text, indices into ``source`` of vowels marked as stressed), or None
    if the model changed the text in some other way.
    """
    restored: list[str] = []
    stressed: set[int] = set()
    i = 0
    pending = False
    for ch in marked:
        if ch == "+":
            pending = True
            continue
        if i >= len(source) or not _same_letter(ch, source[i]):
            return None
        if pending:
            stressed.add(i)
            pending = False
        restored.append(ch if ch.lower() == "ё" and source[i].lower() == "е" else source[i])
        i += 1
    if i != len(source):
        return None
    return "".join(restored), stressed


def fallback_stress(norm: str) -> int | None:
    """Stress for a word the model left unmarked: ё, else the only vowel, else penultimate."""
    if "ё" in norm:
        return norm.rindex("ё")
    vowels = [i for i, ch in enumerate(norm) if ch in CYRILLIC_VOWELS]
    if not vowels:
        return None
    return vowels[-2] if len(vowels) > 1 else vowels[0]


def _finish_token(token: Token, piece: str, marks: set[int]) -> None:
    if token.expanded and token.stress is not None:
        return  # stress fixed at segmentation (spelled acronyms)
    norm = piece.lower()
    if len(norm) == len(token.norm):  # only ё restoration / case may differ
        token.norm = norm
    vowels_marked = [i for i in marks if i < len(token.norm) and token.norm[i] in CYRILLIC_VOWELS]
    token.stress_unknown = token.stress_guessed = False
    if token.norm in CLITICS and not token.expanded:
        token.stress = None
    elif vowels_marked:
        token.stress = max(vowels_marked)  # compounds: the last stress is the primary one
    else:
        vowels = sum(ch in CYRILLIC_VOWELS for ch in token.norm)
        token.stress_unknown = vowels > 1 and "ё" not in token.norm
        lexical = _LEXICAL.get(token.norm)
        token.stress_guessed = token.stress_unknown and lexical is None
        token.stress = lexical.index("+") if lexical else fallback_stress(token.norm)


# Unambiguous lexical stresses also serve as readings of compound components.
_LEXICAL = {
    "это": "+это",
    "только": "т+олько",
    "или": "+или",
    "даже": "д+аже",
    "восемь": "в+осемь",
    "себе": "себ+е",
    "ноябрь": "но+ябрь",
    "своих": "сво+их",
    "северный": "с+еверный",
    "демо": "д+емо",
    "эспрессо": "эспр+ессо",
    "офлайн": "офл+айн",
}
_BOUND_PARTS = CLITICS | {"то", "ка", "либо", "нибудь", "таки"}


@cache
def _morphology():
    from pymorphy3 import MorphAnalyzer

    return MorphAnalyzer()


def _plural_subject(verb: str, noun: str) -> bool:
    """A plural transitive verb with an overt accusative noun supports subject «все»."""
    morph = _morphology()
    if not all({"VERB", "plur", "tran"} <= p.tag.grammemes for p in morph.parse(verb)):
        return False
    readings = morph.parse(noun)
    # Forms like «фары» have several noun cases. An adverb reading («дома»)
    # leaves the object role undecided, so retain the sentence model's reading.
    return all(p.tag.POS == "NOUN" for p in readings) and any(
        p.tag.case == "accs" for p in readings
    )


def _refine_readings(sentence: Sentence, backend: StressBackend) -> None:
    tokens = sentence.tokens
    for i, token in enumerate(tokens):
        if token.expanded:
            continue
        written = token.text.lower()
        following = tokens[i + 1].text.lower() if i + 1 < len(tokens) else ""
        previous = tokens[i - 1].text.lower() if i else ""
        reading = _LEXICAL.get(written)
        verb_index = 2 if following == "уже" else 1
        if (
            written == "все"
            and i == 0
            and len(tokens) >= verb_index + 2
            and sentence.items[: verb_index + 2] == tokens[: verb_index + 2]
            and _plural_subject(
                tokens[verb_index].text.lower(), tokens[verb_index + 1].text.lower()
            )
        ):
            reading = "вс+е"
        elif written == "самое" and following.endswith(("ое", "ее")):
            reading = "с+амое"
        elif written == "берег" and previous in {"укрепит", "укрепить", "укрепили", "на"}:
            reading = "б+ерег"
        elif written == "счета" and previous == "и" and i >= 2 and tokens[i - 2].norm == "оплата":
            reading = "счет+а"
        if reading:
            token.norm = written
            token.stress = reading.index("+")
        if "-" not in written:
            continue
        parts = written.split("-")
        if (
            len(parts) == 2
            and parts[1] in {"таки", "ка"}
            and token.stress is not None
            and token.stress > len(parts[0])
        ):
            host = token.norm[: len(parts[0])]
            aligned = align_marks(host, backend.accentuate(host))
            restored, marks = aligned if aligned else (host, set())
            token.norm = restored + "-" + parts[1]
            token.stress = max(marks) if marks else fallback_stress(restored)
        if any(part in _BOUND_PARTS for part in parts):
            continue
        offsets = []
        restored = []
        start = 0
        for index, part in enumerate(parts):
            if not any(ch in CYRILLIC_VOWELS for ch in part):
                restored.append(part)
            elif index == len(parts) - 1 and token.stress is not None and token.stress >= start:
                restored.append(token.norm[start:])
                offsets.append(token.stress)
            else:
                marked = _LEXICAL.get(part)
                if part == "счета" and parts[-1] == "фактуры":
                    marked = "счет+а"
                aligned = align_marks(part, marked or backend.accentuate(part))
                norm, marks = aligned if aligned else (part, set())
                stress = max(marks) if marks else fallback_stress(norm)
                if stress is not None:
                    offsets.append(start + stress)
                restored.append(norm)
            start += len(part) + 1
        if offsets:
            token.norm = "-".join(restored)
            token.stress = offsets[-1]
            token.secondary_stresses = tuple(offsets[:-1])


def _sentence_input(text: Text, sentence: Sentence) -> tuple[str, list[tuple[Token, int, int]]]:
    parts: list[str] = []
    spans: list[tuple[Token, int, int]] = []
    pos = 0
    for item in sentence.items:
        if isinstance(item, Pause):
            if item.kind is PauseKind.PARAGRAPH:
                continue
            piece = text.text[item.start : item.end]
        else:
            piece = item.norm if item.expanded else item.text
        if parts:
            pos += 1  # the joining space
        if isinstance(item, Token):
            spans.append((item, pos, pos + len(piece)))
        parts.append(piece)
        pos += len(piece)
    return " ".join(parts), spans


def stress_sentence(text: Text, sentence: Sentence, backend: StressBackend) -> None:
    source, spans = _sentence_input(text, sentence)
    if not spans:
        return
    aligned = align_marks(source, backend.accentuate(source)) if source.strip() else None
    if aligned is not None:
        restored, marks = aligned
        for token, a, b in spans:
            _finish_token(token, restored[a:b], {m - a for m in marks if a <= m < b})
        return
    for token, a, b in spans:  # the model rewrote the sentence: do it word by word
        piece = source[a:b]
        word = align_marks(piece, backend.accentuate(piece))
        restored, marks = word if word is not None else (piece, set())
        _finish_token(token, restored, marks)


def apply_stress(text: Text, backend: StressBackend) -> Text:
    for sentence in text.sentences:
        stress_sentence(text, sentence, backend)
        _refine_readings(sentence, backend)
    return text
