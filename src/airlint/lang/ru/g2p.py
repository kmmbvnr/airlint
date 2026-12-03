"""Rule-based Russian grapheme-to-phoneme conversion (#5).

espeak-ng is GPL, so it is not used in-process (#2). Russian spelling maps to sound
regularly once stress is known. This module implements the standard rules:

- consonant palatalisation before е ё и ю я ь; ж ш ц always hard, ч щ й always soft;
- iotation of е ё ю я at the start of a word, after a vowel and after ь/ъ;
- vowel reduction (Moscow norm): unstressed о/а → ɐ in the first pretonic syllable and at
  the start of a word, ə elsewhere; after soft consonants е/я/а → ɪ; у → ʊ;
- regressive voicing assimilation inside a word, final devoicing, and assimilation of the
  vowelless prepositions в, к, с to the next word;
- common spelling exceptions (что, конечно, -ого/-его, -тся/-ться, сч, silent consonants);
- double consonants become one long phoneme ("ː").

Symbols follow the espeak-ng IPA inventory so level 2 (#10) can feed them to Piper.
The output is an approximation for timing and articulation checks, not a dictionary
transcription.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass

from airlint.phonetics import Phoneme, PhonemeClass, Syllable, Text, Token

VOWEL_LETTERS = frozenset("аеёиоуыэюя")
SOFTENING_VOWELS = frozenset("еёиюя")
IOTATED = frozenset("еёюя")
ALWAYS_HARD = frozenset("жшц")
ALWAYS_SOFT = frozenset("чщй")

CONSONANTS: dict[str, str] = {
    "б": "b", "в": "v", "г": "ɡ", "д": "d", "ж": "ʐ", "з": "z", "й": "j", "к": "k",
    "л": "l", "м": "m", "н": "n", "п": "p", "р": "r", "с": "s", "т": "t", "ф": "f",
    "х": "x", "ц": "ts", "ч": "tɕ", "ш": "ʂ", "щ": "ɕː",
}  # fmt: skip

CLASS_OF: dict[str, PhonemeClass] = {
    **dict.fromkeys(("b", "d", "ɡ"), PhonemeClass.VOICED_STOP),
    **dict.fromkeys(("p", "t", "k"), PhonemeClass.VOICELESS_STOP),
    **dict.fromkeys(("v", "z", "ʐ", "ʑ", "ɣ"), PhonemeClass.VOICED_FRICATIVE),
    **dict.fromkeys(("f", "s", "ʂ", "ɕ", "x"), PhonemeClass.VOICELESS_FRICATIVE),
    **dict.fromkeys(("ts", "tɕ", "dz", "dʑ"), PhonemeClass.AFFRICATE),
    **dict.fromkeys(("m", "n"), PhonemeClass.NASAL),
    **dict.fromkeys(("l", "r"), PhonemeClass.LIQUID),
    "j": PhonemeClass.GLIDE,
}
VOICED_TO_VOICELESS = {"b": "p", "d": "t", "ɡ": "k", "v": "f", "z": "s", "ʐ": "ʂ", "ʑ": "ɕ",
                       "ɣ": "x", "dz": "ts", "dʑ": "tɕ"}  # fmt: skip
VOICELESS_TO_VOICED = {v: k for k, v in VOICED_TO_VOICELESS.items() if k not in ("v",)}
VOICELESS_TO_VOICED["f"] = "v"

# Whole-word spelling exceptions (pronounced form, same letters otherwise).
WORD_EXCEPTIONS = {
    "что": "што",
    "чтобы": "штобы",
    "ничто": "ништо",
    "конечно": "конешно",
    "скучно": "скушно",
    "нарочно": "нарошно",
    "сегодня": "севодня",
    "его": "ево",
}
# -ого/-его endings read as -ово/-ево, except where г belongs to the root.
_OGO_STOPLIST = frozenset(
    "много немного строго нестрого дорого недорого убого полого отлого".split()
)
_OGO = re.compile(r"(?<=[ео])г(?=о$)")
# (pattern, replacement) on the letter string. A replacement is never longer than its match;
# output letters map to source letters left to right.
_REWRITES = [
    (re.compile(r"ть?с(?=я$)"), "ц"),  # -тся / -ться
    (re.compile(r"[сз]ч"), "щ"),  # счастье, извозчик
    (re.compile(r"(?<=[сз])т(?=[нл])"), ""),  # честный, счастливый
    (re.compile(r"(?<=з)д(?=н)"), ""),  # поздно
    (re.compile(r"вств"), "ств"),  # чувство
    (re.compile(r"л(?=нц)"), ""),  # солнце
    (re.compile(r"(?<=р)д(?=ц)"), ""),  # сердце
    (re.compile(r"д(?=ц)"), ""),  # двадцать, молодцы
]


@dataclass(slots=True)
class _Letter:
    ch: str
    src: int  # index into token.norm
    stressed: bool = False


@dataclass(slots=True)
class _Ph:
    symbol: str  # base symbol, without ʲ / ː
    src_start: int
    src_end: int
    soft: bool = False
    long: bool = False
    stressed: bool = False

    @property
    def is_vowel(self) -> bool:
        return self.symbol not in CLASS_OF

    def full(self) -> str:
        return self.symbol + ("ʲ" if self.soft else "") + ("ː" if self.long else "")


def _apply_rewrite(letters: list[_Letter], pattern: re.Pattern[str], repl: str) -> list[_Letter]:
    out: list[_Letter] = []
    word = "".join(lt.ch for lt in letters)
    pos = 0
    for m in pattern.finditer(word):
        out.extend(letters[pos : m.start()])
        matched = letters[m.start() : m.end()]
        for k, ch in enumerate(repl):
            src = matched[min(k, len(matched) - 1)] if matched else letters[m.start()]
            out.append(_Letter(ch, src.src, src.stressed))
        pos = m.end()
    out.extend(letters[pos:])
    return out


def _rewrite_word(letters: list[_Letter]) -> list[_Letter]:
    word = "".join(lt.ch for lt in letters)
    if word in WORD_EXCEPTIONS:
        target = WORD_EXCEPTIONS[word]
        return [_Letter(ch, lt.src, lt.stressed) for ch, lt in zip(target, letters, strict=True)]
    if word not in _OGO_STOPLIST and len(word) > 3:
        letters = _apply_rewrite(letters, _OGO, "в")
    for pattern, repl in _REWRITES:
        letters = _apply_rewrite(letters, pattern, repl)
    return letters


def _vowel(letter: str, stressed: bool, after_soft: bool, strong: bool, final: bool) -> str:
    if stressed:
        return {"а": "a", "я": "a", "о": "o", "ё": "o", "у": "u", "ю": "u", "ы": "ɨ",
                "и": "i", "э": "e", "е": "e"}[letter]  # fmt: skip
    if letter in "ую":
        return "ʊ"
    if letter == "ы":
        return "ɨ"
    if letter == "и":
        return "ɪ"
    if after_soft:
        return "ə" if final and letter == "я" else "ɪ"
    letter = {"я": "а", "ё": "о"}.get(letter, letter)  # after ц/ж/ш: тся → [tsə]
    if letter in "ао":
        return "ɐ" if strong else "ə"
    return "ɨ" if letter == "е" else "ɪ"  # жена, цена; unstressed э: этаж


def _letters_to_phonemes(letters: list[_Letter]) -> list[_Ph]:
    vowel_positions = [i for i, lt in enumerate(letters) if lt.ch in VOWEL_LETTERS]
    stressed_pos = next((i for i in vowel_positions if letters[i].stressed), None)
    pretonic = None
    if stressed_pos is not None:
        before = [i for i in vowel_positions if i < stressed_pos]
        pretonic = before[-1] if before else None
    out: list[_Ph] = []
    for i, lt in enumerate(letters):
        ch = lt.ch
        prev = letters[i - 1].ch if i else ""
        nxt = letters[i + 1].ch if i + 1 < len(letters) else ""
        if ch in CONSONANTS:
            symbol = CONSONANTS[ch]
            long = symbol.endswith("ː")
            symbol = symbol.rstrip("ː")
            soft = ch in ALWAYS_SOFT or (
                ch not in ALWAYS_HARD and (nxt in SOFTENING_VOWELS or nxt == "ь")
            )
            if ch in ("й", "ч", "щ"):
                soft = False  # inherently palatal symbols, no ʲ
            out.append(_Ph(symbol, lt.src, lt.src + 1, soft=soft, long=long))
        elif ch in VOWEL_LETTERS:
            iotated = ch in IOTATED and (i == 0 or prev in VOWEL_LETTERS or prev in ("ь", "ъ"))
            if ch == "и" and prev == "ь":
                iotated = True
            if iotated:
                out.append(_Ph("j", lt.src, lt.src + 1))
            after_soft = iotated or (
                bool(prev)
                and prev in CONSONANTS
                and prev not in ALWAYS_HARD
                and (ch in SOFTENING_VOWELS or prev in "чщ")
            )
            letter = "ы" if ch == "и" and prev in ALWAYS_HARD else ch
            strong = i in (pretonic, 0)  # first pretonic syllable, or word-initial
            out.append(
                _Ph(
                    _vowel(letter, lt.stressed, after_soft, strong, i == len(letters) - 1),
                    lt.src,
                    lt.src + 1,
                    stressed=lt.stressed,
                )
            )
    return out


def _is_obstruent(p: _Ph) -> bool:
    return p.symbol in VOICED_TO_VOICELESS or p.symbol in VOICELESS_TO_VOICED


def _set_voicing(p: _Ph, voiced: bool) -> None:
    if voiced and p.symbol in VOICELESS_TO_VOICED:
        p.symbol = VOICELESS_TO_VOICED[p.symbol]
    elif not voiced and p.symbol in VOICED_TO_VOICELESS:
        p.symbol = VOICED_TO_VOICELESS[p.symbol]


def _is_voiced(p: _Ph) -> bool:
    return p.symbol in VOICED_TO_VOICELESS


def _assimilate(phs: list[_Ph], devoice_final: bool) -> None:
    """Regressive voicing assimilation; в does not voice what precedes it."""
    for i in range(len(phs) - 1, -1, -1):
        p = phs[i]
        if not _is_obstruent(p):
            continue
        if i == len(phs) - 1:
            if devoice_final:
                _set_voicing(p, False)
            continue
        nxt = phs[i + 1]
        if _is_obstruent(nxt) and nxt.symbol != "v":
            _set_voicing(p, _is_voiced(nxt))


def _merge_geminates(phs: list[_Ph]) -> list[_Ph]:
    out: list[_Ph] = []
    for p in phs:
        prev = out[-1] if out else None
        if prev is not None and not p.is_vowel and prev.symbol == p.symbol and not prev.is_vowel:
            prev.long = True
            prev.soft = p.soft
            prev.src_end = p.src_end
        else:
            out.append(p)
    return out


def word_phonemes(
    norm: str, stress: int | None, *, devoice_final: bool = True, secondary: tuple[int, ...] = ()
) -> list[_Ph]:
    """Phonemes of one word; hyphenated parts are phonemised separately and joined."""
    result: list[_Ph] = []
    pos = 0
    for part in norm.split("-"):
        letters = [
            _Letter(ch, pos + k, stressed=(pos + k == stress or pos + k in secondary))
            for k, ch in enumerate(part)
            if ch.isalpha()
        ]
        if letters:
            phs = _letters_to_phonemes(_rewrite_word(letters))
            _assimilate(phs, devoice_final)
            result.extend(phs)
        pos += len(part) + 1
    return _merge_geminates(result)


def _syllabify(phs: list[Phoneme]) -> list[list[Phoneme]]:
    nuclei = [i for i, p in enumerate(phs) if p.is_vowel]
    if not nuclei:
        return [phs] if phs else []
    bounds = [0]
    for a, b in itertools.pairwise(nuclei):
        cluster = list(range(a + 1, b))
        if len(cluster) >= 2 and phs[cluster[0]].cls in (
            PhonemeClass.NASAL,
            PhonemeClass.LIQUID,
            PhonemeClass.GLIDE,
        ):
            bounds.append(cluster[1])  # кар-та, сол-нце
        else:
            bounds.append(a + 1)  # open syllables: ма-ма, сё-стры
    bounds.append(len(phs))
    return [phs[s:e] for s, e in itertools.pairwise(bounds)]


def _to_phonemes(token: Token, phs: list[_Ph]) -> list[Phoneme]:
    result = []
    for p in phs:
        if token.expanded:
            start, end = token.start, token.end
        else:
            start, end = token.start + p.src_start, token.start + p.src_end
        cls = PhonemeClass.VOWEL if p.is_vowel else CLASS_OF[p.symbol]
        result.append(Phoneme(p.full(), cls, start, end, stressed=p.stressed))
    return result


def phonemize_token(token: Token) -> None:
    vowelless = not any(ch in VOWEL_LETTERS for ch in token.norm)
    # A vowelless proclitic (в, с, к) keeps its voicing until the junction pass sees the next word.
    phs = word_phonemes(
        token.norm, token.stress, devoice_final=not vowelless, secondary=token.secondary_stresses
    )
    phonemes = _to_phonemes(token, phs)
    token.syllables = [
        Syllable(
            phonemes=group,
            stressed=any(p.stressed for p in group),
            start=min(p.start for p in group),
            end=max(p.end for p in group),
        )
        for group in _syllabify(phonemes)
    ]


# --- junction pass: assimilation inside a phrase, across word boundaries (#9) ---------------

_DENTAL_SIBILANTS = {"s": ("ʂ", "ɕ"), "z": ("ʐ", "ʑ")}  # before retroflex / before palatal
_RETROFLEX = frozenset({"ʂ", "ʐ"})
_PALATAL = frozenset({"ɕ", "ʑ", "tɕ", "dʑ"})


def split_symbol(symbol: str) -> tuple[str, bool, bool]:
    """ "sʲː" → ("s", soft=True, long=True)."""
    long = symbol.endswith("ː")
    base = symbol.removesuffix("ː")
    soft = base.endswith("ʲ")
    return base.removesuffix("ʲ"), soft, long


def _rewrite(p: Phoneme, base: str, soft: bool) -> None:
    _, _, long = split_symbol(p.symbol)
    p.symbol = base + ("ʲ" if soft else "") + ("ː" if long else "")
    p.cls = CLASS_OF[base]


def _assimilate_pair(left: Phoneme, right: Phoneme, across_words: bool) -> None:
    if left.is_vowel or right.is_vowel:
        return
    lb, ls, _ = split_symbol(left.symbol)
    rb, _, _ = split_symbol(right.symbol)
    if lb in _DENTAL_SIBILANTS and (rb in _RETROFLEX or rb in _PALATAL):
        retroflex, palatal = _DENTAL_SIBILANTS[lb]
        lb, ls = (retroflex if rb in _RETROFLEX else palatal), False  # с шестью, сшить, с чем
    obstruents = VOICED_TO_VOICELESS.keys() | VOICELESS_TO_VOICED.keys()
    # в does not voice what precedes it: «свой» keeps /s/.
    if across_words and lb in obstruents and rb in obstruents and rb != "v":
        if rb in VOICED_TO_VOICELESS:
            lb = VOICELESS_TO_VOICED.get(lb, lb)
        else:
            lb = VOICED_TO_VOICELESS.get(lb, lb)
    _rewrite(left, lb, ls)


def junction_pass(tokens: list[Token]) -> None:
    """Regressive assimilation over a run of tokens spoken without a pause.

    Inside a word: sibilant place (сшить → ʂː). Across words: sibilant place and voicing
    («с шестью» → /ʂ ʂ/, «год был» → /d b/, «в саду» → /f s/).
    """
    seq: list[tuple[Phoneme, int]] = [
        (p, i) for i, token in enumerate(tokens) for p in token.phonemes
    ]
    for k in range(len(seq) - 2, -1, -1):
        (left, li), (right, ri) = seq[k], seq[k + 1]
        _assimilate_pair(left, right, across_words=li != ri)


def phonemize(text: Text) -> Text:
    for sentence in text.sentences:
        run: list[Token] = []
        for item in sentence.items:
            if isinstance(item, Token):
                phonemize_token(item)
                run.append(item)
            else:
                junction_pass(run)
                run = []
        junction_pass(run)
    return text
