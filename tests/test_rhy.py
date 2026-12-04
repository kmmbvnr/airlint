"""Rhythm rules (#7): synthetic timelines for every rule bullet, then end-to-end paragraphs."""

import pytest

import airlint
from airlint.config import load_config
from airlint.engine import Segment
from airlint.rules import REGISTRY
from airlint.rules.rhy import (
    Fall,
    dialogue_lines,
    hammering_windows,
    metronome_windows,
    pause_heavy_windows,
    telegraph_runs,
)

TANK = 6.0
TELEGRAPH = {"idle_seconds": 1.5, "run": 4, "frame_seconds": 3.6}  # D14


def fired(text, rule, **kw):
    return [d for d in airlint.check_text(text, lang="ru", **kw) if d.rule_id == rule]


# --- RHY001 telegraph on synthetic timelines ----------------------------------------------


def runs(seconds, full=None):
    return telegraph_runs(seconds, full or [True] * len(seconds), **TELEGRAPH)


def test_punchline_among_long_groups_does_not_fire():
    assert runs([4.3, 3.7, 0.8, 4.1]) == []


def test_uniform_short_groups_fire():
    assert runs([1.1, 0.9, 1.2, 0.8]) == [(0, 4)]


def test_run_of_three_fires_unless_framed_by_long_groups():
    assert runs([4.0, 0.6, 0.5, 0.6, 4.2]) == []  # D6: one triplet between long groups
    assert runs([4.0, 0.6, 0.5, 0.6, 2.5]) == [(1, 4)]  # right neighbour is not long (< 3.6 s)
    assert runs([0.6, 0.5, 0.6]) == [(0, 3)]  # nothing around it


def test_partial_reset_is_not_an_idle_reset():
    assert runs([1.0, 1.0, 1.0, 1.0], full=[True, False, True, True]) == []


# --- RHY002 pause-heavy --------------------------------------------------------------------


def timeline(pattern):
    """pattern: list of (seconds, is_pause)."""
    out, t, pos = [], 0.0, 0
    for i, (sec, pause) in enumerate(pattern):
        out.append(Segment(t, sec, "full_stop" if pause else None, pos, pos + 1, i))
        t += sec
        pos += 2
    return out


def test_pause_heavy_window_fires_above_share():
    choppy = timeline([(0.8, False), (0.6, True)] * 10)  # 43% pauses, 14 s
    calm = timeline([(4.0, False), (0.6, True)] * 4)  # 13% pauses
    assert pause_heavy_windows(choppy, window=10, max_share=0.35)
    assert not pause_heavy_windows(calm, window=10, max_share=0.35)


def test_text_shorter_than_a_window_is_not_judged():
    assert (
        pause_heavy_windows(timeline([(0.5, False), (0.6, True)] * 3), window=10, max_share=0.35)
        == []
    )


# --- RHY003 cadence hammering ---------------------------------------------------------------


def falls(times):
    return [Fall(t, i * 10, i * 10 + 5) for i, t in enumerate(times)]


def test_more_than_four_falls_in_ten_seconds_fire():
    assert hammering_windows(falls([0.6, 1.2, 1.8, 2.4, 3.0]), window=10, max_falls=4)
    assert not hammering_windows(falls([0.6, 1.2, 1.8, 2.4]), window=10, max_falls=4)


def test_falls_spread_over_long_speech_do_not_fire():
    assert not hammering_windows(falls([4, 9, 14, 19, 24, 29]), window=10, max_falls=4)


# --- RHY004 metronome ------------------------------------------------------------------------


def test_metronome_needs_low_variation_and_mid_band():
    even = [4.1, 4.2, 4.0, 4.3, 4.1]
    assert metronome_windows(even, [d / TANK for d in even], window=5, min_cv=0.1, band=(0.6, 0.8))
    varied = [4.3, 3.7, 0.8, 4.1, 4.4]
    assert not metronome_windows(
        varied, [d / TANK for d in varied], window=5, min_cv=0.1, band=(0.6, 0.8)
    )
    short_even = [
        1.1,
        0.9,
        1.2,
        0.8,
        1.0,
    ]  # uniform but far below the band: telegraph, not metronome
    assert not metronome_windows(
        short_even, [d / TANK for d in short_even], window=5, min_cv=0.3, band=(0.6, 0.8)
    )


def test_metronome_band_in_seconds():
    even = [4.1, 4.2, 4.0, 4.3, 4.1]
    assert metronome_windows(even, even, window=5, min_cv=0.1, band=(3.6, 4.8))
    assert not metronome_windows(even, even, window=5, min_cv=0.1, band=(4.8, 6.4))


# --- dialogue and modes (D7) ------------------------------------------------------------------


def test_dialogue_lines_em_and_en_dash():
    text = "Он позвонил.\n— Ты где?\n  – Дома.\nКонец — да."
    assert [text[a:b] for a, b in dialogue_lines(text)] == ["— Ты где?", "  – Дома."]


CHOPPED = "Это не просто инструмент. Это свобода. Быстро. Точно. Без компромиссов. Для всех."
DIALOGUE = "Он позвонил ей поздно вечером.\n— Ты где?\n— Дома.\n— Одна?\n— Да.\n— Сейчас приеду."


