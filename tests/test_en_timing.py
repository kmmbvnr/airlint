"""US English duration and pronunciation confidence controls for #223."""

import unicodedata

import pytest

import airlint
from airlint.lang.en import pronunciation
from airlint.linter import lint
from airlint.phonetics import Pause, PauseKind
from airlint.sources import make_source


def test_untimed_names_receive_only_a_duration_without_a_pronunciation(monkeypatch):
    monkeypatch.setattr(pronunciation, "guess", lambda _: ())
    source = make_source("case", "Qelvyn met Жанна.", "text")
    cfg = airlint.load_config(known_rules=set(airlint.REGISTRY), overrides={"lang": "en"})
    result = lint(source, cfg)
    missing = result.summary["pronunciation_uncertainties"]
    for name in ("Qelvyn", "Жанна"):
        token = next(t for t in result.analysis.text.tokens if t.text == name)
        assert token.pronunciation_source == "unknown"
        assert token.syllables == [] and token.pitch == [] and token.tts_seconds is None
        timeline = next(s for s in result.analysis.reading.timeline if s.start == token.start)
        assert timeline.duration == token.estimated_seconds > 0
        evidence = next(s for s in missing if s["text"] == name)
        assert evidence["spelling_estimate_seconds"] == round(timeline.duration, 3)
        assert source.text[evidence["start"] : evidence["end"]] == name
    assert (
        result.summary["speech_seconds"]
        > airlint.analyze_text("met.", lang="en").summary["speech_seconds"]
    )


@pytest.mark.parametrize("name", ["Siobhán", unicodedata.normalize("NFD", "Nguyễn")])
def test_folded_dictionary_names_keep_original_offsets_and_uncertainty(name):
    reading = airlint.analyze_text(f"Meet {name}.", lang="en")
    token = next(t for t in reading.text.tokens if t.text == name)
    assert token.start == 5 and token.end == 5 + len(name)
    assert token.pronunciation_source == "estimated"
    assert token.phonemes
    assert not any(
        d.rule_id.startswith("ART") for d in airlint.check_text(" ".join([name] * 5), lang="en")
    )


def test_variant_timing_records_which_of_two_syllable_counts_was_used():
    cfg = airlint.load_config(known_rules=set(airlint.REGISTRY), overrides={"lang": "en"})
    result = lint(make_source("example", "Every family.", "text"), cfg)
    for entry in result.summary["pronunciation_uncertainties"]:
        assert entry["possible_syllable_counts"] == [2, 3]
        token = next(t for t in result.analysis.text.tokens if t.start == entry["start"])
        assert entry["timed_reading"].split() == list(token.pronunciations[0])
    assert len(result.summary["pronunciation_uncertainties"]) == 2


@pytest.mark.parametrize(
    ("text", "clock", "norms"),
    [
        ("Meet at 9:05 a.m.", "9:05", ["nine", "oh", "five"]),
        ("It ends by 14:30.", "14:30", ["fourteen", "thirty"]),
        ("9:00PM.", "9:00", ["nine"]),
        ("09:01.", "09:01", ["nine", "oh", "one"]),
    ],
)
def test_clock_time_stays_on_one_source_span_without_a_colon_pause(text, clock, norms):
    doc = airlint.analyze_text(text, lang="en").text
    tokens = [t for t in doc.tokens if t.text == clock]
    assert [t.norm for t in tokens] == norms
    assert all(text[t.start : t.end] == clock for t in tokens)
    assert not any(
        isinstance(i, Pause) and i.kind == PauseKind.COLON for s in doc.sentences for i in s.items
    )


def test_clock_control_preserves_ratio_verse_and_invalid_minutes():
    for text in ("The ratio was 3:16.", "John 3:16.", "Meet at 9:70."):
        doc = airlint.analyze_text(text, lang="en").text
        assert any(
            isinstance(i, Pause) and i.kind == PauseKind.COLON
            for s in doc.sentences
            for i in s.items
        )


def test_real_kokoro_pitch_uses_only_reliable_syllable_counts():
    from airlint import models

    if not all(models.model_path(name).is_file() for name in models.KOKORO_FILES):
        pytest.skip("requires the optional downloaded Kokoro model")
    pytest.importorskip("onnx")
    cfg = airlint.load_config(
        known_rules=set(airlint.REGISTRY), overrides={"lang": "en", "duration_backend": "tts"}
    )
    for subject, expected in [("The editor", True), ("The family", False), ("Siobhán", False)]:
        text = " ".join([f"{subject} approved the final document."] * 4)
        findings = airlint.check_text(text, config=cfg)
        assert any(d.rule_id == "PRO001" for d in findings) == expected


def test_regular_plural_timing_retains_full_and_reduced_codas():
    source = "The twelfths split evenly."
    token = next(
        t for t in airlint.analyze_text(source, lang="en").text.tokens if t.norm == "twelfths"
    )
    assert token.pronunciation_source == "inflection"
    assert {r[-3:] for r in token.pronunciations} == {("F", "TH", "S"), ("L", "F", "S")}
    matches = [d for d in airlint.check_text(source, lang="en") if d.rule_id == "ART001"]
    assert [(source[d.start : d.end], d.metrics["min_consonants"]) for d in matches] == [
        ("twelfths split", 6)
    ]
    assert not any(
        d.rule_id == "ART001" for d in airlint.check_text("The twelfths rose.", lang="en")
    )


def test_regular_plural_defers_to_cmu_and_abstains_on_unsupported_forms():
    doc = airlint.analyze_text("sixths loafs foots scythes teeths Twelfths", lang="en").text
    tokens = list(doc.tokens)
    assert [t.pronunciation_source for t in tokens[:2]] == ["cmudict", "cmudict"]
    # Non-roundtripping singular, ambiguous stem, already plural base, capitalized name.
    assert all(t.pronunciation_source in {"unknown", "estimated"} for t in tokens[2:])


def test_local_oov_estimator_submits_a_complete_line_and_keeps_r_coloring(monkeypatch):
    from subprocess import CompletedProcess

    monkeypatch.setattr(pronunciation.shutil, "which", lambda _: "espeak-ng")

    def run(command, **kwargs):
        assert command[-1] == "--stdin" and kwargs["input"] == "qelvyn\n"
        return CompletedProcess(command, 0, stdout="k|w|ˈɔːɹ|n\n")

    monkeypatch.setattr(pronunciation.subprocess, "run", run)
    pronunciation.guess.cache_clear()
    try:
        assert pronunciation.guess("qelvyn") == ("K", "W", "AO1", "R", "N")
    finally:
        pronunciation.guess.cache_clear()
