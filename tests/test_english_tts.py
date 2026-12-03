"""English acoustic alignment without requiring a model download in CI."""

import pytest

import airlint
from airlint.lang.en import tts
from airlint.models import KOKORO_FILES


class TimedVoice:
    def predict(self, symbols):
        assert 1 <= len(symbols) <= 510
        return [(0.025, [100.0, 200.0]) for _ in symbols]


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


def test_real_kokoro_pitch_controls_when_cached():
    if not all(tts.models.model_path(name).is_file() for name in KOKORO_FILES):
        pytest.skip("requires the optional downloaded Kokoro model")
    pytest.importorskip("onnx")
    cfg = airlint.load_config(
        known_rules=set(airlint.REGISTRY), overrides={"lang": "en", "duration_backend": "tts"}
    )
    sentence = "The editor approved the final document."
    positive = " ".join([sentence] * 4)
    arrows = "\n".join(["→ " + sentence] * 4)
    assert any(d.rule_id == "PRO001" for d in airlint.check_text(positive, config=cfg))
    assert not any(d.rule_id == "PRO001" for d in airlint.check_text(arrows, config=cfg))
