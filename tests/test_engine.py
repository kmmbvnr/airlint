"""Air-tank engine (#6): refill rules, breath groups, durations, AIR001."""

import pytest

import airlint
from airlint.config import load_config
from airlint.engine import EngineConfig, phoneme_duration, simulate
from airlint.phonetics import (
    Paragraph,
    Pause,
    PauseKind,
    Phoneme,
    Sentence,
    Syllable,
    Text,
    Token,
)
from airlint.phonetics import PhonemeClass as C
from airlint.rules import REGISTRY

# Round numbers so expectations are easy to compute by hand: every phoneme lasts 0.1 s and
# costs 0.1 s of air; the tank holds 1 s.
CFG = EngineConfig(
    tank_seconds=1.0,
    durations=dict.fromkeys((c.value for c in C), 0.1),
    airflow=dict.fromkeys((c.value for c in C), 1.0),
    stressed_vowel_factor=1.0,
    long_consonant_factor=1.0,
    final_lengthening=1.0,
    pauses={
        k.value: {"duration": 0.2, "refill": r}
        for k, r in {
            PauseKind.COMMA: 0.0,
            PauseKind.SEMICOLON: 0.5,
            PauseKind.COLON: 0.5,
            PauseKind.DASH: 0.5,
            PauseKind.ELLIPSIS: 0.5,
            PauseKind.FULL_STOP: 1.0,
            PauseKind.QUESTION: 1.0,
            PauseKind.EXCLAMATION: 1.0,
            PauseKind.PARAGRAPH: 1.0,
            PauseKind.QUOTE: 0.0,
            PauseKind.BRACKET: 0.0,
            PauseKind.SYNTAX: 0.5,
        }.items()
    },
)
DEFAULT_REFILL = {
    "comma": 0.0, "semicolon": 0.5, "colon": 0.5, "dash": 0.5, "ellipsis": 0.5,
    "full_stop": 1.0, "question": 1.0, "exclamation": 1.0, "paragraph": 1.0,
    "quote": 0.0, "bracket": 0.0, "syntax": 0.5,
}  # fmt: skip


class Builder:
    """Builds a phonetic Text from tokens of N vowel phonemes and pauses."""

    def __init__(self):
        self.items = []
        self.pos = 0

    def word(self, n, stressed=False):
        start = self.pos
        phonemes = [Phoneme("a", C.VOWEL, start + i, start + i + 1) for i in range(n)]
        if stressed:
            phonemes[0].stressed = True
        syllables = [Syllable([p], p.stressed, p.start, p.end) for p in phonemes]
        self.items.append(
            Token(
                "x" * n,
                "x" * n,
                start,
                start + n,
                stress=0 if stressed else None,
                syllables=syllables,
            )
        )
        self.pos += n + 1
        return self

    def pause(self, kind):
        self.items.append(Pause(kind, self.pos, self.pos + 1))
        self.pos += 2
        return self

    def build(self):
        text = "x" * self.pos
        return Text(text, [Paragraph([Sentence(self.items, 0, self.pos)], 0, self.pos)])


@pytest.mark.parametrize("kind", list(PauseKind))
def test_refill_rule_for_every_pause_kind(kind):
    reading = simulate(Builder().word(6).pause(kind).word(2).build(), CFG)
    refill = CFG.pauses[kind.value]["refill"]
    if refill > 0:
        first, second = reading.breath_groups
        assert first.reset == kind.value and first.ends_in_inhale
        assert second.air_at_start == pytest.approx(min(1.0, 0.4 + refill))
        assert second.reset is None and not second.ends_in_inhale
    else:
        (group,) = reading.breath_groups
        assert group.air_used == pytest.approx(0.8)
        assert group.duration == pytest.approx(0.8 + 0.2)  # the micro-pause is inside


def test_default_config_covers_every_pause_kind():
    engine = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).engine
    assert set(engine["pauses"]) == {k.value for k in PauseKind}
    assert {k: v["refill"] for k, v in engine["pauses"].items()} == DEFAULT_REFILL
    assert engine["tank_seconds"] == 8.0  # decision D12


