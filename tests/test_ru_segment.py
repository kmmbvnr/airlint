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


def test_numbers_share_source_offsets():
    text = "В 2024 году"
    tokens = [i for i in items(text) if isinstance(i, Token)]
    expanded = [t for t in tokens if t.expanded]
    assert [t.norm for t in expanded] == ["две", "тысячи", "двадцать", "четыре"]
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
