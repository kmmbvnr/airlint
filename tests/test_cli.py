import json
from pathlib import Path

import pytest

from airlint import cli
from airlint.diagnostics import Severity
from airlint.rules import REGISTRY, Rule

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def fake_rule(monkeypatch):
    """Temporarily give AIR001 a check that flags every «шш»."""

    def check(ctx):
        start = ctx.text.find("шш")
        if start >= 0:
            yield ctx.diagnostic(start, start + 2, "test finding", {"n": 1})

    rule = Rule("AIR001", "breath-overflow", Severity.WARNING, "test", check)
    monkeypatch.setitem(REGISTRY, "AIR001", rule)


def run(capsys, *argv):
    code = cli.main(["check", *argv])
    out, err = capsys.readouterr()
    return code, out, err


def test_readme_json_is_valid(capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    code, out, _ = run(capsys, "README.md", "--format", "json")
    assert code in (0, 1)
    data = json.loads(out)
    (text,) = data["texts"]
    assert text["path"] == "README.md"
    keys = {"breath_groups", "speech_seconds", "pause_seconds", "duty_cycle"}
    assert keys <= set(text["summary"])


def test_clean_russian_text_exits_0(capsys, tmp_path):
    p = tmp_path / "a.txt"
    p.write_text("Он вошёл в комнату. На улице начинался дождь.", encoding="utf-8")
    assert run(capsys, "--lang", "ru", str(p))[0] == 0


def test_findings_exit_1_text_format(capsys, tmp_path, fake_rule):
    p = tmp_path / "a.txt"
    p.write_text("Первая строка.\nКашшш.\n", encoding="utf-8")
    code, out, _ = run(capsys, "--lang", "ru", str(p))
    assert code == 1
    assert out == f"{p}:2:3: AIR001 test finding\n"


def test_findings_json(capsys, tmp_path, fake_rule):
    p = tmp_path / "a.txt"
    p.write_text("шш", encoding="utf-8")
    code, out, _ = run(capsys, "--lang", "ru", str(p), "--format", "json")
    assert code == 1
    (diag,) = json.loads(out)["diagnostics"]
    assert diag == {
        "rule_id": "AIR001",
        "severity": "warning",
        "message": "test finding",
        "path": str(p),
        "start": 0,
        "end": 2,
        "line": 1,
        "column": 1,
        "end_line": 1,
        "end_column": 3,
        "metrics": {"n": 1},
    }


def test_markdown_code_block_is_not_linted(capsys, tmp_path, fake_rule):
    p = tmp_path / "a.md"
    p.write_text("```\nшш\n```\nТекст.\n", encoding="utf-8")
    assert run(capsys, "--lang", "ru", str(p))[0] == 0


def test_disabled_rule_and_severity_override(capsys, tmp_path, fake_rule):
    p = tmp_path / "a.txt"
    p.write_text("шш", encoding="utf-8")
    off = tmp_path / "off.yaml"
    off.write_text("rules: {AIR001: {enabled: false}}\n")
    assert run(capsys, "--lang", "ru", str(p), "--config", str(off))[0] == 0
    err = tmp_path / "err.yaml"
    err.write_text("rules: {AIR001: {severity: error}}\n")
    _, out, _ = run(capsys, "--lang", "ru", str(p), "--config", str(err), "--format", "json")
    assert json.loads(out)["diagnostics"][0]["severity"] == "error"


def test_stdin(capsys, monkeypatch, fake_rule):
    import io
    import sys

    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO("ашш".encode())))
    code, out, _ = run(capsys, "--lang", "ru", "-")
    assert (code, out) == (1, "<stdin>:1:2: AIR001 test finding\n")


def test_missing_file_exit_2_but_other_files_reported(capsys, tmp_path, fake_rule):
    p = tmp_path / "a.txt"
    p.write_text("шш", encoding="utf-8")
    code, out, err = run(capsys, "--lang", "ru", str(tmp_path / "missing.txt"), str(p))
    assert code == 2
    assert "missing.txt" in err
    assert "AIR001" in out


@pytest.mark.parametrize(
    "argv",
    [
        ["--lang", "en", "x.txt"],
        ["--mode", "poetry", "x.txt"],
        ["--format", "xml", "x.txt"],
        [],
    ],
)
def test_usage_errors_exit_2(capsys, argv):
    assert run(capsys, *argv)[0] == 2