def test_partial_refills_accumulate_but_cap_at_full():
    reading = simulate(
        Builder().word(9).pause(PauseKind.SEMICOLON).word(1).pause(PauseKind.DASH).word(1).build(),
        CFG,
    )
    starts = [g.air_at_start for g in reading.breath_groups]
    assert starts == pytest.approx([1.0, 0.6, 1.0])  # 0.1+0.5, then 0.5+0.5 capped at 1.0


def test_overflow_offset_min_air_and_gasp():
    reading = simulate(Builder().word(4).word(8).build(), CFG)
    (group,) = reading.breath_groups
    assert group.air_used == pytest.approx(1.2)
    assert group.min_air == pytest.approx(-0.1)  # the reader gasps as soon as air runs out
    assert group.gasps == 1
    assert group.overflow_at == 5 + 6  # 11th phoneme: second word starts at offset 5
    assert group.overflow_token == (5, 13)


def test_no_cascade_after_an_overflow():
    """#41: the group after an overflowing one must not start drained."""
    reading = simulate(
        Builder().word(15).pause(PauseKind.DASH).word(6).pause(PauseKind.FULL_STOP).build(), CFG
    )
    first, second = reading.breath_groups
    assert first.overflow_at is not None
    # gasp at the 11th phoneme -> 1.0, 4 more phonemes -> 0.6, dash refill 0.5 -> capped at 1.0
    assert second.air_at_start == pytest.approx(1.0)
    assert second.overflow_at is None


def test_long_group_gasps_more_than_once():
    (group,) = simulate(Builder().word(25).build(), CFG).breath_groups
    assert group.gasps == 2
    assert group.overflow_at == 10  # only the first overflow is reported


def test_group_offsets_end_after_the_inhale_pause():
    b = Builder().word(2).pause(PauseKind.FULL_STOP).word(3)
    reading = simulate(b.build(), CFG)
    first, second = reading.breath_groups
    assert (first.start, first.end) == (0, 4)  # word 0..2, pause 3..4
    assert (second.start, second.end) == (5, 8)


def test_duty_cycle_and_totals():
    reading = simulate(Builder().word(8).pause(PauseKind.FULL_STOP).build(), CFG)
    assert reading.speech_seconds == pytest.approx(0.8)
    assert reading.pause_seconds == pytest.approx(0.2)
    assert reading.duty_cycle == pytest.approx(0.2)
    summary = reading.summary()
    assert summary["duty_cycle"] == pytest.approx(0.2)
    assert summary["breath_groups"][0]["reset"] == "full_stop"


def test_duration_factors():
    cfg = EngineConfig(
        tank_seconds=1.0, durations=CFG.durations, airflow=CFG.airflow,
        stressed_vowel_factor=2.0, long_consonant_factor=1.5, final_lengthening=1.25,
        pauses=CFG.pauses,
    )  # fmt: skip
    vowel = Phoneme("a", C.VOWEL, 0, 1)
    stressed = Phoneme("a", C.VOWEL, 0, 1, stressed=True)
    long_s = Phoneme("sː", C.VOICELESS_FRICATIVE, 0, 1)
    assert phoneme_duration(vowel, cfg, final=False) == pytest.approx(0.1)
    assert phoneme_duration(stressed, cfg, final=False) == pytest.approx(0.2)
    assert phoneme_duration(long_s, cfg, final=False) == pytest.approx(0.15)
    assert phoneme_duration(stressed, cfg, final=True) == pytest.approx(0.25)


def test_final_lengthening_only_before_a_pause():
    cfg = EngineConfig(
        tank_seconds=1.0, durations=CFG.durations, airflow=CFG.airflow,
        stressed_vowel_factor=1.0, long_consonant_factor=1.0, final_lengthening=2.0,
        pauses=CFG.pauses,
    )  # fmt: skip
    plain = simulate(Builder().word(2, stressed=True).word(2, stressed=True).build(), cfg)
    paused = simulate(
        Builder().word(2, stressed=True).pause(PauseKind.COMMA).word(2, stressed=True).build(),
        cfg,
    )
    # Last word of the text is always phrase-final: +0.2 s; a comma makes the first one final too.
    assert plain.speech_seconds == pytest.approx(0.4 + 0.2)
    assert paused.speech_seconds == pytest.approx(0.4 + 0.2 + 0.2)


