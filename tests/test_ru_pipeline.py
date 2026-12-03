"""End-to-end Russian phonetic pipeline with real stress models (#5).

Runs for every stress backend that is installed: ruaccent always (base install), silero
when the extra ``airlint[neural]`` is present. Models download on first use.
"""

import csv
from pathlib import Path

import pytest

from airlint.lang import get_backend
from airlint.lang.ru.stress import silero_available
from airlint.phonetics import PhonemeClass as C
from airlint.phonetics import Token

CHECKSET = Path(__file__).resolve().parent.parent / "docs" / "research" / "spikes" / "checkset.tsv"
VOWELS = set("аеёиоуыэюя")

BACKENDS = [
    "ruaccent",
    pytest.param(
        "silero",
        marks=pytest.mark.skipif(not silero_available(), reason="needs airlint[neural]"),
    ),
]
# Minimum words right out of 107 on the research check set (#2): research measured
# ruaccent tiny2.1 at 102 and silero at 104; ours is 103 because «2024 году» is expanded.
MIN_CHECKSET_HITS = {"ruaccent": 102, "silero": 103}


@pytest.fixture(scope="module", params=BACKENDS)
def backend(request):
    return get_backend("ru", stress_backend=request.param)


def tokens(backend, text):
    return {t.text: t for t in backend.analyze(text).tokens if not t.expanded}


def forms(backend, text):
    return [t.stressed_form for t in backend.analyze(text).tokens]


def _canon(word):
    w = word.lower().replace("+ё", "ё")
    return w.replace("+", "") if sum(ch in VOWELS for ch in w) == 1 else w


def test_checkset_accuracy(backend):
    with CHECKSET.open(encoding="utf-8") as f:
        rows = list(
            csv.DictReader((line for line in f if not line.startswith("#")), delimiter="\t")
        )
    assert len(rows) == 20
    hits = total = 0
    for row in rows:
        got = {_canon(f) for f in forms(backend, row["text"])}
        for expected in row["expected_stress"].split():
            total += 1
            hits += _canon(expected) in got
    assert total == 107
    assert hits >= MIN_CHECKSET_HITS[backend.stress_backend_name]


def test_yo_restored(backend):
    t = tokens(backend, "Ее муж еще не вернулся, а она уже ждет его дома.")
    assert t["Ее"].norm == "её" and t["еще"].norm == "ещё" and t["ждет"].norm == "ждёт"
    assert t["ждет"].stressed_form == "жд+ёт"


def test_yo_already_present(backend):
    t = tokens(backend, "Пришёл, увидел, победил.")
    assert t["Пришёл"].stressed_form == "приш+ёл"


def test_clitics_unstressed(backend):
    t = tokens(backend, "На столе и под столом не было ни крошки.")
    for clitic in ("На", "и", "под", "не", "ни"):
        assert t[clitic].stress is None, clitic
        assert t[clitic].is_function_word
    assert t["столе"].stressed_form == "стол+е"


def test_homograph_by_context(backend):
    t = tokens(backend, "Директор, который вчера подписал приказ, уехал в командировку.")
    assert t["который"].stressed_form == "кот+орый"
    assert t["командировку"].stressed_form == "командир+овку"


def test_numbers_and_time(backend):
    doc = backend.analyze("Он ушел в 18:30.")
    expanded = [t for t in doc.tokens if t.expanded]
    assert [t.stressed_form for t in expanded] == ["восемн+адцать", "тр+идцать"]
    assert all(t.syllables for t in expanded)
    assert all((p.start, p.end) == (10, 15) for t in expanded for p in t.phonemes)


def test_latin_acronym_and_word(backend):
    doc = backend.analyze("Мы обновили Python и перезапустили CI.")
    by_text = {t.text: t for t in doc.tokens}
    assert by_text["CI"].stressed_form == "си+ай"
    assert by_text["Python"].norm == "питон" and by_text["Python"].stress is not None


def test_cyrillic_acronym(backend):
    assert "эмгэ+у" in forms(backend, "Доклад сделал профессор из МГУ.")


def test_hyphenated_words(backend):
    t = tokens(backend, "По-русски говорят и на северо-западе.")
    assert t["По-русски"].stressed_form == "по-р+усски"
    assert t["северо-западе"].stressed_form.endswith("з+ападе")


def test_roman_numeral_and_percent(backend):
    assert forms(backend, "В XX веке рост был 5%.")[1:3] == ["двадц+атом", "в+еке"]


def test_consonant_cluster_classes(backend):
    t = tokens(backend, "Встреч с шестью партнерами было много.")
    assert t["Встреч"].phonemes[0].symbol == "f"
    assert t["Встреч"].phonemes[0].cls is C.VOICELESS_FRICATIVE
    assert t["с"].phonemes[0].cls is C.VOICELESS_FRICATIVE
    assert t["шестью"].phonemes[0].cls is C.VOICELESS_FRICATIVE
    assert t["Встреч"].phonemes[-1].cls is C.AFFRICATE
    assert t["партнерами"].norm == "партнёрами"


def test_preposition_assimilates_to_next_word(backend):
    t = tokens(backend, "Он вышел в сад и пошёл к другу.")
    assert t["в"].phonemes[0].symbol == "f"
    assert t["к"].phonemes[0].symbol == "ɡ"


