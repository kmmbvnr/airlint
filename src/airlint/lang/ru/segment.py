"""Russian segmentation: paragraphs, sentences (razdel), tokens and pause marks.

Output tokens are normalised (numbers, abbreviations and Latin expanded) but carry no stress
yet. All offsets point into the text passed in.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass

from razdel import sentenize, tokenize

from airlint.lang.ru import normalize as nz
from airlint.phonetics import Item, Paragraph, Pause, PauseKind, Sentence, Text, Token

# A blank line (only spaces/tabs on it) separates paragraphs.
_PARAGRAPH_BREAK = re.compile(r"(?>\r\n|\r|\n)[ \t\f\v]*(?:\r\n|\r|\n)\s*")

# Monosyllabic function words that are clitics: they carry no stress of their own.
CLITICS = frozenset(
    "а б без бы в во да для до ж же за и из к ко ли ль на над не ни но о об обо от ото "
    "по под пред при про с со у из-за из-под".split()
)
# Other function words: they keep their lexical stress.
FUNCTION_WORDS = CLITICS | frozenset(
    "через перед между около после ради вокруг кроме среди сквозь чтобы если когда "
    "пока хотя будто словно или либо тоже также зато однако поэтому потому что чем "
    "как где который которая которое которые которого которой которых ведь вот уже".split()
)

_PAUSES: dict[str, PauseKind] = {
    ",": PauseKind.COMMA,
    ";": PauseKind.SEMICOLON,
    ":": PauseKind.COLON,
    "—": PauseKind.DASH,
    "–": PauseKind.DASH,
    "−": PauseKind.DASH,
    "-": PauseKind.DASH,
    "--": PauseKind.DASH,
    "...": PauseKind.ELLIPSIS,
    "…": PauseKind.ELLIPSIS,
    ".": PauseKind.FULL_STOP,
}
_QUOTES = frozenset("«»\"„“”‘’‚'")
_BRACKETS = frozenset("()[]{}")


@dataclass(slots=True)
class _Raw:
    text: str
    start: int
    end: int


def pause_kind(text: str) -> PauseKind | None:
    if text in _PAUSES:
        return _PAUSES[text]
    if text and set(text) <= set("?!."):
        if "?" in text:
            return PauseKind.QUESTION
        if "!" in text:
            return PauseKind.EXCLAMATION
        return PauseKind.ELLIPSIS
    if text and set(text) <= _QUOTES:
        return PauseKind.QUOTE
    if text and set(text) <= _BRACKETS:
        return PauseKind.BRACKET
    return None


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


# «3. Потом…»: a number that ends one sentence while the next one starts in the same chunk.
_NUMBER_THEN_SENTENCE = re.compile(r"\d+[.!?…]+(?=\s+[«\"(—–-]?[А-ЯЁA-Z])")


# Razdel can keep a time unit and the next capitalised instruction in one span.
_EXTRA_SENTENCE_END = re.compile(
    r"(?:(?<=\d)\s*(?:ч|мин|сек|см)\.|(?<=[ \t])[.!?]+)(?=\s+[А-ЯЁA-Z])"
)


def split_sentences(text: str, start: int, end: int) -> list[tuple[int, int]]:
    """razdel sentences plus a post-filter: no split after «рис.», «табл.», «г.» + digit."""
    spans: list[tuple[int, int]] = []
    for s in sentenize(text[start:end]):
        s_start, s_end = start + s.start, start + s.stop
        if spans and _ends_with_number_abbreviation(text, *spans[-1]) and text[s_start].isdigit():
            m = _NUMBER_THEN_SENTENCE.match(text, s_start, s_end)
            split_at = m.end() if m else s_end
            spans[-1] = (spans[-1][0], split_at)
            rest = len(text[split_at:s_end]) - len(text[split_at:s_end].lstrip())
            if split_at + rest < s_end:
                spans.append((split_at + rest, s_end))
        elif spans and _continues_after_abbreviation(text, spans[-1], s_start):
            spans[-1] = (spans[-1][0], s_end)  # «Исх. № 147», «на 12 л. в 1 экз.» (#29)
        else:
            spans.append((s_start, s_end))
    result = []
    for left, right in spans:
        for match in _EXTRA_SENTENCE_END.finditer(text, left, right):
            result.append((left, match.end()))
            left = match.end()
            while left < right and text[left].isspace():
                left += 1
        result.append((left, right))
    return result


def _continues_after_abbreviation(text: str, prev: tuple[int, int], s_start: int) -> bool:
    """razdel split after a known abbreviation, and the sentence goes on (#29).

    It goes on when the abbreviation never ends a sentence («Исх. № 147», «Напр. Москва»), or
    when the next part starts with a lower-case letter or «№». Other abbreviations must be
    written in lower case, so initials («Л. Толстой») are not taken for «л.».
    """
    m = re.search(r"(\S+)\s*$", text[prev[0] : prev[1]])
    if not m:
        return False
    word = m.group(1)
    key = word.split("(")[-1]
    if key.lower() in nz.NEVER_FINAL:  # «Исх.» may open the sentence, so any case
        return True
    if key != key.lower() or key not in nz.ABBREVIATIONS:
        return False
    nxt = text[s_start]
    return nxt.islower() or nxt == "№"


def _ends_with_number_abbreviation(text: str, start: int, end: int) -> bool:
    m = re.search(r"(\S+)\s*$", text[start:end])
    return bool(m) and m.group(1).lower() in nz.NUMBER_ABBREVIATIONS


def _word(text: str, start: int, end: int, norm: str | None = None, *, expanded=False) -> Token:
    norm = norm if norm is not None else text.lower()
    return Token(
        text=text,
        norm=norm,
        start=start,
        end=end,
        is_function_word=not expanded and norm in FUNCTION_WORDS,
        expanded=expanded,
    )


def _expanded(raw_text: str, start: int, end: int, words: list[str]) -> list[Token]:
    return [_word(raw_text, start, end, w.lower(), expanded=True) for w in words if w]


def _spelled(raw_text: str, start: int, end: int, spelled: str) -> Token:
    """A spelled acronym is one word stressed on its last letter name: «эмгэ+у», «сиа+й»."""
    token = _word(raw_text, start, end, spelled, expanded=True)
    token.stress = max(i for i, ch in enumerate(spelled) if ch in nz.CYRILLIC_VOWELS)
    return token


def _match_abbreviation(raws: list[_Raw], i: int) -> tuple[int, str] | None:
    """Longest abbreviation starting at ``raws[i]``: (number of raw tokens, expansion)."""
    for n in (4, 3, 2, 1):
        if i + n > len(raws):
            continue
        key = "".join(r.text for r in raws[i : i + n]).lower()
        if key in nz.ABBREVIATIONS and (n == 1 or raws[i + n - 1].text == "."):
            return n, nz.ABBREVIATIONS[key]
    return None


def _merge_numbers(raws: list[_Raw], text: str) -> list[_Raw]:
    """Join «18», «:», «30» into «18:30» and «15», «000» into «15000» (thousands group)."""
    out: list[_Raw] = []
    for r in raws:
        prev = out[-1] if out else None
        if (
            prev is not None
            and len(out) >= 2
            and prev.text == ":"
            and prev.start == out[-2].end
            and r.start == prev.end
            and out[-2].text.isdigit()
            and r.text.isdigit()
        ):
            first = out[-2]
            out[-2:] = [_Raw(text[first.start : r.end], first.start, r.end)]
        elif (
            prev is not None
            and prev.text.isdigit()
            and len(r.text) == 3
            and r.text.isdigit()
            and text[prev.end : r.start] in (" ", " ", " ")
        ):
            out[-1] = _Raw(text[prev.start : r.end], prev.start, r.end)
        else:
            out.append(r)
    return out


def _merge_source_expressions(raws: list[_Raw], text: str, start: int, end: int) -> list[_Raw]:
    """Keep punctuation inside addresses and inflected percentages in the same source span."""
    spans = [
        (m.start(), m.end())
        for rx in (nz.URL, nz.EMAIL, nz.PERCENT_ADJECTIVE, nz.KEY_COMBO)
        for m in rx.finditer(text, start, end)
    ]
    if not spans:
        return raws
    out: list[_Raw] = []
    for r in raws:
        span = next(((a, b) for a, b in spans if a <= r.start and r.end <= b), None)
        if span is None:
            out.append(r)
        elif out and out[-1].start == span[0] and out[-1].end <= span[1]:
            continue  # already covered by the merged raw
        else:
            out.append(_Raw(text[span[0] : span[1]], span[0], span[1]))
    return out


def _tokens_for_word(t: str, start: int, end: int) -> list[Token]:
    """A word-like raw token: Cyrillic word, Latin word, acronym, or a hyphenated mix."""
    if nz.CYRILLIC_WORD.fullmatch(t):
        spelled = nz.expand_cyrillic_acronym(t)
        if spelled is not None:
            return [_spelled(t, start, end, spelled)]
        return [_word(t, start, end)]
    if nz.LATIN_WORD.fullmatch(t):
        roman = nz.roman_value(t) if len(t) >= 2 else None
        if roman is not None:
            return _expanded(t, start, end, nz.number_words(str(roman)))
        reading = nz.expand_latin(t)
        if nz.is_acronym(t) and reading == nz.spell(t):
            return [_spelled(t, start, end, reading)]
        return _expanded(t, start, end, reading.split())
    numeric = nz.expand_number(t)
    if numeric is not None:
        return _expanded(t, start, end, numeric)
    if nz.URL.fullmatch(t) or nz.EMAIL.fullmatch(t):  # one unit, no pause inside (#29)
        words: list[str] = []
        for part in nz.address_parts(t):
            words.extend(w.norm for w in _tokens_for_word(part, start, end) if w.norm)
        return _expanded(t, start, end, words)
    if nz.KEY_COMBO.fullmatch(t):
        return [
            token
            for key in re.finditer(r"[^+]+", t)
            for token in _tokens_for_word(key.group(), start + key.start(), start + key.end())
        ]
    for sep in ("-", "_"):  # «CI-сервер», «5-летний», «pg_dump»: split, keep offsets
        if sep not in t:
            continue
        tokens: list[Token] = []
        pos = start
        for part in t.split(sep):
            if part:
                tokens.extend(_tokens_for_word(part, pos, pos + len(part)))
            pos += len(part) + 1
        return tokens
    return []


def segment_sentence(text: str, start: int, end: int) -> Sentence:
    raws = []
    for raw in tokenize(text[start:end]):
        a, b = start + raw.start, start + raw.stop
        if raw.text.endswith(",") and raw.text[:-1].isdigit():
            # Razdel can emit «3,» when another quantity follows («S3, 5 ГБ»).
            raws.extend((_Raw(raw.text[:-1], a, b - 1), _Raw(",", b - 1, b)))
        else:
            raws.append(_Raw(raw.text, a, b))
    raws = _merge_source_expressions(_merge_numbers(raws, text), text, start, end)
    items: list[Item] = []
    i = 0
    while i < len(raws):
        r = raws[i]
        if (  # initials: «А. С. Пушкин»
            len(r.text) == 1
            and r.text.isupper()
            and nz.CYRILLIC_WORD.fullmatch(r.text)
            and i + 2 < len(raws)
            and raws[i + 1].text == "."
            and raws[i + 2].text[:1].isupper()
        ):
            items.extend(_expanded(r.text, r.start, r.end, [nz.spell(r.text)]))
            i += 2
            continue
        previous = raws[i - 1].text.lower() if i else ""
        abbr = _match_abbreviation(raws, i)
        if abbr is not None:
            n, expansion = abbr
            if r.text.lower() == "см" and nz.INTEGER.fullmatch(previous):
                value = int(re.sub(r"\D", "", previous))
                expansion = "сантиметров"
                if not 11 <= value % 100 <= 14:
                    if value % 10 == 1:
                        expansion = "сантиметр"
                    elif 2 <= value % 10 <= 4:
                        expansion = "сантиметра"
            if i >= 2 and previous.isdigit():
                prep = raws[i - 2].text.lower()
                singular = int(previous) % 10 == 1 and int(previous) % 100 != 11
                if expansion == "листов" and prep == "на":
                    expansion = "листе" if singular else "листах"
                elif expansion == "экземпляров" and prep == "в":
                    expansion = "экземпляре" if singular else "экземплярах"
            if expansion == "год" and re.fullmatch(r"\d{4}", previous):
                prep = raws[i - 2].text.lower() if i >= 2 else ""
                case = nz.year_case(prep, "г")
                expansion = {"g": "года", "d": "году", "p": "году"}.get(case, "год")
            elif expansion == "годы" and previous.endswith("-х"):
                expansion = "годах" if i >= 2 and raws[i - 2].text.lower() == "в" else "годов"
            last = raws[i + n - 1]
            items.extend(_expanded(text[r.start : last.end], r.start, last.end, expansion.split()))
            if i + n == len(raws) and last.text == ".":  # «и т. д.» ends the sentence too
                items.append(Pause(PauseKind.FULL_STOP, last.start, last.end))
            i += n
            continue
        if r.text.lower() in nz.DATA_UNITS and previous.isdigit():
            unit = nz.DATA_UNITS[r.text.lower()]
            n = int(previous)
            prep = raws[i - 2].text.lower() if i >= 2 else ""
            if (
                2 <= n % 10 <= 4
                and not 12 <= n % 100 <= 14
                and prep not in {"больше", "меньше", "до", "от", "из"}
            ):
                unit += "а"
            items.extend(_expanded(r.text, r.start, r.end, [unit]))
            i += 1
            continue
        kind = pause_kind(r.text)
        if kind is not None:
            items.append(Pause(kind, r.start, r.end))
        elif r.text in nz.SYMBOLS:
            reading = nz.SYMBOLS[r.text]
            if r.text == "%" and nz.DECIMAL.fullmatch(previous):
                reading = "процента"
            items.extend(_expanded(r.text, r.start, r.end, reading.split()))
        else:
            following = raws[i + 1].text.lower() if i + 1 < len(raws) else ""
            during = previous == "течение" and i >= 2 and raws[i - 2].text.lower() == "в"
            words = nz.expand_number(r.text, previous, following, during=during)
            if words is None:
                items.extend(_tokens_for_word(r.text, r.start, r.end))
            else:
                items.extend(_expanded(r.text, r.start, r.end, words))
        i += 1
    return Sentence(items=items, start=start, end=end)


def segment(text: str) -> Text:
    paragraphs: list[Paragraph] = []
    spans = split_paragraphs(text)
    for p_start, p_end in spans:
        sentences = [segment_sentence(text, s, e) for s, e in split_sentences(text, p_start, p_end)]
        paragraphs.append(Paragraph(sentences=sentences, start=p_start, end=p_end))
    for here, nxt in itertools.pairwise(paragraphs):
        if here.sentences:
            here.sentences[-1].items.append(Pause(PauseKind.PARAGRAPH, here.end, nxt.start))
    return Text(text=text, paragraphs=paragraphs)