def test_airflow_coefficient():
    cfg = EngineConfig(
        tank_seconds=1.0, durations=CFG.durations,
        airflow={**CFG.airflow, "vowel": 2.0},
        stressed_vowel_factor=1.0, long_consonant_factor=1.0, final_lengthening=1.0,
        pauses=CFG.pauses,
    )  # fmt: skip
    (group,) = simulate(Builder().word(3).build(), cfg).breath_groups
    assert group.air_used == pytest.approx(0.6)
    assert group.duration == pytest.approx(0.3)


# --- acceptance with the real Russian pipeline -------------------------------------------

# Short words on purpose: 20 average Russian words (~2.7 syllables) last ~10 s, beyond any
# single breath, so «split into three sentences» can only pass with ~25 syllables each.
THIRDS = [
    "Мы шли по лесу весь день и к ночи вышли к дому где жил дед с бабкой и их кот",
    "Дед дал нам чай и хлеб а кот лёг у печи и спал до утра пока мы ели и пили",
    "Утром мы снова пошли в путь через луг к реке где нас ждал друг с лодкой и с ней пёс",
]
SIXTY_WORDS = " ".join(t[0].lower() + t[1:] if i else t for i, t in enumerate(THIRDS)) + "."
SPLIT = " ".join(t + "." for t in THIRDS)
BUREAUCRATIC = (
    "В соответствии с решением общего собрания участников общества с ограниченной "
    "ответственностью принятым в связи с необходимостью приведения учредительных документов "
    "в соответствие с требованиями действующего законодательства генеральному директору "
    "поручается обеспечить подготовку документов."
)


def test_sixty_words_without_punctuation_fire_air001():
    assert len(SIXTY_WORDS.split()) == 60
    (diag,) = [d for d in airlint.check_text(SIXTY_WORDS, lang="ru") if d.rule_id == "AIR001"]
    assert "air runs out at «" in diag.message
    assert (diag.start, diag.end) == (0, len(SIXTY_WORDS))


def no_syntax():
    """Punctuation-only breathing: these tests check the engine, not the syntax pass (#8)."""
    return load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
        {"syntax": {"enabled": False}}, known_rules=set(REGISTRY)
    )


def test_same_sixty_words_in_three_sentences_do_not_fire():
    assert [d for d in airlint.check_text(SPLIT, lang="ru") if d.rule_id == "AIR001"] == []
    analysis = airlint.analyze_text(SPLIT, config=no_syntax())
    assert [g.reset for g in analysis.breath_groups] == ["full_stop"] * 3
    assert all(g.ends_in_inhale for g in analysis.breath_groups)
    assert all(g.air_used < 1.0 for g in analysis.breath_groups)


def test_bureaucratic_sentence_is_an_error():
    (diag,) = [
        d for d in airlint.check_text(BUREAUCRATIC, config=no_syntax()) if d.rule_id == "AIR001"
    ]
    assert diag.severity == "error"


def test_paragraph_break_resets_without_full_stop():
    text = "Как мы переехали в другой город\n\nМы собрали вещи за два дня и уехали рано утром."
    groups = airlint.analyze_text(text, lang="ru").breath_groups
    assert groups[0].reset == "paragraph"
    assert text[: groups[0].end].rstrip().endswith("город")


def test_comma_does_not_end_a_breath_group():
    text = "Я точно знаю, что он придёт завтра утром."
    groups = airlint.analyze_text(text, lang="ru").breath_groups
    assert len(groups) == 1


def air001(text, **kw):
    return [d for d in airlint.check_text(text, lang="ru", **kw) if d.rule_id == "AIR001"]


