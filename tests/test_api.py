"""The public API agreed in #4 (used by the QA golden runner, #11)."""

import pytest

import airlint
from airlint.diagnostics import Severity
from airlint.rules import REGISTRY, Rule


def test_check_text_clean():
    assert airlint.check_text("Text.") == []


def test_check_text_unknown_lang_raises():
    with pytest.raises(airlint.UnsupportedLanguageError):
        airlint.check_text("Text.", lang="xx")


def test_check_text_unknown_mode_raises():
    with pytest.raises(airlint.ConfigError):
        airlint.check_text("Текст.", lang="ru", mode="poetry")


IMPLEMENTED = {
    "AIR001",
    "AIR002",
    "ART001",
    "ART002",
    "ART003",
    "RHY001",
    "RHY002",
    "RHY003",
    "RHY004",
}


def test_implemented_flags():
    assert {rid for rid, r in REGISTRY.items() if r.implemented} == IMPLEMENTED


def test_top_level_exports():
    assert airlint.Diagnostic is airlint.diagnostics.Diagnostic
    assert callable(airlint.load_config)
    assert isinstance(airlint.load_config(known_rules=set(REGISTRY)), airlint.Config)


def test_check_text_returns_diagnostics_with_offsets(monkeypatch):
    def check(ctx):
        start = ctx.text.find("шш")
        yield ctx.diagnostic(start, start + 2, "found", {"k": 1})

    monkeypatch.setitem(REGISTRY, "AIR001", Rule("AIR001", "x", Severity.WARNING, "x", check))
    text = "Строка\nаашш"
    (d,) = airlint.check_text(text, lang="ru")
    assert isinstance(d, airlint.Diagnostic)
    assert (d.rule_id, d.start, d.end, d.line, d.column) == ("AIR001", 9, 11, 2, 3)
    assert text[d.start : d.end] == "шш"
    assert d.severity == "warning" and d.metrics == {"k": 1} and d.message == "found"


def test_check_text_config_and_mode(monkeypatch, tmp_path):
    seen = {}

    def check(ctx):
        seen["mode"] = ctx.config.mode
        return ()

    monkeypatch.setitem(REGISTRY, "AIR001", Rule("AIR001", "x", Severity.WARNING, "x", check))
    cfg_file = tmp_path / "c.yaml"
    cfg_file.write_text("rules: {RHY004: {enabled: false}}\n")
    cfg = airlint.load_config(str(cfg_file), known_rules=set(REGISTRY))
    airlint.check_text("Текст.", lang="ru", mode="dialogue", config=cfg)
    assert seen["mode"] == "dialogue"


def test_diagnostic_outside_rule_raises():
    from airlint.diagnostics import LineIndex
    from airlint.linter import LintContext
    from airlint.sources import make_source

    ctx = LintContext(
        source=make_source("x", "abc", "text"),
        config=airlint.load_config(known_rules=set(REGISTRY)),
        backend=None,
        index=LineIndex("abc"),
        summary={},
    )
    with pytest.raises(RuntimeError):
        ctx.diagnostic(0, 1, "x")


@pytest.mark.parametrize(("lang", "word"), [("ru", "Документ"), ("en", "Document")])
def test_plain_url_is_silent_in_both_public_apis(lang, word):
    url = "https://example.org/" + "administration/configuration/" * 8 + "index?q=3#ref"
    analysis = airlint.analyze_text(url, lang=lang)
    assert analysis.summary["speech_seconds"] == 0
    assert analysis.text.text == url
    assert list(analysis.text.tokens) == []
    assert airlint.check_text(url, lang=lang) == []

    body = url + "\r\n" + " ".join([word] * 60) + "."
    tokens = list(airlint.analyze_text(body, lang=lang).text.tokens)
    assert tokens[0].start == len(url) + 2
    assert all(body[t.start : t.end] == word for t in tokens)
    findings = [d for d in airlint.check_text(body, lang=lang) if d.rule_id == "AIR001"]
    assert findings and all(d.start >= len(url) + 2 and d.line == 2 for d in findings)


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_doi_silence_agrees_in_public_apis(lang):
    identifiers = "DOI: 10.1159/000316976"
    assert airlint.analyze_text(identifiers, lang=lang).summary["speech_seconds"] == 0
    assert airlint.check_text(identifiers, lang=lang) == []
    text = identifiers + "\r\n3.12 cm."
    analysis = airlint.analyze_text(text, lang=lang)
    assert analysis.text.text == text
    assert next(iter(analysis.text.tokens)).start == text.index("3.12")
    assert (
        analysis.summary["speech_seconds"]
        == airlint.analyze_text("3.12 cm.", lang=lang).summary["speech_seconds"]
    )


@pytest.mark.parametrize("lang", ["en", "ru"])
def test_versions_keep_spoken_duration_without_numeric_stress_clashes(lang):
    for text, version in [("Python 3.12", "3.12"), ("Atlas v1.0", "v1.0")]:
        reading = airlint.analyze_text(text, lang=lang)
        assert (
            reading.summary["speech_seconds"]
            > airlint.analyze_text(text.split()[0], lang=lang).summary["speech_seconds"]
        )
        tokens = [t for t in reading.text.tokens if t.start >= text.index(version)]
        assert tokens and all(text[t.start : t.end] == t.text for t in tokens)
        assert not any(d.rule_id == "ART003" for d in airlint.check_text(text, lang=lang))
    if lang == "en":

        def spoken(text):
            return [t.norm for t in airlint.analyze_text(text, lang="en").text.tokens]

        assert spoken("Python 3.12") == ["python", "three", "point", "twelve"]
        assert spoken("Atlas v2.10.3") == [
            "atlas",
            "version",
            "two",
            "point",
            "ten",
            "point",
            "three",
        ]
        assert spoken("Requires Python 3.12.2 or newer.") == [
            "requires",
            "python",
            "three",
            "point",
            "twelve",
            "point",
            "two",
            "or",
            "newer",
        ]
        assert spoken("Release 1.2.3 is available.") == [
            "release",
            "one",
            "point",
            "two",
            "point",
            "three",
            "is",
            "available",
        ]
        assert spoken("Release 3.12 kg.") == [
            "release",
            "three",
            "point",
            "one",
            "two",
            "kilograms",
        ]
        assert spoken("3.12 cm") == ["three", "point", "one", "two", "centimeters"]


def test_default_language_and_config_override(tmp_path, capsys):
    from airlint.cli import main

    english = "The sixth strict test is over."
    assert airlint.analyze_text(english).summary == airlint.analyze_text(english, lang="en").summary
    assert airlint.check_text(english) == airlint.check_text(english, lang="en")

    path = tmp_path / "draft.txt"
    path.write_text(english)
    config = tmp_path / "airlint.yaml"
    config.write_text("lang: ru\nduration_backend: rules\n")
    russian = airlint.load_config(str(config), known_rules=set(REGISTRY))
    assert russian.raw["tts"]["model"] == "silero-v5-cis-base"
    (word,) = airlint.analyze_text("Дождь.", config=russian).text.tokens
    assert word.pronunciation_source is None
    assert airlint.check_text(english, config=russian, lang="en") == airlint.check_text(
        english, config=russian.with_overrides({"lang": "en"}, known_rules=set(REGISTRY))
    )

    args = ["check", "--backend", "rules", "--format", "json", str(path)]
    assert main(args) == 1
    implicit = capsys.readouterr().out
    assert main([*args, "--config", str(config), "--lang", "en"]) == 1
    assert capsys.readouterr().out == implicit
