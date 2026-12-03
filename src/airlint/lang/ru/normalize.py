"""Turn written forms that are not plain Russian words into spoken Russian words.

Numbers, times, versions, symbols, abbreviations and Latin words are expanded here, before
stress placement, because the stress models leave them untouched (#2).
"""

from __future__ import annotations

import itertools
import re
from datetime import date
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
# Orthographic endings on an inflected percentage (20%-го раствора).
_PERCENT_ENDINGS = {
    "й": "ый",
    "ый": "ый",
    "ный": "ый",
    "я": "ая",
    "ая": "ая",
    "ная": "ая",
    "е": "ое",
    "ое": "ое",
    "ное": "ое",
    "го": "ого",
    "ого": "ого",
    "му": "ому",
    "ому": "ому",
    "ой": "ой",
    "ю": "ую",
    "ую": "ую",
    "ые": "ые",
    "х": "ых",
    "ых": "ых",
    "ми": "ыми",
    "ыми": "ыми",
    "ом": "ом",
    "ым": "ым",
}
PERCENT_ADJECTIVE = re.compile(
    r"(?<![\w,])(?:(\d+)[–—-])?(\d+)%-(" + "|".join(_PERCENT_ENDINGS) + r")\b", re.I
)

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


_MONTHS = frozenset(
    "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
)
_YEAR_CASES = {"год": "n", "года": "g", "году": "d", "годом": "i", "годе": "p"}
_PREPOSITION_CASES = {"до": "g", "от": "g", "из": "g", "к": "d", "ко": "d", "около": "g"}
_SUFFIX_CASES = {"го": "g", "му": "d", "м": "p", "х": "g", "ми": "i"}
_CENTURY_CASES = {"век": "n", "века": "g", "веку": "d", "веке": "p", "веком": "i"}


def _ordinal(n: int, case: str, *, plural: bool = False) -> list[str]:
    return num2words(n, lang="ru", to="ordinal", case=case, plural=plural).split()


def year_case(previous: str, noun: str) -> str:
    if previous == "в" and noun in {"г", "году"}:
        return "p"
    if noun == "г":
        return _PREPOSITION_CASES.get(previous, "g" if previous == "с" else "n")
    return _YEAR_CASES[noun]


def _compound_number(digits: str) -> str:
    """Combining form in a numeral adjective: два → двух-, сто → сто-."""
    forms = {"ноля": "нуле", "одного": "одно", "ста": "сто", "девяноста": "девяносто"}
    return "".join(
        forms.get(word, word) for word in num2words(int(digits), lang="ru", case="g").split()
    )


def expand_number(
    text: str, previous: str = "", following: str = "", *, during: bool = False
) -> list[str] | None:
    """Spoken words for a numeric token, or None if ``text`` is not one."""
    percentage = PERCENT_ADJECTIVE.fullmatch(text)
    if percentage:
        low, high, suffix = percentage.groups()
        stem = _compound_number(high)
        if low:
            stem = _compound_number(low) + "-" + stem
        return [stem + "процентн" + _PERCENT_ENDINGS[suffix.lower()]]
    if INTEGER.fullmatch(text):
        n = int(re.sub(r"\D", "", text))
        if (previous, following) in {("на", "л"), ("в", "экз")}:
            return num2words(n, lang="ru", case="p").split()
        if following in _MONTHS and 1 <= n <= 31:
            return _ordinal(n, "d" if previous == "к" else "g")
        if len(text) == 4 and (following in _YEAR_CASES or following == "г"):
            return _ordinal(n, year_case(previous, following))
        case = (
            "g"
            if during or (following in DATA_UNITS and previous in {"больше", "меньше"})
            else _PREPOSITION_CASES.get(previous, "n")
        )
        if previous == "перед" or (
            previous == "с" and following.endswith(("ами", "ями", "ьми", "ом", "ем"))
        ):
            case = "i"
        return num2words(n, lang="ru", case=case).split()
    if TIME.fullmatch(text):
        hours, minutes = text.split(":")
        if minutes == "00":  # «9:00» is «девять», not «девять ноль» (#29)
            case = "g" if previous in {"с", "до", "от"} else "n"
            return num2words(int(hours), lang="ru", case=case).split()
        if previous in {"с", "до", "от"}:
            return [
                *num2words(int(hours), lang="ru", case="g").split(),
                *num2words(int(minutes), lang="ru", case="g").split(),
            ]
        return number_words(hours) + number_words(minutes)
    if DECIMAL.fullmatch(text):
        try:
            return num2words(Decimal(text.replace(",", ".")), lang="ru").split()
        except InvalidOperation:  # pragma: no cover - the regex guarantees digits
            return None
    if DOTTED_DIGITS.fullmatch(text):
        if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{4}", text):
            day, month, year = map(int, text.split("."))
            try:
                date(year, month, day)
            except ValueError:
                pass  # Version-like dotted digits retain their component readings.
            else:
                return _ordinal(day, "g") + _ordinal(month, "g") + _ordinal(year, "g")
        return [w for part in text.split(".") for w in number_words(part)]
    m = ORDINAL.fullmatch(text)
    if m:
        suffix = text.split("-")[1].lower()
        return _ordinal(
            int(m.group(1)), _SUFFIX_CASES.get(suffix, "n"), plural=suffix in {"х", "ми"}
        )
    if following in _CENTURY_CASES:
        value = roman_value(text)
        if value is not None:
            return _ordinal(value, _CENTURY_CASES[following])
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


KEY_COMBO = re.compile(r"\b(?:ctrl|shift|alt|cmd)(?:\+[a-z0-9]+)+\b", re.I)
TECH_READINGS = {
    "postgresql": "постгрес",
    "mysql": "май эс кью эль",
    "sqlite": "эс кью лайт",
    "mysqldump": "май эс кью эль дамп",
    "ios": "ай о эс",
    "ctrl": "контрол",
    "shift": "шифт",
    "issues": "ишьюз",
    "yaml": "ямл",
    "json": "джейсон",
    "github": "гитхаб",
}
DATA_UNITS = {"кб": "килобайт", "мб": "мегабайт", "гб": "гигабайт", "тб": "терабайт"}


def expand_latin(word: str) -> str:
    key = word.lower()
    if key in TECH_READINGS:
        return TECH_READINGS[key]
    if len(word) == 1:
        return "икс" if key == "x" else LATIN_LETTER_NAMES[key]

    if is_acronym(word) and (len(word) <= 3 or not _pronounceable(word)):
        return spell(word)
    return transliterate(word)


def expand_cyrillic_acronym(word: str) -> str | None:
    """Spelled form for an unpronounceable Cyrillic acronym, else None (read as a word)."""
    if is_acronym(word) and (word in {"ИП", "СУБД"} or not _pronounceable(word)):
        return spell(word)
    return None