def test_warning_then_error_by_stretch_length_and_pinned_severity():
    text = "Он долго шёл по пустой дороге мимо старых домов и заброшенных садов к реке."
    cfg = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"})
    (group,) = airlint.analyze_text(text, lang="ru").breath_groups
    assert group.duration < cfg.rule("AIR001").params["error_breath_seconds"]
    air_seconds = group.air_used * cfg.engine["tank_seconds"]
    # A tank that holds 1/1.2 of what the phrase needs: overflow in a short group -> warning.
    tank = cfg.with_overrides(
        {"engine": {"tank_seconds": air_seconds / 1.2}}, known_rules=set(REGISTRY)
    )
    (diag,) = air001(text, config=tank)
    assert diag.severity == "warning"
    short_error = tank.with_overrides(
        {"rules": {"AIR001": {"params": {"error_breath_seconds": group.duration - 0.1}}}},
        known_rules=set(REGISTRY),
    )
    assert air001(text, config=short_error)[0].severity == "error"
    pinned = short_error.with_overrides(
        {"rules": {"AIR001": {"severity": "info"}}}, known_rules=set(REGISTRY)
    )
    assert air001(text, config=pinned)[0].severity == "info"


PARTIAL = (
    "Первое предложение тут было длинным и спокойным, без особой спешки; потом шло второе, "
    "тоже немаленькое и неторопливое, полное подробностей о погоде, о деревьях, о пятнах на "
    "стене и о красном пятне."
)


def tank6():
    """The partial-air tests need a clearly partial tank; at the default 8 s the group after
    «;» starts at ~97%, too close to full to be stable across stress models."""
    return load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
        {"engine": {"tank_seconds": 6.0}}, known_rules=set(REGISTRY)
    )


def test_partial_air_overflow_past_duration_limit_gives_one_finding():
    config = tank6().with_overrides(
        {"rules": {"AIR001": {"params": {"max_breath_seconds": 6.0}}}}, known_rules=set(REGISTRY)
    )
    first, second = airlint.analyze_text(PARTIAL, config=config).breath_groups
    assert first.duration < 6.0 < second.duration
    assert second.overflow_at is not None
    (diag,) = air001(PARTIAL, config=config)
    assert diag.metrics["duration"] == round(second.duration, 2)
    assert diag.metrics["overflow_at"] == second.overflow_at
    assert "air runs out at «" in diag.message
    assert "after the semicolon at «спешки»" in diag.message
    assert "no full breath since «Первое предложение тут»" in diag.message
    assert diag.start == 0  # the span covers the stretch since the last full breath
    assert diag.end == len(PARTIAL)
    assert diag.metrics["seconds_since_full_breath"] > diag.metrics["duration"]


def test_full_breath_tracking():
    text = PARTIAL + " Потом всё стихло."
    first, second, third = airlint.analyze_text(text, config=tank6()).breath_groups
    assert first.full_breath_start == second.full_breath_start == 0
    assert second.after_pause == "semicolon" and second.air_at_start < 1.0
    assert second.seconds_since_full_breath > second.duration
    # The full stop refills completely: the next group starts a new stretch.
    assert third.full_breath_start == text.index("Потом")
    assert third.after_pause is None and third.air_at_start == 1.0


def test_partial_refill_that_tops_up_counts_as_full_breath():
    # Short clauses: half a tank after «;» is enough to be full again.
    groups = airlint.analyze_text("Он пришёл; сел.", lang="ru").breath_groups
    assert [g.full_breath_start for g in groups] == [0, 11]


def test_max_breath_seconds_fires_even_with_air_left():
    text = "Он вошёл в комнату и сел."
    cfg = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
        {"rules": {"AIR001": {"params": {"max_breath_seconds": 0.5}}}}, known_rules=set(REGISTRY)
    )
    (diag,) = air001(text, config=cfg)
    assert "longer than 0.5 s" in diag.message


def test_json_summary_has_breath_groups():
    summary = airlint.analyze_text(SPLIT, config=no_syntax()).summary
    assert len(summary["breath_groups"]) == 3
    assert 0 < summary["duty_cycle"] < 0.5
    assert summary["speech_seconds"] > summary["pause_seconds"] > 0


