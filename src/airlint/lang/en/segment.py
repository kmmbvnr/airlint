"""US-English source tokens and sentence boundaries. Expansions retain the written span."""

from __future__ import annotations

import itertools
import re
import unicodedata
from decimal import Decimal
from functools import cache

from airlint.phonetics import Item, Paragraph, Pause, PauseKind, Sentence, Text, Token

_LETTERS = r"(?:[^\W\d_][\u0300-\u036f]*)+"
_WORD = rf"{_LETTERS}(?:['’]{_LETTERS})*"
_CLOCK = re.compile(r"(?<![\w:])(?:[01]?[0-9]|2[0-3]):[0-5][0-9](?![0-9:])")
_TIME_SUFFIX = re.compile(r"[ \t]*(?:[ap]\.?m)\b", re.I)
_CLOCK_CUES = {"at", "by", "from", "until", "around", "before", "after", "between"}
_NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"
_DOTTED_VERSION = re.compile(r"[0-9]+(?:\.[0-9]+)+\b")
_VERSION_CONTEXT = {"python", "version", "release"}
_VERSION = rf"v{_DOTTED_VERSION.pattern}"
_TOKEN = re.compile(
    rf"{_VERSION}|\$?{_NUMBER}(?:st|nd|rd|th|%|km|cm|mm|kg|mg|mph)?\b%?|"
    rf"(?:[a-z]\.){{2,}}|(?:mr|mrs|ms|dr|prof|sr|jr|st)\.|(?-i:[A-Z]\.)(?=\s+(?-i:[A-Z]))|{_WORD}|\.{{3}}|[!?]+|[^\w\s]",
    re.I,
)
_TITLES = {
    "dr.": "doctor",
    "mr.": "mister",
    "mrs.": "missus",
    "ms.": "miz",
    "prof.": "professor",
    "jr.": "junior",
    "sr.": "senior",
}
_UNITS = {
    "km": "kilometer",
    "cm": "centimeter",
    "mm": "millimeter",
    "kg": "kilogram",
    "mg": "milligram",
    "mph": "miles per hour",
}
_MEASURE = re.compile(r"\s*(?:%|(?:seconds?|percent|" + "|".join(_UNITS) + r")\b)", re.I)
_PAUSE = {
    ".": PauseKind.FULL_STOP,
    ",": PauseKind.COMMA,
    ":": PauseKind.COLON,
    ";": PauseKind.SEMICOLON,
    "—": PauseKind.DASH,
    "–": PauseKind.DASH,
    "…": PauseKind.ELLIPSIS,
    "...": PauseKind.ELLIPSIS,
}
FUNCTION = frozenset(
    "a an the and or but for nor so yet as at by in of on to "
    "from with than that which who whom whose "
    "this those these i we you it he she they my his her our their your is are was were be been "
    "do did does can could should will would had has have whether if because although "
    "can't won't isn't aren't wasn't weren't didn't couldn't wouldn't shouldn't".split()
)


@cache
def _numbers():
    import inflect

    return inflect.engine()


def _cardinal(digits: str) -> list[str]:
    if len(digits) > 18:
        return [_numbers().number_to_words(n) for n in digits]
    return re.findall("[a-z]+", _numbers().number_to_words(digits, andword=""))


