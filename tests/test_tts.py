"""Level-2 backend (#10): TTS durations and pitch, PRO001, models, ``--backend tts``.

Most tests use a fake predictor, so they run without torch or the 92 MB model. The last test
runs the real Silero model when it is downloaded (``airlint models download``).
"""

import importlib.util
import itertools

import pytest

import airlint
from airlint import cli, linter, models
from airlint.config import load_config
from airlint.lang.ru import tts
from airlint.phonetics import Pause, PauseKind
from airlint.rules import REGISTRY, pro
from airlint.sources import make_source

MONOTONE = (
    "Компания открыла новый офис в центре города. Отдел запустил новый продукт для клиентов. "
    "Директор подписал новый договор с партнёром. Магазин получил новую партию товаров."
)


class FakePredictor:
    """0.06 s per letter, 0.02 s per space, 0.3 s per punctuation mark; a rise-fall melody.

    ``long_space_after`` stretches the space after that word to 0.4 s (a pause cue).
    """

    def __init__(self, long_space_after: str | None = None) -> None:
        self.long_space_after = long_space_after
        self.calls: list[str] = []

    def known(self, ch: str) -> bool:
        return ch != "«"

    def predict(self, text: str) -> tuple[list[float], list[float]]:
        self.calls.append(text)
        seconds, pitch = [], []
        for i, ch in enumerate(text):
            if ch == " ":
                before = text[:i].split(" ")[-1].replace("+", "")
                seconds.append(0.4 if before == self.long_space_after else 0.02)
            elif ch in ",.;:?…":
                seconds.append(0.3)
            else:
                seconds.append(0.06)
            pitch.append(1.0 - abs(2 * i / max(1, len(text) - 1) - 1))  # rise, then fall
        return seconds, pitch


def tts_config(**overrides):
    return load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"}).with_overrides(
        {"duration_backend": "tts", "tts": {"time_scale": 1.0}, **overrides},
        known_rules=set(REGISTRY),
    )


@pytest.fixture
def fake(monkeypatch):
    """Install a fake predictor for the default model and speaker."""

    def install(predictor):
        cfg = tts_config()
        key = (str(models.model_path(cfg.raw["tts"]["model"])), cfg.raw["tts"]["speaker"])
        monkeypatch.setitem(linter._predictors, key, predictor)
        return predictor

    return install


# --- alignment ------------------------------------------------------------------------------


def test_model_input_is_our_stressed_words_and_inner_punctuation(fake):
    p = fake(FakePredictor())
    airlint.analyze_text("Кошка спит, «собака» лает.", config=tts_config())
    (sent,) = p.calls
    assert "+" in sent  # our stress marks, not the model's
    assert sent.startswith("к+ошка сп+ит, соб+ака л+ает")
    assert "«" not in sent


def test_token_time_is_its_letters_plus_following_space(fake):
    fake(FakePredictor())
    a = airlint.analyze_text("Кошка спит.", config=tts_config())
    cat, sleeps = list(a.text.tokens)
    assert cat.tts_seconds == pytest.approx(6 * 0.06 + 0.02)  # к + о ш к а, then a space
    assert sleeps.tts_seconds == pytest.approx(5 * 0.06)
    assert len(cat.pitch) == 2  # one value per vowel


def test_engine_uses_predicted_token_time():
    text = "Кошка спит на окне."
    rules_config = load_config(
        known_rules=set(REGISTRY), overrides={"lang": "ru", "duration_backend": "rules"}
    )
    rules = airlint.analyze_text(text, config=rules_config).breath_groups[0].duration
    cfg = tts_config()
    key = (str(models.model_path(cfg.raw["tts"]["model"])), cfg.raw["tts"]["speaker"])
    slow = FakePredictor()
    slow.predict = lambda s: ([0.2] * len(s), [0.0] * len(s))  # type: ignore[method-assign]
    linter._predictors[key] = slow
    try:
        predicted = airlint.analyze_text(text, config=cfg).breath_groups[0].duration
    finally:
        del linter._predictors[key]
    assert predicted > rules * 1.5