def test_chto_reads_as_shto(backend):
    t = tokens(backend, "Он сказал, что придет завтра, если не будет дождя.")
    assert t["что"].phonemes[0].symbol == "ʂ"
    assert t["придет"].stressed_form == "прид+ёт"


def test_dialogue_quotes_and_dashes(backend):
    doc = backend.analyze("«Ты где?» — спросила она. — «Дома», — ответил он.")
    assert [t.stressed_form for t in doc.tokens] == [
        "т+ы", "гд+е", "спрос+ила", "он+а", "д+ома", "отв+етил", "+он",
    ]  # fmt: skip


def test_invariants(backend):
    text = (
        "Замок на двери был сломан, а старинный замок стоял на холме.\n\n"
        "В 2024 году мы провели 15 встреч с шестью партнерами — т. е. по-русски, в МГУ."
    )
    doc = backend.analyze(text)
    for token in doc.tokens:
        assert isinstance(token, Token)
        if not token.expanded:
            assert text[token.start : token.end] == token.text
        for p in token.phonemes:
            assert token.start <= p.start < p.end <= token.end
        vowels = [p for p in token.phonemes if p.is_vowel]
        assert sum(p.stressed for p in vowels) == (1 if token.stress is not None else 0)
        assert sum(s.stressed for s in token.syllables) == (1 if token.stress is not None else 0)


@pytest.mark.parametrize(
    ("text", "word", "symbols"),
    [
        ("Встреч с шестью партнёрами.", "с", ["ʂ"]),  # place across a word boundary
        ("С чем пришёл?", "С", ["ɕ"]),
        ("Без шума.", "Без", ["bʲ", "ɪ", "ʂ"]),  # place + devoicing
        ("Год был трудный.", "Год", ["ɡ", "o", "d"]),  # voicing across a boundary
        ("Он вышел в сад.", "в", ["f"]),
        ("Он пошёл к другу.", "к", ["ɡ"]),
        ("Надо сшить платье.", "сшить", ["ʂ", "ʂ", "ɨ", "tʲ"]),  # place inside a word
        ("Пришёл в окно, свой дом.", "в", ["v"]),  # before a vowel: unchanged
    ],
)
def test_junction_assimilation(backend, text, word, symbols):
    t = tokens(backend, text)
    assert [p.symbol for p in t[word].phonemes] == symbols


def test_pause_blocks_assimilation(backend):
    t = tokens(backend, "Это был год, был трудный.")
    assert t["год"].phonemes[-1].symbol == "t"


def test_contextual_stress_and_explicit_yo(backend):
    text = (
        "Все включали камеру. Самое долгожданное. Оплата и счета. Он укрепит берег. "
        "Он берёг письмо. Ноябрь выдался насыщенным. Почти себе под нос. "
        "Уверены в своих силах. Северный терминал. Всё включено."
    )
    marked = {token.text: token.stressed_form for token in backend.analyze(text).tokens}
    for word, expected in {
        "Все": "вс+е",
        "Самое": "с+амое",
        "счета": "счет+а",
        "берег": "б+ерег",
        "берёг": "бер+ёг",
        "Ноябрь": "но+ябрь",
        "себе": "себ+е",
        "своих": "сво+их",
        "Северный": "с+еверный",
        "Всё": "вс+ё",
    }.items():
        assert marked[word] == expected


def test_compound_parts_carry_stress_into_the_reading(backend):
    text = "Демо-встреча, месяц-полтора, эспрессо-машина, офлайн-режим, один-два, счета-фактуры."
    tokens = list(backend.analyze(text).tokens)
    assert [t.stressed_form for t in tokens] == [
        "д+емо-встр+еча",
        "м+есяц-полтор+а",
        "эспр+ессо-маш+ина",
        "офл+айн-реж+им",
        "од+ин-дв+а",
        "счет+а-факт+уры",
    ]
    for token in tokens:
        assert text[token.start : token.end] == token.text
        assert sum(s.stressed for s in token.syllables) == 2
        stressed = [p for p in token.phonemes if p.stressed]
        assert [p.start - token.start for p in stressed] == [
            *token.secondary_stresses,
            token.stress,
        ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Все включали камеру.", "вс+е"),
        ("Все уже подписали заявку.", "вс+е"),
        ("Все уже проверяли камеру.", "вс+е"),
        ("Всё уже подписали.", "вс+ё"),
        ("Все включали лампу.", "вс+е"),
        ("Все включали фары.", "вс+е"),
        ("Все проверяли камеру.", "вс+е"),
        ("Все осматривали машину.", "вс+е"),
        ("Мы про все забыли.", "вс+ё"),
        ("У него все отняли.", "вс+ё"),
        ("Всё включали вручную.", "вс+ё"),
    ],
)
def test_plural_subject_and_everything_object(backend, text, expected):
    (word,) = (t for t in backend.analyze(text).tokens if t.text.lower() in {"все", "всё"})
    assert word.stressed_form == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ты всё-таки пришёл.", "вс+ё-таки"),
        ("Скажи-ка мне правду.", "скаж+и-ка"),
    ],
)
def test_enclitics_leave_stress_on_host(backend, text, expected):
    (token,) = (t for t in backend.analyze(text).tokens if "-" in t.text)
    assert token.stressed_form == expected
    assert text[token.start : token.end] == token.text
