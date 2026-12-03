import pytest

from airlint.lang.ru.segment import segment
from airlint.phonetics import Pause, PauseKind, Token


def items(text):
    return [i for s in segment(text).sentences for i in s.items]


def describe(text):
    return [
        i.kind.value if isinstance(i, Pause) else i.norm + ("*" if i.expanded else "")
        for i in items(text)
    ]


def test_every_pause_kind():
    text = "А, б; в: г — д… е. Ж? З! «И» (к)\n\nЛ"
    kinds = [i.kind for i in items(text) if isinstance(i, Pause)]
    assert set(kinds) == set(PauseKind) - {PauseKind.SYNTAX}  # SYNTAX comes from the parse (#8)


def test_offsets_point_into_original():
    text = "  Он ушёл,\r\nа она — нет.\n\n  Второй абзац!"
    for item in items(text):
        if isinstance(item, Token):
            assert text[item.start : item.end] == item.text
            assert item.text.lower().replace("ё", "е") == item.norm.replace("ё", "е")


def test_paragraphs_and_paragraph_pause():
    text = "Заголовок без точки\n\nПервый абзац. Второе предложение.\n\n\nТретий"
    doc = segment(text)
    assert [text[p.start : p.end] for p in doc.paragraphs] == [
        "Заголовок без точки",
        "Первый абзац. Второе предложение.",
        "Третий",
    ]
    first_sentence = doc.paragraphs[0].sentences[-1]
    assert first_sentence.items[-1].kind is PauseKind.PARAGRAPH
    assert len(doc.paragraphs[1].sentences) == 2
    last = doc.paragraphs[-1].sentences[-1].items[-1]
    assert isinstance(last, Token)  # no pause after the final paragraph


@pytest.mark.parametrize("prefix", ["", "issues, "])
def test_digit_before_comma_and_separate_quantity(prefix):
    text = prefix + "S3, 5 ГБ."
    start = len(prefix)
    result = [i for i in items(text) if i.start >= start]
    assert [i.norm if isinstance(i, Token) else i.kind.value for i in result] == [
        "эс",
        "три",
        "comma",
        "пять",
        "гигабайт",
        "full_stop",
    ]
    assert [(i.start - start, i.end - start) for i in result[:3]] == [(0, 1), (1, 2), (2, 3)]
    assert all(i.kind is not PauseKind.COMMA for i in items("3,5 ГБ") if isinstance(i, Pause))


def test_numbers_share_source_offsets():
    text = "В 2024 году"
    tokens = [i for i in items(text) if isinstance(i, Token)]
    expanded = [t for t in tokens if t.expanded]
    assert [t.norm for t in expanded] == ["две", "тысячи", "двадцать", "четвёртом"]
    assert {(t.start, t.end) for t in expanded} == {(2, 6)}


def test_time_and_abbreviation_are_not_pauses():
    assert describe("Он ушел в 18:30, т. е. рано.") == [
        "он", "ушел", "в", "восемнадцать*", "тридцать*", "comma", "то*", "есть*", "рано",
        "full_stop",
    ]  # fmt: skip


def test_abbreviation_at_sentence_end_is_also_a_full_stop():
    assert describe("Хлеб, сыр и т. д.")[-3:] == ["так*", "далее*", "full_stop"]


def test_no_sentence_split_after_figure_reference():
    doc = segment("См. рис. 2 и табл. 3. Потом дальше.")
    assert len(list(doc.sentences)) == 2


def test_initials():
    assert describe("А. С. Пушкин родился.") == ["а*", "эс*", "пушкин", "родился", "full_stop"]


def test_latin_and_hyphenated_mix():
    assert describe("CI-сервер по-русски на Python") == [
        "сиай*", "сервер", "по-русски", "на", "питон*",
    ]  # fmt: skip


def test_symbols_and_spelled_acronym():
    assert describe("Рост 5% в МГУ") == ["рост", "пять*", "процентов*", "в", "эмгэу*"]


def test_function_words():
    flags = {
        i.norm: i.is_function_word
        for i in items("Он пришёл в дом, чтобы не спать.")
        if isinstance(i, Token)
    }
    assert flags["в"] and flags["не"] and flags["чтобы"]
    assert not flags["дом"] and not flags["спать"]


def test_empty_and_whitespace():
    assert segment("").paragraphs == []
    assert segment(" \n\n \t").paragraphs == []


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("до 22 декабря", "до двадцать второго декабря"),
        ("с 7 декабря", "с седьмого декабря"),
        ("В 2024 г.", "в две тысячи двадцать четвёртом году"),
        ("К 2030 году", "к две тысячи тридцатому году"),
        ("от 25.11.2026.", "от двадцать пятого одиннадцатого две тысячи двадцать шестого"),
        ("в течение 14 дней", "в течение четырнадцати дней"),
        ("пройдёт 30-го", "пройдёт тридцатого"),
        ("XIX век", "девятнадцатый век"),
        ("в 1990-х гг.", "в тысяча девятьсот девяностых годах"),
        ("в 3-м квартале", "в третьем квартале"),
        ("3,5 %", "три целых пять десятых процента"),
    ],
)
def test_number_agreement(written, spoken):
    tokens = [item for item in items(written) if isinstance(item, Token)]
    assert [t.norm for t in tokens] == spoken.split()
    assert all(written[t.start : t.end] == t.text for t in tokens)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "PostgreSQL MySQL SQLite mysqldump",
            "постгрес май эс кью эль эс кью лайт май эс кью эль дамп",
        ),
        ("iOS Ctrl+Shift+X issues S3", "ай о эс контрол шифт икс ишьюз эс три"),
        ("5 ГБ больше 5 ГБ", "пять гигабайт больше пяти гигабайт"),
        ("ИП СУБД YAML", "ипэ эсубэдэ ямл"),
    ],
)
def test_technical_readings(text, expected):
    tokens = list(segment(text).tokens)
    assert " ".join(t.norm for t in tokens) == expected
    assert all(text[t.start : t.end] == t.text for t in tokens)


@pytest.mark.parametrize(
    ("expression", "reading"),
    [
        ("20%-й", "двадцатипроцентный"),
        ("10–20%-й", "десяти-двадцатипроцентный"),
        ("2%-го", "двухпроцентного"),
        ("100%-ая", "стопроцентная"),
        ("21%-ую", "двадцатиоднопроцентную"),
    ],
)
def test_inflected_percent_is_one_spoken_adjective(expression, reading):
    text = "Берём " + expression + " раствор."
    (token,) = [t for t in segment(text).tokens if t.expanded]
    assert token.norm == reading
    assert text[token.start : token.end] == expression


def test_plain_percent_remains_a_quantity():
    assert describe("20%") == ["двадцать*", "процентов*"]
