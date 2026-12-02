"""Turn written forms that are not plain Russian words into spoken Russian words.

Numbers, times, versions, symbols, abbreviations and Latin words are expanded here, before
stress placement, because the stress models leave them untouched (#2). Case agreement is
not modelled: «в 2024 году» becomes «две тысячи двадцать четыре». For breath timing the
syllable count matters, and the nominative is close enough.
"""

from __future__ import annotations

import itertools
import re
from decimal import Decimal, InvalidOperation

from num2words import num2words

CYRILLIC_VOWELS = frozenset("аеёиоуыэюя")
_CYR = "А-Яа-яЁё"
CYRILLIC_WORD = re.compile(rf"[{_CYR}]+(?:-[{_CYR}]+)*")
LATIN_WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)?")
INTEGER = re.compile(r"\d+(?:[ \u00a0\u202f]\d{3})*")  # 15 000 (thousands groups)
TIME = re.compile(r"\d{1,2}:\d{2}")
DECIMAL = re.compile(r"\d+,\d+")
DOTTED_DIGITS = re.compile(r"\d+(?:\.\d+)+")  # versions 3.12, dates 01.02.2024
ORDINAL = re.compile(rf"(\d+)-(?:[{_CYR}]{{1,3}})")  # 1-й, 2-го, 21-м
ROMAN = re.compile(r"[IVX]{2,6}|[IVX]")
# A URL or an e-mail address is read as one unit, with no pause inside (#29).
URL = re.compile(r"(?:https?://|www\.)[^\s<>«»\"()]*[^\s<>«»\"().,;:!?]")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_ADDRESS_PARTS = re.compile(r"[A-Za-zА-Яа-яЁё]+|\d+|[.@/]")
_ADDRESS_SYMBOLS = {".": "точка", "@": "собака", "/": "слэш"}


def address_parts(text: str) -> list[str]:
    """«https://www.example.com/docs» → «example», «точка», «com», «слэш», «docs»."""
    text = re.sub(r"^(?:https?://)?(?:www\.)?", "", text).rstrip("/")
    return [_ADDRESS_SYMBOLS.get(p, p) for p in _ADDRESS_PARTS.findall(text)]


# Abbreviations, keyed by their compact lower-case written form (dots kept, spaces removed).
ABBREVIATIONS: dict[str, str] = {
    "т.е.": "то есть",
    "т.д.": "так далее",
    "т.п.": "тому подобное",
    "т.к.": "так как",
    "т.н.": "так называемый",
    "н.э.": "нашей эры",
    "др.": "другие",
    "пр.": "прочее",
    "см.": "смотри",
    "рис.": "рисунок",
    "табл.": "таблица",
    "стр.": "страница",
    "с.": "страница",
    "ст.": "статья",
    "г.": "год",
    "гг.": "годы",
    "в.": "век",
    "вв.": "века",
    "им.": "имени",
    "ул.": "улица",
    "д.": "дом",
    "руб.": "рублей",
    "коп.": "копеек",
    "тыс.": "тысяч",
    "млн.": "миллионов",
    "млрд.": "миллиардов",
    "млн": "миллионов",
    "млрд": "миллиардов",
    "кг": "килограмм",
    "км": "километров",
    "см": "сантиметров",
    "мм": "миллиметров",
    # Office and reference abbreviations (#29): razdel took their dot for a full stop.
    "исх.": "исходящий",
    "вх.": "входящий",
    "л.": "листов",
    "экз.": "экземпляров",
    "напр.": "например",
    "ч.": "часов",
    "мин.": "минут",
    "сек.": "секунд",
    "тел.": "телефон",
    "обл.": "область",
    "п.": "пункт",
}
# Abbreviations that never end a sentence: the next word continues it, even capitalised.
NEVER_FINAL = frozenset(
    {"исх.", "вх.", "напр.", "см.", "рис.", "табл.", "стр.", "тел.", "ул.", "им.", "№"}
)
# Abbreviations whose dot is often followed by a digit; razdel splits a sentence there (#2).
NUMBER_ABBREVIATIONS = frozenset({"рис.", "табл.", "с.", "ст.", "стр.", "г.", "гг.", "п.", "№"})

SYMBOLS: dict[str, str] = {
    "%": "процентов",
    "‰": "промилле",
    "₽": "рублей",
    "$": "долларов",
    "€": "евро",
    "№": "номер",
    "&": "и",
    "+": "плюс",
    "=": "равно",
    "§": "параграф",
    "°": "градусов",
    "×": "на",
}

RU_LETTER_NAMES: dict[str, str] = dict(
    zip(
        "абвгдеёжзийклмнопрстуфхцчшщъыьэюя",
        "а бэ вэ гэ дэ е ё жэ зэ и йот ка эл эм эн о пэ эр эс тэ у эф ха цэ че ша ща "
        "ер ы мягкий э ю я".split(),
        strict=True,
    )
)
LATIN_LETTER_NAMES: dict[str, str] = dict(
    zip(
        "abcdefghijklmnopqrstuvwxyz",
        "эй би си ди и эф джи эйч ай джей кей эл эм эн оу пи кью ар эс ти ю ви дабл-ю экс "
        "уай зед".split(),
        strict=True,
    )
)

