import pytest

from airlint.lang.ru import normalize as nz


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("2024", "две тысячи двадцать четыре"),
        ("15 000", "пятнадцать тысяч"),
        ("15 000", "пятнадцать тысяч"),
        ("3,5", "три целых пять десятых"),
        ("3.12", "три двенадцать"),
        ("18:30", "восемнадцать тридцать"),
        ("1-й", "первый"),
        ("21-го", "двадцать первого"),
        ("0", "ноль"),
    ],
)
def test_expand_number(text, words):
    assert nz.expand_number(text) == words.split()


def test_not_a_number():
    assert nz.expand_number("abc") is None


@pytest.mark.parametrize(
    ("word", "reading"),
    [
        ("CI", "сиай"),
        ("SQL", "эскьюэл"),
        ("NASA", "наса"),
        ("Python", "питон"),
        ("Linux", "линукс"),
        ("code", "код"),
        ("Chrome", "чром"),
    ],
)
def test_expand_latin(word, reading):
    assert nz.expand_latin(word) == reading


@pytest.mark.parametrize(
    ("word", "spelled"),
    [("МГУ", "эмгэу"), ("ООН", "ооэн"), ("ВУЗ", None), ("НАТО", None), ("ГОСТ", None)],
)
def test_cyrillic_acronyms(word, spelled):
    assert nz.expand_cyrillic_acronym(word) == spelled


@pytest.mark.parametrize(("text", "value"), [("XX", 20), ("XIV", 14), ("IX", 9), ("CI", None)])
def test_roman(text, value):
    assert nz.roman_value(text) == value
