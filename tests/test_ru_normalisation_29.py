"""Fake full stops and dropped words (#29): one test per row of the issue's table."""

import pytest

import airlint
from airlint.lang import get_backend
from airlint.phonetics import Pause, PauseKind, Token
from airlint.sources import make_source


def read(text):
    """Sentences as lists of spoken words and <pause> marks, via the full backend."""
    doc = get_backend("ru").analyze(text)
    return [
        [i.norm if isinstance(i, Token) else f"<{i.kind.value}>" for i in s.items]
        for s in doc.sentences
    ]


def words(text):
    return " ".join(w for s in read(text) for w in s if not w.startswith("<"))


def test_plain_numbered_list_marker_is_not_read_and_ends_the_item():
    assert read("1. Сдать 15 декабря всё\n2. Проверить отчёт\n") == [
        ["сдать", "пятнадцатого", "декабря", "всё", "<full_stop>"],
        ["проверить", "отчёт", "<full_stop>"],
    ]


def test_list_item_with_own_full_stop_and_paren_marker():
    assert read("Нужно:\n1) Сдать отчёт.\n2) Позвонить.\n\nПотом отдых.") == [
        ["нужно", "<colon>"],
        ["сдать", "отчёт", "<full_stop>"],
        ["позвонить", "<full_stop>", "<paragraph>"],
        ["потом", "отдых", "<full_stop>"],
    ]


def test_single_numbered_line_is_not_a_list():
    assert words("10. Октября мы уехали.").startswith("десять")


def test_plain_numbered_list_is_read_in_list_mode():
    src = make_source("a.txt", "1. Раз.\n2. Два.\n", "text")
    assert len(src.list_spans) == 2


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Исх. № 147 от 25.11.2026", "исходящий номер сто сорок семь от"),
        ("на 12 л. в 1 экз.", "на двенадцати листах в одном экземпляре"),
        ("напр. в 3-м квартале", "например в третьем квартале"),
        ("в 9 ч. утра", "в девять часов утра"),
    ],
)
def test_abbreviation_is_expanded_and_ends_no_sentence(text, expected):
    sentences = read(text)
    assert len(sentences) == 1
    assert " ".join(w for w in sentences[0] if not w.startswith("<")).startswith(expected)
    assert "<full_stop>" not in sentences[0][:-1]


def test_attachment_quantity_agreement():
    assert (
        words("Приложение: на 1 л. в 12 экз.")
        == "приложение на одном листе в двенадцати экземплярах"
    )


def test_initial_is_not_taken_for_an_abbreviation():
    assert len(read("Это написал Л. Толстой. Потом пришёл другой.")) == 2


def test_abbreviation_at_real_sentence_end_keeps_the_stop():
    assert len(read("Купили хлеб, молоко и т. д. Потом ушли.")) == 2


def test_url_and_email_are_one_unit_without_pauses():
    (sentence,) = read("Пишите на https://www.example.com/docs или info@example.com сегодня.")
    assert sentence == [
        "пишите", "на", "ексампл", "точка", "ком", "слэш", "докс",
        "или", "инфо", "собака", "ексампл", "точка", "ком", "сегодня", "<full_stop>",
    ]  # fmt: skip


def test_url_tokens_point_at_the_whole_address():
    text = "Сайт https://example.com работает."
    doc = get_backend("ru").analyze(text)
    url = [t for t in doc.tokens if t.expanded]
    assert {text[t.start : t.end] for t in url} == {"https://example.com"}


def test_number_sign_and_time_keep_their_numbers():
    assert words("Дом №7 стоит.") == "дом номер семь стоит"
    assert words("Встреча в 10:30 завтра.") == "встреча в десять тридцать завтра"


def test_whole_hours_drop_the_zero_minutes():
    assert words("Работаем с 9:00 до 18:00.") == "работаем с девяти до восемнадцати"


def test_underscore_word_does_not_vanish():
    text = "Используйте утилиты pg_dump или mysqldump."
    doc = get_backend("ru").analyze(text)
    parts = [
        t for t in doc.tokens if t.start >= text.index("pg_dump") and t.end <= text.index(" или")
    ]
    assert len(parts) == 2


def test_fake_stop_no_longer_resets_the_breath():
    text = "Исх. № 147 от 25.11.2026 на 12 л. в 1 экз. направляем ответ на ваш запрос."
    pauses = [i for s in airlint.analyze_text(text, lang="ru").text.sentences for i in s.items
              if isinstance(i, Pause)]  # fmt: skip
    assert [p.kind for p in pauses if p.kind is not PauseKind.SYNTAX] == [PauseKind.FULL_STOP]


def test_time_unit_at_end_of_instruction():
    first, second = read("Позвоните в 9 ч. Потом заберите ключи.")
    assert first[-2:] == ["часов", "<full_stop>"]
    assert second[0] == "потом"


@pytest.mark.parametrize("ending", ["", "."])
def test_plain_arrow_items_and_following_prose_have_independent_bounds(ending):
    from airlint.structure import plain_list

    bodies = [
        "Собрать сведения об участниках научной конференции",
        "Передать итоговый отчёт всем коллегам из лаборатории",
        "Обсудить план на ближайшие несколько недель",
    ]
    text = (
        "\r\n".join("  → " + item + ending for item in bodies) + "\r\nКогда всё готово, начинаем."
    )
    structure = plain_list(text)
    assert [text[a:b] for a, b in structure.items] == ["→ " + item + ending for item in bodies]
    assert [text[a:b] for a, b in structure.markers] == ["→"] * 3
    sentences = read(text)
    assert [s[0] for s in sentences] == ["собрать", "передать", "обсудить", "когда"]
    assert all(s.count("<full_stop>") == 1 for s in sentences)


def test_inline_arrows_and_wrapped_prose_are_not_list_items():
    from airlint.structure import plain_list

    assert not plain_list("Маршрут А → Б\nпродолжается здесь.\n→ Один пример").items
    assert not plain_list("→ Один пример\nОбычный абзац.\n→ Другой пример").items


def test_clock_range_source_slices_and_reset():
    text = "С 9:00 до 18:00."
    (sentence,) = get_backend("ru").analyze(text).sentences
    assert [(t.norm, text[t.start : t.end]) for t in sentence.tokens] == [
        ("с", "С"),
        ("девяти", "9:00"),
        ("до", "до"),
        ("восемнадцати", "18:00"),
    ]
    assert [p.kind for p in sentence.items if isinstance(p, Pause)] == [PauseKind.FULL_STOP]


def test_centimetres_at_sentence_end_and_see_reference():
    first, second = read("Высота — 10 см. Потом измерьте ширину.")
    assert first[-3:] == ["десять", "сантиметров", "<full_stop>"]
    assert second[0] == "потом"
    assert words("См. таблицу.") == "смотри таблицу"


@pytest.mark.parametrize(
    ("digits", "unit"),
    [
        ("1", "сантиметр"),
        ("2", "сантиметра"),
        ("5", "сантиметров"),
        ("11", "сантиметров"),
        ("21", "сантиметр"),
    ],
)
def test_centimetre_agreement(digits, unit):
    assert read(f"Высота — {digits} см. Потом продолжим.")[0][-2:] == [unit, "<full_stop>"]


@pytest.mark.parametrize(
    ("text", "spoken"),
    [
        ("С 7 детьми.", "с семью детьми"),
        ("Работа с 21 сотрудником.", "работа с двадцатью одним сотрудником"),
        ("Перед 5 участниками.", "перед пятью участниками"),
        ("С 7 декабря.", "с седьмого декабря"),
    ],
)
def test_instrumental_numerals(text, spoken):
    assert words(text) == spoken
