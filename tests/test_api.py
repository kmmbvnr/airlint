"""The public API agreed in #4 (used by the QA golden runner, #11)."""

import pytest

import airlint
from airlint.diagnostics import Severity
from airlint.rules import REGISTRY, Rule


def test_check_text_clean():
    assert airlint.check_text("Текст.") == []


def test_check_text_unknown_lang_raises():
    with pytest.raises(airlint.UnsupportedLanguageError):
        airlint.check_text("Text.", lang="xx")


def test_check_text_unknown_mode_raises():
    with pytest.raises(airlint.ConfigError):
        airlint.check_text("Текст.", mode="poetry")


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
    (d,) = airlint.check_text(text)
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
    airlint.check_text("Текст.", mode="dialogue", config=cfg)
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