def test_inner_comma_takes_predicted_duration_final_stop_keeps_config(fake):
    fake(FakePredictor())
    a = airlint.analyze_text("Кошка спит, собака лает.", config=tts_config())
    items = [i for s in a.text.sentences for i in s.items if isinstance(i, Pause)]
    comma = next(p for p in items if p.kind is PauseKind.COMMA)
    stop = next(p for p in items if p.kind is PauseKind.FULL_STOP)
    assert comma.tts_seconds == pytest.approx(0.3)
    assert stop.tts_seconds is None


def test_long_predicted_space_becomes_optional_inhale_candidate(fake):
    fake(FakePredictor(long_space_after="города"))
    text = "Решение о строительстве нового моста в центре города было принято вчера."
    a = airlint.analyze_text(text, config=tts_config(syntax={"enabled": False}))
    cues = [i for s in a.text.sentences for i in s.items
            if isinstance(i, Pause) and i.tts_seconds == pytest.approx(0.4)]  # fmt: skip
    assert len(cues) == 1
    assert cues[0].kind is PauseKind.SYNTAX and cues[0].optional
    assert text[: cues[0].start].endswith("города")


@pytest.mark.parametrize(
    ("text", "left"),
    [
        (
            "Вакцинация является наиболее эффективным методом "
            "предотвращения инфекционных заболеваний.",
            "предотвращения",
        ),
        ("Организм борется с естественным или «диким» патогеном.", "естественным"),
    ],
)
def test_tts_long_space_inside_noun_phrase_stays_in_token_time(fake, text, left):
    def read(predictor):
        fake(predictor)
        doc = airlint.analyze_text(text, config=tts_config()).text
        token = next(t for t in doc.tokens if t.norm == left)
        cues = [
            item
            for sentence in doc.sentences
            for item in sentence.items
            if isinstance(item, Pause) and item.kind is PauseKind.SYNTAX and item.start == token.end
        ]
        return token.tts_seconds, cues

    normal, _ = read(FakePredictor())
    stretched, cues = read(FakePredictor(long_space_after=left))
    assert cues == []
    assert stretched - normal == pytest.approx(0.4 - 0.02)


def test_unknown_characters_are_dropped_and_counted():
    stats = tts.Prediction()
    doc = airlint.analyze_text("Кошка спит.", lang="ru").text
    p = FakePredictor()
    p.known = lambda ch: ch != "ш"  # type: ignore[method-assign]
    for s in doc.sentences:
        tts.annotate_sentence(s, p, {"pause_cue_seconds": 0.15}, stats)
    assert stats.dropped == 1 and stats.sentences == 1
    assert "ш" not in p.calls[0]


# --- PRO001 ---------------------------------------------------------------------------------


def test_contour_bins():
    assert pro.contour([1, 2, 3, 4, 5, 6, 7, 8], 4) == [1.5, 3.5, 5.5, 7.5]
    assert pro.contour([1, 2], 4) == [1, 1, 2, 2]


def test_monotone_windows_need_shape_range_and_length():
    rise_fall = [0.0, 0.5, 1.0, 0.8, 0.3, -0.2]
    flat_fall = [0.6, 0.6, 0.5, 0.2, -0.1, -0.4]
    kw = dict(window=3, points=4, min_correlation=0.6, min_range_ratio=0.6, max_length_cv=0.15)
    assert pro.monotone_windows([rise_fall] * 3, [3.0, 3.1, 2.9], **kw) == [(0, 3, 1.0)]
    assert pro.monotone_windows([rise_fall, flat_fall, rise_fall], [3, 3, 3], **kw) == []
    assert pro.monotone_windows([rise_fall] * 3, [1.0, 3.0, 5.0], **kw) == []  # lengths vary
    small = [v * 0.3 for v in rise_fall]
    assert pro.monotone_windows([rise_fall, small, rise_fall], [3, 3, 3], **kw) == []