def test_bad_config_exit_2(capsys, tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("rules: {NOPE: {}}\n")
    code, _, err = run(capsys, "x.txt", "--config", str(cfg))
    assert code == 2 and "NOPE" in err


def test_empty_directory_exit_2(capsys, tmp_path):
    assert run(capsys, str(tmp_path))[0] == 2


def test_long_plain_arrow_item_keeps_its_own_air001(capsys, tmp_path):
    import json

    path = tmp_path / "arrows.txt"
    long_item = "→ " + "собрать подробные сведения о работе лаборатории " * 6
    text = "→ Подготовить отчёт\n" + long_item.rstrip() + "\nКогда всё готово, начинаем."
    path.write_text(text)
    code, output, _ = run(capsys, "--lang", "ru", "--format", "json", str(path))
    assert code == 1
    findings = [d for d in json.loads(output)["diagnostics"] if d["rule_id"] == "AIR001"]
    assert findings
    assert all(
        text.index("собрать") <= d["start"] < d["end"] <= text.index("\nКогда") for d in findings
    )


def test_version(capsys):
    assert cli.main(["--version"]) == 0


def test_breath_map_leaves_silent_fence_outside_group_markup(capsys, tmp_path):
    from html import unescape

    source = tmp_path / "план.md"
    source.write_text("# План встреч\n\n```text\nкод встречи\n```\n\nГотово.\n")
    _, html, _ = run(capsys, "--lang", "ru", str(source), "--no-syntax", "--format", "html")
    passage = unescape(html.split("<p>", 1)[1].split("</p>", 1)[0])
    assert "</span>\n\n```text\nкод встречи\n```\n\n<span " in passage
    assert 'tabindex="0"' in passage


def test_breath_map_formats_keep_original_text_and_report_findings(capsys, tmp_path, fake_rule):
    from html import unescape
    from xml.etree import ElementTree

    source = tmp_path / "пример.md"
    source.write_text("Шаг `<x>&`. Кашшш.", encoding="utf-8")
    other = tmp_path / "другой.txt"
    other.write_text("Он вошёл.", encoding="utf-8")
    code, svg, _ = run(capsys, "--lang", "ru", str(source), str(other), "--format", "svg")
    assert code == 1
    root = ElementTree.fromstring(svg)
    rows = root.findall("{*}g")
    assert len(rows) == 2
    bars = rows[0].findall('{*}g[@class="bar"]')
    assert len(bars) == 2
    for bar in bars:
        rect = bar.find("{*}rect")
        assert float(rect.attrib["width"]) > 0 and float(rect.attrib["height"]) > 0
        assert bar.attrib["tabindex"] == "0"
        assert bar.find("{*}foreignObject/{*}div").text == bar.findtext("{*}title")
    assert "AIR001 test finding" in bars[-1].findtext("{*}title")
    assert rows[0].find("{*}path") is not None

    code, html, _ = run(capsys, "--lang", "ru", str(source), "--format", "html")
    assert code == 1
    assert "&lt;x&gt;&amp;" in html
    assert "<x>" not in html
    assert "<u " in html and "AIR001 test finding" in html
    assert "air 100% →" in unescape(html)
    assert 'src="http' not in html


@pytest.mark.parametrize("extension", ["txt", "md"])
@pytest.mark.parametrize("opening", ["В одном из экспериментов 20%-й", "В исследовании 10–20%-й"])
def test_air001_keeps_percentage_adjective_intact(capsys, tmp_path, extension, opening):
    text = (
        opening + " раствор кислоты применяли ежедневно в течение нескольких недель под "
        "наблюдением специалиста для определения устойчивости образцов к повторному воздействию."
    )
    path = tmp_path / f"sample.{extension}"
    path.write_text(text)
    code, output, _ = run(capsys, "--lang", "ru", "--backend", "rules", str(path))
    assert code == 1
    assert f"{path}:1:{text.index('применяли') + 1}: AIR001" in output
    assert "Rewrite the passage before «воздействию»" in output
    assert f"line 1, column {text.index('воздействию') + 1}" in output


@pytest.mark.parametrize("stdin", [False, True])
def test_plain_url_cli_has_no_spoken_text(tmp_path, monkeypatch, capsys, stdin):
    import io
    import sys

    text = "https://example.org/" + "documentation/installation/" * 8 + "index"
    path = tmp_path / "reference.txt"
    path.write_text(text)
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(text.encode())))
    code, output, _ = run(capsys, "--format", "json", "-" if stdin else str(path))
    assert code == 0
    result = json.loads(output)
    assert result["diagnostics"] == []
    assert result["texts"][0]["summary"]["speech_seconds"] == 0
