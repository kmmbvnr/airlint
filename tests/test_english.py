"""US-English CLI/API controls for the level 1 backend (#70, #87, #176)."""

import json

import pytest

import airlint
from airlint import cli
from airlint.lang.en.pronunciation import guess
from airlint.linter import lint
from airlint.phonetics import Pause, PauseKind
from airlint.sources import make_source


def english_config(**settings):
    return airlint.load_config(
        known_rules=set(airlint.REGISTRY), overrides={"lang": "en", **settings}
    )


def fired(text, rule, **kwargs):
    return [d for d in airlint.check_text(text, lang="en", **kwargs) if d.rule_id == rule]


def test_dictionary_stress_and_normalization_keep_source_spans():
    text = "Dr. Lane can't meet the U.S. team. She paid $3.50 for 21st place in 2024."
    sentences = list(airlint.analyze_text(text, lang="en").text.sentences)
    assert len(sentences) == 2
    tokens = sentences[0].tokens
    assert [t.norm for t in tokens] == ["doctor", "lane", "can't", "meet", "the", "u.s.", "team"]
    assert tokens[-2].pronunciation_source == "initialism"
    assert sum(s.stressed for s in tokens[-2].syllables) == 2
    dollar = [t for t in sentences[1].tokens if t.text == "$3.50"]
    assert [t.norm for t in dollar] == ["three", "dollars", "and", "fifty", "cents"]
    assert all(text[t.start : t.end] == t.text for s in sentences for t in s.tokens)
    assert [t.norm for t in sentences[1].tokens if t.text == "21st"] == ["twenty", "first"]
    assert [t.norm for t in sentences[1].tokens if t.text == "2024"] == ["twenty", "twenty", "four"]


def test_initials_and_numeric_marks_are_not_extra_stops():
    text = "J. R. Gray left at 5 p.m. She sold 10 kg at 2.5%."
    s1, s2 = airlint.analyze_text(text, lang="en").text.sentences
    assert [i.kind for i in s1.items if isinstance(i, Pause)] == [PauseKind.FULL_STOP]
    assert [t.norm for t in s2.tokens] == [
        "she",
        "sold",
        "ten",
        "kilograms",
        "at",
        "two",
        "point",
        "five",
        "percent",
    ]


def test_context_resolves_lexical_stress_and_retains_uncertain_readings():
    doc = airlint.analyze_text("Please record a record. I read the note.", lang="en").text
    verb, noun, read = [t for t in doc.tokens if t.norm in {"record", "read"}]
    assert {tuple(p[-1] for p in r if p[-1].isdigit()) for r in verb.pronunciations} == {("0", "1")}
    assert {tuple(p[-1] for p in r if p[-1].isdigit()) for r in noun.pronunciations} == {("1", "0")}
    assert len(read.pronunciations) == 2
    assert not fired("The FBI called twice.", "ART003")


def test_oov_abstention_override_and_ru_default(tmp_path, monkeypatch):
    monkeypatch.setattr("airlint.lang.en.pronunciation.shutil.which", lambda _: None)
    guess.cache_clear()
    plain = "They called Qelvyn and Жанна."
    predicted = lint(make_source("x", plain, "text"), english_config())
    unknown = [
        (t.text, t.start, t.end)
        for t in predicted.analysis.text.tokens
        if t.pronunciation_source == "unknown"
    ]
    assert [text for text, _, _ in unknown] == ["Qelvyn", "Жанна"]
    assert all(plain[a:b] == word for word, a, b in unknown)
    assert {
        t["text"]
        for t in predicted.summary["pronunciation_uncertainties"]
        if t["source"] == "unknown"
    } == {"Qelvyn", "Жанна"}
    cfg = english_config(pronunciations={"Qelvyn": "K EH1 L V IH0 N"})
    override = next(
        t for t in airlint.analyze_text(plain, config=cfg).text.tokens if t.text == "Qelvyn"
    )
    assert override.pronunciation_source == "override" and len(override.syllables) == 2
    assert not any(
        t.pronunciation_source
        for t in airlint.analyze_text("Короткое слово.", lang="ru").text.tokens
    )


def test_en_articulation_depends_on_all_readings():
    (d,) = fired("The sixths sprang from the strings.", "ART001")
    assert (d.start, d.end) == (4, 17)
    assert not fired("The notes rose from the strings.", "ART001")
    # Heteronym "record" has noun/verb stress; neither reading may be assumed.
    assert not fired("Rock bands record songs.", "ART003")
    assert fired("Big red dogs bark.", "ART003")
    assert fired("Bright brave bold brown bears run.", "ART002")