def test_dialogue_and_list_modes_skip_rhy001_to_rhy003():
    for rule in ("RHY001", "RHY003"):
        assert fired(CHOPPED, rule)
        assert not fired(CHOPPED, rule, mode="list")
        assert not fired(CHOPPED, rule, mode="dialogue")


def test_dash_lines_are_dialogue_in_prose_mode():
    for rule in ("RHY001", "RHY002", "RHY003"):
        assert not fired(DIALOGUE, rule)


# --- end to end: chopped, metronome, living rhythm --------------------------------------------

METRONOME = (
    "Современные технологии быстро меняют нашу повседневную жизнь. Искусственный интеллект "
    "помогает врачам ставить точные диагнозы. Умные домашние устройства сами управляют светом и "
    "отоплением. Удобные онлайн-сервисы экономят время на покупках и платежах. Все эти изменения "
    "делают нашу жизнь заметно удобнее и проще."
)
LIVING = (
    "Дождь начался ещё ночью и к утру превратил двор в коричневое озеро. Я долго смотрел на него "
    "из окна, пытаясь понять, как добраться до машины и не промочить ноги. Не придумал. Пришлось "
    "идти напрямик, по щиколотку в воде. На работе я весь день просидел в мокрых носках."
)


def test_chopped_paragraph():
    (diag,) = fired(CHOPPED, "RHY001")
    assert diag.message.startswith("Telegraph: ")
    assert "Быстро. Точно." in CHOPPED[diag.start : diag.end]


def test_metronome_paragraph():
    (diag,) = fired(METRONOME, "RHY004")
    assert diag.message.startswith("Metronome: 5 breath groups")


@pytest.mark.parametrize("rule", ["RHY001", "RHY002", "RHY003", "RHY004"])
def test_living_rhythm_paragraph(rule):
    assert not fired(LIVING, rule)


def test_veni_vidi_vici():
    assert not fired("Пришёл, увидел, победил.", "RHY001")
    (diag,) = fired("Пришёл. Увидел. Победил. Отчитался. Уехал.", "RHY001")
    assert diag.metrics["run"] == 5


def test_d5_questions_count_only_with_question_words():
    assert fired(
        "Кто это сделал? Когда? Зачем? Почему никто не заметил? Где теперь искать? Что скажем?",
        "RHY003",
    )
    assert not fired("Ты правда придёшь? Сегодня? Одна? Без машины? А если опоздаешь?", "RHY003")


def test_pause_heavy_paragraph():
    text = (
        "Тишина. Ветер. Где-то лает собака. Скрипит калитка. Темно. Холодно. Никого. Только снег. "
        "Он идёт. Медленно. Долго. Без цели."
    )
    (diag,) = fired(text, "RHY002")
    assert diag.metrics["pause_share"] > 0.35


def test_d14_rhythm_does_not_depend_on_the_tank():
    for tank in (6.0, 8.0, 10.0):
        cfg = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
            {"engine": {"tank_seconds": tank}}, known_rules=set(REGISTRY)
        )
        assert fired(METRONOME, "RHY004", config=cfg), tank
        assert fired(CHOPPED, "RHY001", config=cfg), tank


def test_band_unit_tank_still_available():
    cfg = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
        {"engine": {"tank_seconds": 6.0},
         "rules": {"RHY004": {"params": {"band_unit": "tank", "band": [0.6, 0.8]}}}},
        known_rules=set(REGISTRY),
    )  # fmt: skip
    assert fired(METRONOME, "RHY004", config=cfg)


def test_pause_heavy_windows_are_contiguous_across_dialogue():
    passage = "Тишина. Ветер. Никого."
    text = passage + "\n— Вы здесь?\n" + passage
    assert not fired(passage, "RHY002")
    assert not fired(text, "RHY002")


def test_cadence_highlight_covers_the_selected_window():
    text = " ".join(["Сначала они вернулись в Москву."] * 30)
    hits = fired(text, "RHY003")
    assert hits
    for d in hits:
        assert text[d.start : d.end].count(".") == d.metrics["falls"]


def test_email_sign_off_keeps_pauses_and_skips_cadence():
    signature = "С уважением,\nДмитрий Колесов\nруководитель проекта"
    groups = airlint.analyze_text(signature, lang="ru").breath_groups
    assert len(groups) >= 3
    assert not fired(signature, "RHY001")
    message = CHOPPED + "\n\n" + signature
    for rule in ("RHY001", "RHY003"):
        hits = fired(message, rule)
        assert hits
        assert all(d.end <= message.index("С уважением") for d in hits)


def test_metronome_does_not_compare_independent_markdown_items():
    from airlint.linter import lint
    from airlint.sources import make_source

    cfg = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"})
    menu = "\n".join("- " + sentence + "." for sentence in METRONOME.rstrip(".").split(". "))
    assert all(
        d.rule_id != "RHY004" for d in lint(make_source("x", menu, "markdown"), cfg).diagnostics
    )
    prose_item = lint(make_source("x", "- " + METRONOME, "markdown"), cfg)
    assert any(d.rule_id == "RHY004" for d in prose_item.diagnostics)
