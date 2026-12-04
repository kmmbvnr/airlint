"""Articulation rules (#9): 10+ positive and 10+ negative sentences per rule, plus the
decisions D1 (weighted junction score), D2 (vowelless proclitics), D3, D4."""

from pathlib import Path

import pytest

import airlint
from airlint.config import load_config
from airlint.lang import get_backend
from airlint.rules import REGISTRY
from airlint.rules.art import cluster_score, phonological_words, phrases


def fired(text, rule, **kw):
    return [d for d in airlint.check_text(text, lang="ru", **kw) if d.rule_id == rule]


ART001_POSITIVE = [
    "Мы изучили контекст встроенных функций.",
    "Мы ещё раз обсудили текст вступительной речи.",
    "В этом месяце у нас было много встреч с шестью новыми партнёрами.",
    "Это был текст статьи о погоде.",
    "Прочитай контекст сравнения внимательно.",
    "Он сдал тест в среду.",
    "Ему нужен паспорт в страховой.",
    "Мост стоял над рекой.",
    "Её интерес к спортсменам рос.",
    "Он взял шесть штук.",
    "Это лучший спорт в стране.",
]

ART001_NEGATIVE = [
    "Она подняла на меня спокойный взгляд.",
    "Через неделю мы снова приехали в страну.",
    "Текст был готов к утру.",
    "Мы долго гуляли по парку.",
    "Здравствуйте, дорогие друзья.",
    "Он взглянул на часы.",
    "Встреча прошла хорошо.",
    "Смерть врагам!",
    "Я пришёл, чтобы помочь.",
    "Чувство было сильным.",
    "Над рекою поднимался утренний туман.",
    "Мы ускорили выпуск готовой еды.",
]

ART002_POSITIVE = [
    "Мы оптимизировали процесс производства продуктов питания.",
    "Шла Саша по шоссе и сосала сушку.",
    "Пётр Петрович пил пиво.",
    "Сухой сыр сушили.",
    "Петр подарил прекрасный портрет.",
    "Сшила Саша Сашке шапку.",
    "Сорок сорок съели сыр.",
    "Мама мыла маленькую миску.",
    "Добрый доктор дал дельный совет.",
    "Шесть шустрых сусликов спешили.",
    "Большой белый бык бодался.",
]

ART002_NEGATIVE = [
    "Мы собрались для того чтобы обсудить бюджет.",
    "Мы ускорили выпуск готовой еды.",
    "Я пришёл, чтобы помочь.",
    "На улице начинался дождь.",
    "Все счастливые семьи похожи друг на друга.",
    "Он приехал на перекладной тележке поздно ночью.",
    "Утром мы пошли в лес за грибами.",
    "Над рекою поднимался утренний туман.",
    "Сестра сказала, что придёт завтра.",
    "Мы сидели на скамейке и молчали.",
    "Наша школа стоит на холме.",
    "Поезд пришёл точно по расписанию.",
]

ART003_POSITIVE = [
    "В тот год снег шёл всю ночь.",
    "Эти данные рассматривались исследователями как случайные.",
    "Там жил дед Петр с внуком.",
    "Тот кот спал весь день.",
    "Злой пёс рвал цепь.",
    "Пять лет шёл дождь.",
    "Интернационализация производства продолжалась.",
    "Снег шёл всю ночь.",
    "Кот спал весь день.",
    "Сто лет жил дуб.",
]

ART003_NEGATIVE = [
    "Высококвалифицированный специалист пришёл.",  # six unstressed syllables, below seven
    "Над рекою поднимался утренний туман.",
    "Это было по-настоящему интересно.",
    "Я пришёл, чтобы помочь.",
    "Мы долго гуляли по парку.",
    "Он открыл окно и посмотрел на улицу.",
    "Мама купила молоко и хлеб.",
    "Вечером мы смотрели старый фильм.",
    "Дети играли во дворе до темноты.",
    "Книга лежала на столе.",
    "Весна пришла рано в этом году.",
    "Мы шли домой через парк.",
    "Птицы пели в саду.",
]


@pytest.mark.parametrize(
    ("rule", "text"),
    [("ART001", t) for t in ART001_POSITIVE]
    + [("ART002", t) for t in ART002_POSITIVE]
    + [("ART003", t) for t in ART003_POSITIVE],
)
def test_positive(rule, text):
    assert fired(text, rule), f"{rule} should fire on «{text}»"


@pytest.mark.parametrize(
    ("rule", "text"),
    [("ART001", t) for t in ART001_NEGATIVE]
    + [("ART002", t) for t in ART002_NEGATIVE]
    + [("ART003", t) for t in ART003_NEGATIVE],
)
def test_negative(rule, text):
    found = fired(text, rule)
    assert not found, f"{rule} should not fire on «{text}»: {[d.message for d in found]}"


def test_enough_examples():
    for name in ("ART001", "ART002", "ART003"):
        assert len(globals()[f"{name}_POSITIVE"]) >= 10
        assert len(globals()[f"{name}_NEGATIVE"]) >= 10


