"""Markdown structure as pauses (#16): block markers masked, block ends become breaks."""

import io
from pathlib import Path

import pytest
import yaml

from airlint import cli
from airlint.config import load_config
from airlint.linter import lint
from airlint.phonetics import Pause, PauseKind
from airlint.rules import REGISTRY
from airlint.sources import make_source, markdown_layout

GOLDEN = Path(__file__).parent / "golden" / "cases"


def config(**overrides):
    return load_config(known_rules=set(REGISTRY), overrides={"lang": "ru", **overrides})


def md(text):
    return lint(make_source("doc.md", text, "markdown"), config())


def pauses_after(result, words):
    """Pause kinds right after the sentence that ends with ``words``."""
    for s in result.analysis.text.sentences:
        text = result.analysis.text.text[s.start : s.end]
        if text.rstrip(" .").endswith(words):
            return [i.kind for i in s.items if isinstance(i, Pause)]
    raise AssertionError(f"no sentence ends with {words!r}")


# --- acceptance -----------------------------------------------------------------------------


def test_heading_without_full_stop_resets_the_breath_even_without_blank_line():
    r = md("# Как мы переехали в другой город\nМы собрали вещи за два дня и уехали рано утром.\n")
    assert pauses_after(r, "в другой город") == [PauseKind.PARAGRAPH]
    first, second = r.analysis.breath_groups[:2]
    assert r.analysis.text.text[first.start : first.end].rstrip().endswith("город")
    assert first.reset == "paragraph"
    assert second.air_at_start == pytest.approx(1.0)


@pytest.mark.parametrize("prefix", ["", "# "])
def test_golden_paragraph_without_full_stop_as_markdown(prefix):
    case = yaml.safe_load((GOLDEN / "air001-paragraph-without-full-stop.yaml").read_text())
    r = md(prefix + case["text"])
    assert not [d for d in r.diagnostics if d.rule_id == "AIR001"]
    assert PauseKind.PARAGRAPH in pauses_after(r, "в другой город")


def test_lint_text_has_no_block_markers_and_keeps_offsets():
    text = (
        "# Заголовок\n\n- первый пункт\n* второй пункт\n1. третий\n\n> цитата\n\n"
        "Подзаголовок\n------------\n\n***\n\n| Город | Река |\n|---|---|\n| Москва | Ока |\n"
    )
    lint_text = markdown_layout(text).lint_text
    assert len(lint_text) == len(text)
    for line in lint_text.splitlines():
        assert not line.lstrip().startswith(("#", "-", "*", "1.", ">", "|")), line
    assert "|" not in lint_text and "---" not in lint_text
    for word in ("Заголовок", "первый пункт", "третий", "цитата", "Подзаголовок", "Москва"):
        assert lint_text.index(word) == text.index(word)


def test_boundary_kinds():
    text = "# Заголовок\n\n- пункт\n\n> цитата\n\nАбзац.\n\n| А | Б |\n|---|---|\n"
    kinds = {text[: b.offset].split()[-1]: b.kind for b in markdown_layout(text).boundaries}
    assert kinds == {
        "Заголовок": "heading",
        "пункт": "list_item",
        "цитата": "blockquote",
        "Абзац.": "paragraph",
        "А": "table_cell",
        "Б": "table_cell",
    }


def test_list_spans_end_with_full_stop_and_are_separate_sentences():
    r = md("Купить:\n\n- хлеб и молоко\n- свежие овощи\n- сыр\n")
    assert pauses_after(r, "хлеб и молоко") == [PauseKind.FULL_STOP]
    assert pauses_after(r, "свежие овощи") == [PauseKind.FULL_STOP]


def test_list_item_with_own_full_stop_gets_no_second_one():
    r = md("- Первый пункт.\n- Второй пункт.\n")
    assert pauses_after(r, "Первый пункт") == [PauseKind.FULL_STOP]


def test_table_cells_are_separate_sentences():
    r = md("| Город | Река |\n|---|---|\n| Москва | Ока |\n")
    words = [[t.text for t in s.tokens] for s in r.analysis.text.sentences]
    assert words == [["Город"], ["Река"], ["Москва"], ["Ока"]]


def test_plain_text_input_is_unchanged():
    text = "# Не заголовок\n- не список\n"
    src = make_source("doc.txt", text, "text")
    assert src.lint_text == text and src.boundaries == ()


def test_list_spans_switch_rhythm_rules_to_list_mode():
    items = "\n".join(f"- Пункт номер {n}." for n in ("один", "два", "три", "четыре", "пять"))
    as_list = md(items + "\n")
    plain = lint(make_source("doc.txt", items.replace("- ", "") + "\n", "text"), config())
    rhy = {"RHY001", "RHY002", "RHY003"}
    assert {d.rule_id for d in plain.diagnostics} & rhy  # a telegraph run as plain prose
    assert not {d.rule_id for d in as_list.diagnostics} & rhy


# --- CLI ------------------------------------------------------------------------------------


def test_stdin_format_md_masks_code(monkeypatch, capsys):
    text = "# Заголовок\n\n```\nшшшш кода\n```\n\n- пункт\n"
    for fmt, masked in (("md", True), ("text", False)):
        monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(text.encode())))
        args = ["check", "--lang", "ru", "-", "--stdin-format", fmt, "--explain"]
        assert cli.main(args) in (0, 1)
        out = capsys.readouterr().out
        assert ("шшшш" in out) is not masked


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_short_plain_lines_end_an_utterance(newline):
    text = f"Дмитрий Колесов{newline}руководитель проекта"
    result = lint(make_source("signature.txt", text, "text"), config())
    first, second = result.analysis.text.sentences
    assert first.items[-1].kind is PauseKind.FULL_STOP
    assert text[second.start : second.end] == "руководитель проекта"


def test_long_wrapped_line_keeps_sentence_with_a_pause():
    text = "Мы доставим все документы в течение недели\nпо указанному адресу."
    result = lint(make_source("letter.txt", text, "text"), config())
    (sentence,) = result.analysis.text.sentences
    assert [p.kind for p in sentence.items if isinstance(p, Pause)] == [
        PauseKind.COMMA,
        PauseKind.FULL_STOP,
    ]


def test_bold_faq_and_masked_code_end_sentences():
    text = "**Как восстановить копию?**\nВведите команду — `bakup restore`. По умолчанию готово."
    sentences = list(md(text).analysis.text.sentences)
    assert [s.tokens[0].norm for s in sentences] == ["как", "введите", "по"]
    assert sentences[0].items[-1].kind is PauseKind.QUESTION
    assert sentences[1].items[-1].kind is PauseKind.FULL_STOP


def test_plain_heading_before_blank_line_resets_air():
    text = "CRM, которая работает на вас\n\nБольше продаж."
    r = lint(make_source("landing.txt", text, "text"), config())
    first, second = r.analysis.text.sentences
    assert first.items[-1].kind is PauseKind.PARAGRAPH
    assert second.tokens[0].norm == "больше"
    assert r.analysis.breath_groups[1].air_at_start == pytest.approx(1.0)