# Latin → Cyrillic transliteration for reading Latin words; digraphs first.
_LATIN_DIGRAPHS = [
    ("sch", "ш"),
    ("sh", "ш"),
    ("ch", "ч"),
    ("th", "т"),
    ("ph", "ф"),
    ("ck", "к"),
    ("qu", "кв"),
    ("oo", "у"),
    ("ee", "и"),
    ("ea", "и"),
    ("ou", "ау"),
    ("ai", "эй"),
    ("ay", "эй"),
    ("wh", "в"),
    ("kh", "х"),
    ("zh", "ж"),
]
_LATIN_SINGLE = {
    "a": "а", "b": "б", "c": "к", "d": "д", "e": "е", "f": "ф", "g": "г", "h": "х",
    "i": "и", "j": "дж", "k": "к", "l": "л", "m": "м", "n": "н", "o": "о", "p": "п",
    "q": "к", "r": "р", "s": "с", "t": "т", "u": "у", "v": "в", "w": "в", "x": "кс",
    "y": "и", "z": "з",
}  # fmt: skip


def number_words(digits: str) -> list[str]:
    return num2words(int(digits), lang="ru").split()


def expand_number(text: str) -> list[str] | None:
    """Spoken words for a numeric token, or None if ``text`` is not one."""
    if INTEGER.fullmatch(text):
        return number_words(re.sub(r"\D", "", text))
    if TIME.fullmatch(text):
        hours, minutes = text.split(":")
        if minutes == "00":  # «9:00» is «девять», not «девять ноль» (#29)
            return number_words(hours)
        return number_words(hours) + number_words(minutes)
    if DECIMAL.fullmatch(text):
        try:
            return num2words(Decimal(text.replace(",", ".")), lang="ru").split()
        except InvalidOperation:  # pragma: no cover - the regex guarantees digits
            return None
    if DOTTED_DIGITS.fullmatch(text):
        return [w for part in text.split(".") for w in number_words(part)]
    m = ORDINAL.fullmatch(text)
    if m:
        return num2words(int(m.group(1)), lang="ru", to="ordinal").split()
    return None


def roman_value(text: str) -> int | None:
    if not ROMAN.fullmatch(text):
        return None
    values = {"I": 1, "V": 5, "X": 10}
    total = 0
    for i, ch in enumerate(text):
        v = values[ch]
        total += -v if i + 1 < len(text) and values[text[i + 1]] > v else v
    return total


def _pronounceable(word: str) -> bool:
    """Whether an all-caps acronym is read as a word (ВУЗ, НАТО) rather than spelled (МГУ)."""
    lower = word.lower()
    vowels = [ch in CYRILLIC_VOWELS or ch in "aeiouy" for ch in lower]
    if not any(vowels) or any(a and b for a, b in itertools.pairwise(vowels)):
        return False
    return vowels[0] or vowels[1]  # no consonant cluster at the start


def is_acronym(word: str) -> bool:
    letters = word.replace("-", "")
    return len(letters) >= 2 and letters.isupper()


def spell(word: str) -> str:
    """Letter names joined into one phonological word: «МГУ» → «эмгэу», «CI» → «сиай»."""
    names = RU_LETTER_NAMES | LATIN_LETTER_NAMES
    return "".join(names.get(ch, "") for ch in word.lower()).replace("-", "")


def transliterate(word: str) -> str:
    """Rough Cyrillic reading of a Latin word: «Python» → «питон»."""
    w = word.lower().replace("’", "").replace("'", "")
    out = []
    i = 0
    while i < len(w):
        for latin, cyr in _LATIN_DIGRAPHS:
            if w.startswith(latin, i):
                out.append(cyr)
                i += len(latin)
                break
        else:
            ch = w[i]
            if ch == "c" and w[i + 1 : i + 2] in ("e", "i", "y"):
                out.append("с")
            elif ch == "y" and i == 0:
                out.append("й")
            elif ch == "e" and i == len(w) - 1 and len(w) > 2:
                pass  # silent final e: "code" → «код»
            else:
                out.append(_LATIN_SINGLE.get(ch, ""))
            i += 1
    return "".join(out)


def expand_latin(word: str) -> str:
    if is_acronym(word) and (len(word) <= 3 or not _pronounceable(word)):
        return spell(word)
    return transliterate(word)


def expand_cyrillic_acronym(word: str) -> str | None:
    """Spelled form for an unpronounceable Cyrillic acronym, else None (read as a word)."""
    if is_acronym(word) and not _pronounceable(word):
        return spell(word)
    return None