def test_junction_message_shows_phonemes_and_span():
    text = "В этом месяце у нас было много встреч с шестью новыми партнёрами."
    (diag,) = fired(text, "ART001")
    assert "3 consonants in «ч с ш» /tɕʂʂ/" in diag.message
    assert "Reorder the words" in diag.message
    assert text[diag.start : diag.end] == "встреч с шестью"
    assert diag.metrics["score"] >= 5.0


def test_d1_place_change_between_sibilants_weighs_more():
    params = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).rule("ART001").params
    doc = get_backend("ru").analyze("встреч с шестью. текст был.")
    t = {tok.text: tok for tok in doc.tokens}
    hard = [t["встреч"].phonemes[-1], *t["с"].phonemes, t["шестью"].phonemes[0]]
    easy = [*t["текст"].phonemes[-3:], t["был"].phonemes[0]]
    assert len(hard) < len(easy)
    assert cluster_score(hard, params) > cluster_score(easy, params)


def test_d2_vowelless_proclitic_joins_next_word():
    doc = get_backend("ru").analyze("Мы приехали в страну.")
    (sentence,) = doc.sentences
    (phrase,) = phrases(sentence)
    words = [[t.text for t in w.tokens] for w in phonological_words(phrase)]
    assert words == [["Мы"], ["приехали"], ["в", "страну"]]


def test_glide_breaks_the_cluster():
    assert not fired("Она подняла на меня спокойный взгляд.", "ART001")


def test_thresholds_come_from_config():
    text = "Текст был готов к утру."
    cfg = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
        {"rules": {"ART001": {"params": {"junction_threshold": 3.0}}}}, known_rules=set(REGISTRY)
    )
    assert not fired(text, "ART001")
    assert fired(text, "ART001", config=cfg)


def test_d3_dlya_togo_chtoby_out_of_scope():
    assert not fired("Мы собрались для того чтобы обсудить бюджет.", "ART002")


def test_onset_run_message():
    (diag,) = fired("Мы оптимизировали процесс производства продуктов питания.", "ART002")
    assert "4 words begin with «п, п, п, п» /p/" in diag.message
    assert "replacing one of the words" in diag.message
    assert diag.severity == "info"


def test_sibilant_run_does_not_cross_a_pause():
    assert fired("Шла Саша по шоссе.", "ART002")
    assert not fired("Шла, Саша, по шоссе.", "ART002")


def test_clash_chain_and_unstressed_run_messages():
    (clash,) = fired("В тот год снег шёл всю ночь.", "ART003")
    assert clash.message.startswith("Stress clash: 5 stressed syllables in a row in «го́д сне́г шёл")
    (run,) = fired("Эти данные рассматривались исследователями как случайные.", "ART003")
    assert run.message.startswith("Long unstressed stretch: 7 unstressed syllables in a row")


def test_d13_three_stresses_are_not_a_clash():
    assert not fired("Сад цвёл.", "ART003")
    assert not fired("Дед пёк хлеб.", "ART003")  # 3 < clash_chain 4
    assert fired("Кот спал весь день.", "ART003")  # 4


def test_d13_pronouns_and_particles_do_not_extend_a_chain():
    assert not fired("Вот мой дом.", "ART003")
    assert not fired("Он шёл в лес, где рос гриб.", "ART003")
    assert fired(
        "В тот год снег шёл всю ночь.", "ART003"
    )  # five stressed syllables remain after the demonstrative


def test_weak_function_words_switch():
    text = "Эти данные рассматривались исследователями как случайные."
    cfg = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
        {"rules": {"ART003": {"params": {"weak_function_words": False}}}},
        known_rules=set(REGISTRY),
    )
    assert fired(text, "ART003")
    assert not fired(text, "ART003", config=cfg)  # «как» stressed: the run is 5


@pytest.mark.parametrize("word", ["Это", "только", "или", "даже", "восемь", "молоко"])
def test_unmarked_multisyllabic_words_interrupt_stress_runs(word, monkeypatch):
    from airlint.lang.ru import RussianBackend

    class NoMarks:
        def accentuate(self, text):
            return text.lower()

    ru = RussianBackend()
    ru._stress = NoMarks()
    text = "по " * 4 + word + " по" * 4
    doc = ru.analyze(text)
    uncertain = next(t for t in doc.tokens if t.text == word)
    assert uncertain.stress_unknown
    assert uncertain.stress_guessed == (word == "молоко")
    assert uncertain.stress is not None
    monkeypatch.setattr("airlint.linter.get_backend", lambda *args, **kwargs: ru)
    assert not fired(text, "ART003")


@pytest.mark.parametrize(
    "text",
    [
        "Без всяких её забот пришло к ней всё то, что отличало её.",
        "У него был тот довод.",
        "До меня верст пять будет.",
    ],
)
def test_d13_oblique_pronouns_and_demonstratives(text):
    assert not fired(text, "ART003")


def test_anchored_liquids_and_literary_controls():
    def alternations(text):
        return [d for d in fired(text, "ART002") if d.metrics.get("liquid_alternation")]

    (finding,) = alternations("Карл у Клары украл кораллы.")
    assert finding.severity == "info"
    files = sorted((Path(__file__).resolve().parents[1] / "corpus/human/literary").glob("*.txt"))
    assert files
    for path in files:
        assert not alternations(path.read_text()), path.name