def test_pro001_fires_on_same_melody_with_tts(fake):
    fake(FakePredictor())
    found = [d for d in airlint.check_text(MONOTONE, config=tts_config()) if d.rule_id == "PRO001"]
    assert len(found) == 1
    assert found[0].metrics["sentences"] == 4
    assert found[0].start == 0


def test_pro001_short_sentence_breaks_windows_and_highlights(fake):
    fake(FakePredictor())
    sentence = "Компания открыла новый офис в центре города."
    triple = " ".join([sentence] * 3)

    def findings(text):
        return [d for d in airlint.check_text(text, config=tts_config()) if d.rule_id == "PRO001"]

    assert findings(f"{sentence} Да. {sentence} {sentence}") == []
    (control,) = findings(triple)
    text = f"{triple} Да. {triple}"
    left, right = findings(text)
    for diagnostic, offset in ((left, 0), (right, text.rindex(triple))):
        assert diagnostic.metrics == control.metrics
        assert (diagnostic.start, diagnostic.end) == (offset + control.start, offset + control.end)


def test_pro001_silent_under_rules_backend():
    config = load_config(
        known_rules=set(REGISTRY), overrides={"lang": "ru", "duration_backend": "rules"}
    )
    assert [d for d in airlint.check_text(MONOTONE, config=config) if d.rule_id == "PRO001"] == []
    rule = REGISTRY["PRO001"]
    assert rule.check is not None and rule.backend == "tts"
    assert not rule.implemented  # not in the default configuration


# --- models and CLI -------------------------------------------------------------------------


def test_cache_dir_env(monkeypatch, tmp_path):
    monkeypatch.setenv("AIRLINT_CACHE", str(tmp_path))
    assert models.model_path("silero-v5-cis-base") == tmp_path / "v5_cis_base.pt"
    with pytest.raises(models.ModelError, match="airlint models download silero-v5-cis-base"):
        models.require("silero-v5-cis-base")


def test_download_rejects_bad_checksum(monkeypatch, tmp_path):
    import io

    monkeypatch.setenv("AIRLINT_CACHE", str(tmp_path))
    monkeypatch.setattr(models.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"junk"))
    with pytest.raises(models.ModelError, match="SHA-256 mismatch"):
        models.download("silero-v5-cis-base")
    assert list(tmp_path.iterdir()) == []  # the partial file is removed


