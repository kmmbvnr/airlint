"""English acoustic alignment without requiring a model download in CI."""

import pytest

import airlint
from airlint.lang.en import tts
from airlint.linter import lint
from airlint.models import KOKORO_FILES
from airlint.sources import make_source


class TimedVoice:
    def predict(self, symbols):
        assert 1 <= len(symbols) <= 510
        return [(0.025, [100.0, 200.0], [5.0, 5.0]) for _ in symbols]


def test_english_timing_stays_on_source_tokens(monkeypatch, tmp_path):
    monkeypatch.setenv("AIRLINT_CACHE", str(tmp_path))
    for name in KOKORO_FILES:
        tts.models.model_path(name).touch()
    monkeypatch.setattr(tts, "_predictor", lambda *_: TimedVoice())
    cfg = airlint.load_config(
        known_rules=set(airlint.REGISTRY), overrides={"lang": "en", "duration_backend": "tts"}
    )
    text = "Review 23 pages, then " + "check the pages " * 65 + "again."
    doc = airlint.analyze_text(text, config=cfg).text
    assert all(t.tts_seconds > 0 and text[t.start : t.end] == t.text for t in doc.tokens)
    assert all(t.pitch == [150.0] * len([p for p in t.phonemes if p.is_vowel]) for t in doc.tokens)
    assert len([t for t in doc.tokens if t.text == "23"]) == 2


def test_russian_model_cannot_be_selected_for_english():
    with pytest.raises(airlint.ConfigError, match="English TTS requires"):
        airlint.load_config(
            known_rules=set(airlint.REGISTRY),
            overrides={
                "lang": "en",
                "duration_backend": "tts",
                "tts": {"model": "silero-v5-cis-base"},
            },
        )


@pytest.mark.parametrize("kind", ["text", "markdown"])
def test_real_kokoro_pitch_controls_when_cached(kind):
    if not all(tts.models.model_path(name).is_file() for name in KOKORO_FILES):
        pytest.skip("requires the optional downloaded Kokoro model")
    pytest.importorskip("onnx")
    cfg = airlint.load_config(
        known_rules=set(airlint.REGISTRY), overrides={"lang": "en", "duration_backend": "tts"}
    )
    sentence = "The editor approved the final document."
    positive = " ".join([sentence] * 4)
    arrows = "\n" * 10 + (
        "→ Compare the first set of results\n→ Review the second set with the team\n"
        "→ Write down the remaining differences\nWhen the problems recur, notify the editor."
    )

    def pitch_spans(text):
        return [
            (d.start, d.end)
            for d in lint(make_source("case", text, kind), cfg).diagnostics
            if d.rule_id == "PRO001"
        ]

    assert pitch_spans(arrows) == []
    assert pitch_spans(positive) == [(0, len(positive) - 1)]
    assert pitch_spans("→ " + positive + "\n→ Check the file.") == [(2, len(positive) + 1)]


def test_real_kokoro_accepts_maximum_length_when_cached():
    if not all(tts.models.model_path(name).is_file() for name in KOKORO_FILES):
        pytest.skip("requires the optional downloaded Kokoro model")
    pytest.importorskip("onnx")
    model = tts._predictor(*(tts.models.require(name) for name in KOKORO_FILES))
    timings = model.predict("a" * 510)
    assert len(timings) == 510 and all(seconds > 0 for seconds, _, _ in timings)


@pytest.mark.parametrize(
    ("mark", "frames", "energy", "reported", "retimed"),
    [
        (",", 20, 1.0, True, True),
        (",", 18, 1.0, True, False),
        ("", 20, 1.0, True, False),
        (",", 20, 5.0, False, False),
    ],
)
def test_quiet_boundary_accounting(mark, frames, energy, reported, retimed):
    from airlint.lang.en.boundaries import word_pauses
    from airlint.phonetics import Pause, PauseKind, Token

    left = Token("if", "if", 0, 2)
    right = Token("so", "so", 3 + len(mark), 5 + len(mark))
    comma = Pause(PauseKind.COMMA, 2, 3)
    items = [left, comma, right] if mark else [left, right]
    chunk = [("f", left, False)]
    if mark:
        chunk.append((mark, comma, False))
    chunk.extend([(" ", None if mark else left, False), ("s", right, False)])
    # Four quiet frames at the word margins. A punctuation symbol and its
    # separator have distinct owners; the latter was previously discarded.
    quiet = [energy] * (frames - 4)
    envelopes = [[5, 5, energy, energy]]
    envelopes.extend([quiet[:8], quiet[8:]] if mark else [quiet])
    envelopes.append([energy, energy, 5, 5])

    class Voice:
        def predict(self, symbols):
            return [(len(e) * 0.0125, [0.0] * len(e), e) for e in envelopes]

    tts._annotate_chunk(Voice(), chunk, word_pauses(items))
    if reported:
        assert left.following_model_quiet == (right.start, frames * 0.0125)
    else:
        assert left.following_model_quiet is None
    if retimed:
        assert comma.tts_seconds == pytest.approx(frames * 0.0125)
        assert [left.tts_seconds, right.tts_seconds] == pytest.approx([0.025, 0.025])
    elif mark:
        assert comma.tts_seconds == pytest.approx(0.1)
        assert [left.tts_seconds, right.tts_seconds] == pytest.approx([0.05, 0.05])
    else:
        assert left.tts_seconds == pytest.approx(0.05 + len(quiet) * 0.0125)


def test_quiet_interval_cannot_cross_source_expansion_or_block():
    from airlint.lang.en.boundaries import apply_quiet_intervals, word_pauses
    from airlint.phonetics import Pause, PauseKind, Token

    left = Token("23", "twenty", 0, 2)
    right = Token("23", "three", 0, 2)
    following = Token("go", "go", 5, 7)
    paragraph = Pause(PauseKind.PARAGRAPH, 2, 5)
    pairs = word_pauses([left, right, paragraph, following])
    for a, b in [(left, right), (right, following)]:
        apply_quiet_intervals(
            [("a", a, False), (" ", a, False), ("b", b, False)],
            [(0.1, [0] * 8, [0] * 8)] * 3,
            pairs,
        )
        assert a.following_model_quiet is None


def test_real_kokoro_reports_whitespace_quiet_without_an_inhale_when_cached():
    if not all(tts.models.model_path(name).is_file() for name in KOKORO_FILES):
        pytest.skip("requires the optional downloaded Kokoro model")
    pytest.importorskip("onnx")
    text = "On the far side of the hill a soft wind turned to rain."
    cfg = airlint.load_config(
        known_rules=set(airlint.REGISTRY),
        overrides={"lang": "en", "duration_backend": "tts", "syntax": {"enabled": False}},
    )
    result = lint(make_source("case", text, "text"), cfg)
    gap = text.index(" a soft")
    assert any(
        q["start"] == gap and q["end"] == gap + 1 and q["seconds"] >= 0.15
        for q in result.summary["model_quiet_intervals"]
    )
    assert not any(
        s.pause and s.start == gap and s.end == gap + 1 for s in result.analysis.reading.timeline
    )