def _expanded(form: str, preceding: str, *, version: bool) -> list[str]:
    word = unicodedata.normalize("NFC", form.lower())
    if ":" in form and _CLOCK.fullmatch(form):
        hours, minutes = form.split(":")
        words = _cardinal(str(int(hours)))
        if int(minutes):
            if minutes.startswith("0"):
                words.append("oh")
            words.extend(_cardinal(str(int(minutes))))
        return words
    if version:
        parts = word.removeprefix("v").split(".")
        words = ["version"] if word.startswith("v") else []
        for i, part in enumerate(parts):
            if i:
                words.append("point")
            if len(part) > 1 and part.startswith("0"):
                words.extend(_numbers().number_to_words(n) for n in part)
            else:
                words.extend(_cardinal(part))
        return words
    if word in _TITLES:
        return [_TITLES[word]]
    if word in _UNITS and re.fullmatch(_NUMBER, preceding):
        unit = _UNITS[word]
        return (
            unit if word == "mph" or Decimal(preceding.replace(",", "")) == 1 else unit + "s"
        ).split()
    if word == "st.":
        return ["street" if preceding and preceding[:1].isupper() else "saint"]
    number = re.fullmatch(rf"(\$?)({_NUMBER})(st|nd|rd|th|%|km|cm|mm|kg|mg|mph)?", word)
    if not number:
        return [word.replace("’", "'")]
    currency, digits, unit = number.groups()
    digits = digits.replace(",", "")
    whole, point, decimals = digits.partition(".")
    if unit in {"st", "nd", "rd", "th"} and not point and len(whole) <= 18:
        return re.findall(
            "[a-z]+", _numbers().number_to_words(_numbers().ordinal(whole), andword="")
        )
    if currency and len(decimals) <= 2:
        words = [*_cardinal(whole), "dollar" if whole.lstrip("0") == "1" else "dollars"]
        cents = int(decimals.ljust(2, "0"))
        if cents:
            words += ["and", *_cardinal(str(cents)), "cent" if cents == 1 else "cents"]
        return words
    if (
        not point
        and not unit
        and not currency
        and preceding.lower() in {"in", "since", "during", "by"}
        and len(whole) == 4
        and 1100 <= int(whole) <= 2099
        and whole[1:3] != "00"
    ):
        first, second = whole[:2], whole[2:]
        if second == "00":
            return [*_cardinal(first), "hundred"]
        return [*_cardinal(first), *(["oh"] if second.startswith("0") else []), *_cardinal(second)]
    words = _cardinal(whole)
    if point:
        words += ["point", *(_numbers().number_to_words(n) for n in decimals)]
    if unit == "%":
        words.append("percent")
    if unit in _UNITS:
        measure = _UNITS[unit]
        words.extend((measure if unit == "mph" or Decimal(digits) == 1 else measure + "s").split())
    return words


def _sentence(text: str, start: int, end: int) -> Sentence:
    items: list[Item] = []
    preceding = ""
    cursor = start
    while match := _TOKEN.search(text, cursor, end):
        version = bool(re.fullmatch(_VERSION, match[0], re.I))
        if preceding.lower() in _VERSION_CONTEXT:
            dotted = _DOTTED_VERSION.match(text, match.start(), end)
            if (
                dotted
                and dotted.end() >= match.end()
                and not _MEASURE.match(text, dotted.end(), end)
            ):
                match = dotted
                version = True
        clock = _CLOCK.match(text, match.start(), end)
        if clock and (
            preceding.lower() in _CLOCK_CUES
            or _TIME_SUFFIX.match(text, clock.end(), end)
            or (not items and not text[clock.end() : end].strip(" .!?"))
        ):
            match = clock
        cursor = match.end()
        form = match[0]
        a, b = match.span()
        kind = _PAUSE.get(form)
        if form[0] in "!?":
            kind = PauseKind.QUESTION if "?" in form else PauseKind.EXCLAMATION
        if kind is not None:
            items.append(Pause(kind, a, b))
        elif form[0].isalnum() or (form.startswith("$") and len(form) > 1):
            # At a clock time AM/PM denotes the initials, even without written dots.
            norm_form = form
            if form.lower() in {"am", "pm"} and (
                _CLOCK.fullmatch(preceding) or re.fullmatch(r"(?:0?[1-9]|1[0-2])", preceding)
            ):
                norm_form = ".".join(form.lower()) + "."
            for norm in _expanded(norm_form, preceding, version=version):
                items.append(
                    Token(
                        form,
                        norm,
                        a,
                        b,
                        is_function_word=norm in FUNCTION,
                        expanded=norm != form.lower().replace("’", "'"),
                    )
                )
            if form.endswith(".") and not text[b:end].strip():
                items.append(Pause(PauseKind.FULL_STOP, b - 1, b))
        preceding = form
    return Sentence(items, start, end)


def segment(text: str) -> Text:
    import pysbd

    from airlint.structure import split_paragraphs

    paragraphs = []
    # pySBD keeps mutable intermediate state: make one segmenter per document.
    splitter = pysbd.Segmenter(language="en", clean=False, char_span=True)
    for a, b in split_paragraphs(text):
        sentences = []
        for part in splitter.segment(text[a:b]):
            start = a + part.start
            end = start + len(part.sent.rstrip())
            if start < end:
                sentences.append(_sentence(text, start, end))
        if sentences:
            paragraphs.append(Paragraph(sentences, a, b))
    for paragraph, following in itertools.pairwise(paragraphs):
        paragraph.sentences[-1].items.append(
            Pause(PauseKind.PARAGRAPH, paragraph.end, following.start)
        )
    return Text(text, paragraphs)