def test_check_backend_tts_without_model_exits_2(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("AIRLINT_CACHE", str(tmp_path))
    monkeypatch.setattr(linter, "_predictors", {})
    path = tmp_path / "a.txt"
    path.write_text("Кошка спит.", encoding="utf-8")
    assert cli.main(["check", "--lang", "ru", str(path), "--backend", "tts"]) == 2
    assert "airlint models download" in capsys.readouterr().err


def test_models_list(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("AIRLINT_CACHE", str(tmp_path))
    assert cli.main(["models", "list"]) == 0
    assert "silero-v5-cis-base" in capsys.readouterr().out


def test_bad_duration_backend_is_a_config_error():
    from airlint.config import ConfigError

    with pytest.raises(ConfigError, match="duration_backend"):
        load_config(known_rules=set(REGISTRY), overrides={"duration_backend": "piper"})


# --- the real model -------------------------------------------------------------------------

HAVE_MODEL = (
    importlib.util.find_spec("torch") is not None
    and models.model_path("silero-v5-cis-base").is_file()
)


@pytest.mark.skipif(not HAVE_MODEL, reason="needs airlint[neural] and the downloaded model")
def test_real_silero_model():
    a = airlint.analyze_text(MONOTONE, config=tts_config())
    tokens = list(a.text.tokens)
    assert all(t.tts_seconds and t.tts_seconds > 0 for t in tokens)
    assert all(len(t.pitch) == sum(p.is_vowel for p in t.phonemes) for t in tokens
               if not t.expanded)  # fmt: skip
    # Predicted speech of 4 short sentences lands in a sane range (rules give ~11 s).
    total = sum(g.duration for g in a.breath_groups)
    assert 6 < total < 20
    assert all(abs(x - y) < 5 for x, y in itertools.pairwise(g.duration for g in a.breath_groups))


def test_pro001_markdown_blocks_keep_independent_highlights(fake):
    fake(FakePredictor())
    sentence = "Компания открыла новый офис в центре города."
    fence = "\n\n```sh\nbakup check\n```\n\n"
    triple = " ".join([sentence] * 3)

    def spans(text):
        result = linter.lint(make_source("steps.md", text, "markdown"), tts_config())
        return [(d.start, d.end) for d in result.diagnostics if d.rule_id == "PRO001"]

    assert spans(f"1. {sentence}{fence}2. {sentence}{fence}3. {sentence}") == []
    (control,) = spans(triple)
    assert control == (0, len(triple) - 1)
    report = f"{triple}{fence}{triple}"
    assert spans(report) == [control, (report.rindex(triple), len(report) - 1)]


@pytest.mark.parametrize("gap", ["\n\n", "\n— ", "\n– "])
def test_pro001_separates_paragraphs_and_dialogue_turns(fake, gap):
    fake(FakePredictor())
    sentence = "Компания открыла новый офис в центре города."
    triple = " ".join([sentence] * 3)

    def spans(text):
        return [
            (d.start, d.end, d.metrics)
            for d in airlint.check_text(text, config=tts_config())
            if d.rule_id == "PRO001"
        ]

    assert spans(sentence + gap + sentence + " " + sentence) == []
    (control,) = spans(triple)
    text = triple + gap + triple
    # A leading dialogue dash changes the predictor input and its pitch contour.
    (second_control,) = spans(gap.lstrip("\n") + triple)
    assert spans(text) == [control, (text.rindex(triple), len(text) - 1, second_control[2])]
    assert spans("— " + sentence + "\n" + sentence + " " + sentence) == []


@pytest.mark.parametrize("source", ["25.11.2026", "1 234 567", "https://example.com", "10:30"])
def test_optional_inhale_cannot_split_source_expansion(fake, source):
    class LongSpaces(FakePredictor):
        def predict(self, text):
            seconds, pitch = super().predict(text)
            return [
                0.5 if char == " " else duration
                for char, duration in zip(text, seconds, strict=True)
            ], pitch

    fake(LongSpaces())
    text = f"Исх. № 147 от {source}."
    rules = load_config(
        known_rules=set(REGISTRY), overrides={"lang": "ru", "duration_backend": "rules"}
    )
    for cfg in (rules, tts_config()):
        analysis = airlint.analyze_text(text, config=cfg)
        for sentence in analysis.text.sentences:
            for i, item in enumerate(sentence.items):
                if isinstance(item, Pause) and item.kind == PauseKind.SYNTAX:
                    prev = sentence.items[i - 1]
                    next_word = sentence.items[i + 1]
                    assert prev.end <= next_word.start
        if cfg is rules and source == "25.11.2026":
            assert len(analysis.breath_groups) == 1


@pytest.mark.parametrize(
    ("file", "expected"),
    [
        ("air001-01-zakon", True),
        ("air001-04-instrukciya", True),
        ("none-05-long-ok", False),
    ],
)
def test_real_tts_breath_control(file, expected):
    from pathlib import Path

    if not importlib.util.find_spec("torch"):
        pytest.skip("install the neural extra for the real-model controls")
    try:
        models.require("silero-v5-cis-base")
    except models.ModelError as exc:
        pytest.skip(str(exc))
    path = Path(__file__).parents[1] / "corpus" / "defects" / (file + ".txt")
    cfg = load_config(
        known_rules=set(REGISTRY), overrides={"lang": "ru", "duration_backend": "tts"}
    )
    found = airlint.check_text(path.read_text(), config=cfg)
    assert any(d.rule_id == "AIR001" for d in found) == expected