def test_en_breath_rhythm_and_syntax_controls():
    long = (
        "The county records office requires the submission of a certified copy of the original "
        "deed of transfer of ownership of the property described in the application for the "
        "renewal of the permit for the operation of the mill."
    )
    assert fired(long, "AIR001")
    assert not fired("Send the office a copy of the deed. It shows who owns the mill.", "AIR001")
    delayed = (
        "The inspector, after reviewing the invoices from every supplier and comparing each "
        "amount with the figures in the original contract, signed the form."
    )
    (d,) = fired(delayed, "AIR002")
    assert (d.metrics["subject"], d.metrics["verb"]) == ("inspector", "signed")
    assert not fired(delayed, "AIR002", config=english_config(syntax={"enabled": False}))
    assert not fired("The team that developed the new office equipment sent a report.", "AIR002")
    chant = " ".join(["We check the gate."] * 6)
    assert fired(chant, "RHY003") and fired(chant, "RHY001")
    assert not fired("Stop. Look. Listen. Only then cross the tracks.", "RHY001")
    assert not fired(" ".join(["Do you know where it went?"] * 6), "RHY003")


def test_config_file_and_cli_modes(tmp_path, capsys, monkeypatch):
    cfg = tmp_path / "english.yaml"
    cfg.write_text("lang: en\nengine: {tank_seconds: 9}\n")
    data = airlint.load_config(str(cfg), known_rules=set(airlint.REGISTRY))
    assert data.engine["durations"]["vowel"] == 0.0539 and data.engine["tank_seconds"] == 9
    p = tmp_path / "draft.md"
    p.write_text("# Note\n\nThe sixths sprang from the strings.\n")
    assert cli.main(["check", str(p), "--config", str(cfg), "--format", "json"]) == 1
    warnings = json.loads(capsys.readouterr().out)["diagnostics"]
    d = next(d for d in warnings if d["rule_id"] == "ART001")
    assert p.read_text()[d["start"] : d["end"]] == "sixths sprang"
    monkeypatch.setenv("AIRLINT_CACHE", str(tmp_path / "empty-cache"))
    assert cli.main(["check", str(p), "--lang", "en", "--backend", "tts"]) == 2
    assert "airlint models download kokoro-en-v1" in capsys.readouterr().err
    with pytest.raises(airlint.ConfigError, match="ARPAbet"):
        english_config(pronunciations={"bad": "not a phone"})


def test_cli_reports_actual_syntax_backend(tmp_path, monkeypatch, capsys):
    from airlint.lang.en import syntax

    monkeypatch.setattr(syntax, "_parser", lambda: None)
    path = tmp_path / "note.md"
    path.write_text("The gate is open.")
    assert cli.main(["check", str(path), "--lang", "en", "--format", "json"]) == 0
    assert (
        json.loads(capsys.readouterr().out)["texts"][0]["summary"]["syntax_backend"]
        == "english-rules"
    )
    assert cli.main(["check", str(path), "--lang", "en", "--explain"]) == 0
    assert "airlint models download spacy-en-core-web-sm" in capsys.readouterr().out
    assert (
        airlint.analyze_text(
            "The gate is open.", config=english_config(syntax={"enabled": False})
        ).summary["syntax_backend"]
        == "disabled"
    )


@pytest.mark.parametrize("kind", ["rst", "markdown", "text"])
@pytest.mark.parametrize("prefix", ["", "fallback|default:"])
def test_django_lookups_keep_spoken_names_and_only_the_real_full_stop(kind, prefix):
    text = (
        "The current site and application are available as *{{ request.resolver_match.site }}* "
        "and *{{ request.resolver_match.app }}* in the template context."
    )
    text = text.replace("{{ request.", "{{ " + prefix + "request.")
    result = lint(make_source("guide", text, kind), english_config(duration_backend="rules"))
    stops = [
        (item.start, item.end)
        for sentence in result.analysis.text.sentences
        for item in sentence.items
        if isinstance(item, Pause) and item.kind == PauseKind.FULL_STOP
    ]
    assert stops == [(len(text) - 1, len(text))]
    assert "RHY003" not in {diagnostic.rule_id for diagnostic in result.diagnostics}
    for name in ("site", "app"):
        start = text.index("." + name) + 1
        assert any(
            (token.start, token.end, token.text) == (start, start + len(name), name)
            for token in result.analysis.text.tokens
        )


def test_genuine_staccato_after_django_variable_still_fires():
    text = "Open {{ page.title }}. We check the gate. " + "We check the gate. " * 5
    assert fired(text, "RHY003", config=english_config(duration_backend="rules"))