# Exact paragraphs from qa/user-texts (#41 table), copied so the test does not depend on QA files.
CASCADE_CASES = [
    # (paragraph, phrase after an overflowing group that must not overflow itself)
    (
        "Очумелов делает полуоборот налево и шагает к сборищу. Около самых ворот склада, види"
        "т он, стоит вышеписанный человек в расстёгнутой жилетке и, подняв вверх правую руку,"
        " показывает толпе окровавленный палец. На полупьяном лице его как бы написано: «Ужо "
        "я сорву с тебя, шельма!» да и самый палец имеет вид знамения победы. В этом человеке"
        " Очумелов узнаёт золотых дел мастера Хрюкина. В центре толпы, растопырив передние но"
        "ги и дрожа всем телом, сидит на земле сам виновник скандала\xa0— белый борзой щенок с о"
        "строй мордой и жёлтым пятном на спине. В слезящихся глазах его выражение тоски и ужа"
        "са.",
        "белый борзой щенок",
    ),
    (
        "Жители, с которыми поговорил наш корреспондент, относятся к ремонту по-разному. «Наб"
        "ережная давно разваливается, плитка вздыблена, вечером темно, так что давно пора», —"
        " говорит пенсионерка Валентина Петровна, которая гуляет здесь с собакой каждое утро."
        " Владелец кафе на набережной Сергей Лаптев опасается, что за лето без посетителей би"
        "знес не выживет: «Восемь месяцев забора перед окнами. Кто к нам пойдёт?»",
        "говорит пенсионерка",
    ),
]


@pytest.mark.parametrize(("text", "phrase"), CASCADE_CASES)
def test_cascade_regressions_from_user_texts(text, phrase):
    """#41: short phrases after a dash no longer overflow because the previous group ran dry."""
    # Default config (tank 8 s, D12). At 6 s these phrases still overflow, but not as a cascade:
    # the group before the dash ends at ~1% air without overflowing, and the dash refills only
    # half a tank. Whether a 0.35 s pause allows a full breath is research's call (#43).
    start = text.index(phrase)
    late = [
        d.message
        for d in air001(text)
        if (d.metrics["overflow_at"] if d.metrics["overflow_at"] is not None else d.start) >= start
    ]
    assert late == []


def test_air001_suggests_a_clause_split_before_overflow():
    text = "Мы вышли на улицу, но " + "дальше " * 30 + "идти было трудно."
    (diag,) = air001(text, config=no_syntax())
    assert "Try a sentence break after «вышли на улицу,»" in diag.message
    assert diag.metrics["overflow_at"] > text.index("но")


def test_air001_caps_extreme_duration_in_message_only():
    text = "Подготовка " * 160 + "завершена."
    (diag,) = air001(text, config=no_syntax())
    assert "over 60 s" in diag.message
    first_word = text.rfind(" ", 0, diag.metrics["overflow_at"]) + 1
    assert f"line 1, column {first_word + 1}" in diag.message
    assert diag.metrics["sentence_seconds"] > 60
    assert diag.metrics["duration"] > 60


def test_air001_quotes_percentage_and_external_dash_verbatim():
    text = "Раствор был 10–20%-й — но " + "дальше " * 30 + "идти было трудно."
    (diag,) = air001(text, config=no_syntax())
    assert "Try a sentence break after «Раствор был 10–20%-й —»" in diag.message


@pytest.mark.parametrize(
    ("file", "fragment"),
    [
        ("qa/user-texts/fiction-dacha-dialogue.txt", "и обливая футболку,"),
        ("qa/user-texts/letter-procurement-clarification.txt", "заявки копий удостоверений,"),
        ("corpus/human/nonfiction/nf-glacier.txt", "Ледник —"),
        ("corpus/human/nonfiction/nf-sleep.txt", "Сон —"),
        ("corpus/human/nonfiction/nf-vaccine.txt", "Вакцина —"),
    ],
)
def test_sentence_break_hints_keep_dependent_phrases_together(file, fragment):
    from pathlib import Path

    diagnostics = air001((Path(__file__).parents[1] / file).read_text())
    assert diagnostics
    assert all(f"Try a sentence break after «{fragment}»" not in d.message for d in diagnostics)


def test_sentence_break_allowed_between_independent_dash_clauses():
    text = (
        "Мы собирались закончить проверку документов к четвергу — сотрудники лаборатории "
        "обнаружили расхождения и попросили провести дополнительные испытания перед "
        "отправкой образцов заказчику."
    )
    assert any(
        "Try a sentence break after «документов к четвергу —»" in d.message for d in air001(text)
    )
