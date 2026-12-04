import io
import sys

import pytest

from airlint.sources import SourceError, expand_paths, make_source, mask_markdown, read_source


def test_fenced_code_and_front_matter_are_blanked():
    text = "---\nk: v\n---\nПроза.\n\n~~~\nкод\n~~~\nЕщё проза.\n"
    masked = mask_markdown(text)
    assert len(masked) == len(text)
    assert masked.count("\n") == text.count("\n")
    assert "k: v" not in masked
    assert "код" not in masked
    assert "Проза." in masked and "Ещё проза." in masked


def test_indented_code_block_blanked_but_list_continuation_kept():
    text = "Абзац.\n\n    indented_code()\n\n- пункт\n\n    продолжение пункта\n"
    masked = mask_markdown(text)
    assert "indented_code" not in masked
    assert "продолжение пункта" in masked


def test_crlf_preserved_in_masked_lines():
    text = "```\r\nx = 1\r\n```\r\nТекст\r\n"
    masked = mask_markdown(text)
    assert masked == "   \r\n     \r\n   \r\nТекст\r\n"


def test_dash_line_not_at_start_is_not_front_matter():
    text = "Текст\n---\nещё\n"
    # Not front matter: the prose stays. The "---" is a setext underline, blanked as a marker (#16).
    assert mask_markdown(text) == "Текст\n   \nещё\n"


def test_read_txt_keeps_line_endings_and_strips_bom(tmp_path):
    p = tmp_path / "a.txt"
    p.write_bytes("﻿Привет\r\nмир".encode())
    src = read_source(str(p))
    assert src.text == "Привет\r\nмир"
    assert src.kind == "text"
    assert src.lint_text == src.text


def test_read_md_is_masked(tmp_path):
    p = tmp_path / "a.md"
    p.write_text("```\nкод\n```\nТекст\n", encoding="utf-8")
    src = read_source(str(p))
    assert src.kind == "markdown"
    assert "код" in src.text and "код" not in src.lint_text


def test_unsupported_extension(tmp_path):
    p = tmp_path / "a.bin"
    p.write_text("x")
    with pytest.raises(SourceError, match="unsupported file type"):
        read_source(str(p))


def test_missing_file(tmp_path):
    with pytest.raises(SourceError):
        read_source(str(tmp_path / "nope.txt"))


def test_invalid_utf8(tmp_path):
    p = tmp_path / "a.txt"
    p.write_bytes(b"\xff\xfe\xfa")
    with pytest.raises(SourceError, match="not valid UTF-8"):
        read_source(str(p))


def test_stdin(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO("Текст".encode())))
    src = read_source("-")
    assert src.path == "<stdin>"
    assert src.text == "Текст"


def test_expand_paths(tmp_path):
    (tmp_path / "b.md").write_text("x")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.txt").write_text("x")
    (tmp_path / "skip.py").write_text("x")
    found = expand_paths([str(tmp_path), "-"])
    assert found == [str(tmp_path / "b.md"), str(tmp_path / "sub" / "a.txt"), "-"]


def test_inline_code_and_html_comment_blanked():
    text = "Текст `код` и <!-- комментарий -->."
    assert mask_markdown(text) == "Текст       и                     ."


def test_double_backtick_code_span_with_inner_backtick():
    assert mask_markdown("a ``x ` y`` b") == "a           b"


def test_escaped_or_unmatched_backticks_are_prose():
    for text in ["esc \\`не код\\` да", "один ` апостроф\n\nвторой ` абзац"]:
        assert mask_markdown(text) == text


def test_code_span_across_lines_in_one_paragraph():
    text = "Начало `кода\nи конец` тут.\n"
    assert mask_markdown(text) == "Начало      \n         тут.\n"


def test_inline_code_in_heading_and_list():
    text = "# Заголовок `x`\n\n- пункт `y` текст\n"
    assert mask_markdown(text) == "  Заголовок    \n\n  пункт     текст\n"


def test_html_comments_and_tags_blanked_visible_prose_kept():
    text = "<!-- блок\nкомментария -->\n\n<div>проза</div>\n"
    assert mask_markdown(text) == "         \n               \n\n     проза      \n"


def test_form_feed_does_not_shift_lines():
    text = "Абзац\x0cс разрывом.\n\n```\nкод\n```\nКонец.\n"
    masked = mask_markdown(text)
    assert "код" not in masked
    assert masked.startswith("Абзац\x0cс разрывом.") and masked.endswith("Конец.\n")


def test_expand_paths_skips_tooling_dirs(tmp_path):
    (tmp_path / "text.md").write_text("x")
    for d in [".venv/lib", ".git", ".pytest_cache", "node_modules/pkg", "__pycache__", "venv"]:
        (tmp_path / d).mkdir(parents=True)
        (tmp_path / d / "LICENSE.txt").write_text("x")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.txt").write_text("x")
    assert expand_paths([str(tmp_path)]) == [
        str(tmp_path / "docs" / "a.txt"),
        str(tmp_path / "text.md"),
    ]


def test_explicit_hidden_dir_is_still_searched(tmp_path):
    hidden = tmp_path / ".notes"
    hidden.mkdir()
    (hidden / "a.md").write_text("x")
    assert expand_paths([str(hidden)]) == [str(hidden / "a.md")]


def test_link_destinations_nested_images_and_reference_definitions_are_silent():
    text = (
        'См. [кнопку](https://example.org/a(b) "название") и [![схему](a.png)](b).\r\n'
        '\r\n[сайт][метка].\r\n\r\n[метка]: <ссылка> "ещё текст"\r\n'
    )
    masked = mask_markdown(text)
    assert masked.split() == ["См.", "кнопку", "и", "схему", ".", "сайт", "."]
    assert len(text) == len(masked)
    assert masked.index("схему") == text.index("схему")
    assert masked.splitlines(keepends=True)[0].endswith("\r\n")


def test_html_attributes_and_footnotes_preserve_offsets_and_prose():
    text = '<div class="x>y">Видно слово.</div>\n\nТезис[^note].\n\n[^note]: <b>Примечание.</b>\n'
    masked = mask_markdown(text)
    assert masked.split() == ["Видно", "слово.", "Тезис", ".", "Примечание."]
    assert masked.index("Примечание") == text.index("Примечание")
    assert mask_markdown("Результат: 2 < 3 и 4 > 2.") == "Результат: 2 < 3 и 4 > 2."


@pytest.mark.parametrize(
    ("prefix", "address", "suffix"),
    [
        ("См. (", "https://example.org/a_(b(c))?x=1&y=2#ref", "). Далее."),
        ("«", "HTTP://example.org:8080/docs", "»!\r\nДалее."),
        ("Email editor@example.org; ", "https://[::1]/read", ", then write."),
        ("See '", "https://example.org/O'Reilly", "'."),
    ],
)
def test_txt_url_keeps_original_coordinates_and_delimiters(prefix, address, suffix):
    text = prefix + address + suffix
    source = make_source("input.txt", text, "text")
    assert source.text == text
    assert source.lint_text == prefix + " " * len(address) + suffix


def test_markdown_bibliography_only_silences_confirmed_markers_and_entries():
    lines = [
        "The results [1] support this. The other value [9] matters.",
        "",
        "---",
        "",
        "[1] Rowan et al., *Timing in speech*, 2024. https://example.org/1",
        "",
        "1. Keep this instruction.",
        "",
        "[2] Open the archive at https://example.org/data",
        "",
        "Notes: see ./research_notes.md",
        "",
        "Notes: see the revised instructions.",
        "",
        "Read [the original report](https://example.org/report).",
    ]
    text = "\r\n".join(lines)
    masked = mask_markdown(text)
    assert (
        masked.split()
        == (
            "The results support this. The other value [9] matters. Keep this instruction. "
            "[2] Open the archive at Notes: see the revised instructions. "
            "Read the original report ."
        ).split()
    )
    for word in ["support", "Keep", "Open", "revised", "original"]:
        assert masked.index(word) == text.index(word)
    assert len(masked) == len(text)
    assert masked.count("\r\n") == len(lines) - 1


def test_markdown_address_captions_autolinks_and_adjacent_prose():
    text = (
        "By [The Editor](https://example.org), subscribe: [news.example.org][site].\n"
        "Compare <https://example.org/one> and (https://example.org/a_(b)). Next.\n"
        "\n[site]: https://news.example.org\n"
    )
    masked = mask_markdown(text)
    assert masked.split() == "By The Editor , subscribe: . Compare and ( ). Next.".split()
    assert masked.index("Next") == text.index("Next")


def test_markdown_dotted_captions_are_spoken_unless_they_repeat_the_web_host():
    text = (
        "Read [README.md](./README.md) and [settings.py](./src/settings.py).\n"
        "Use [ASP.NET][docs] and [other.org](https://example.org), then "
        "visit [EXAMPLE.org](https://example.org:443/news) or [example.org][news].\n"
        "\n[docs]: https://learn.example.org/dotnet\n[news]: http://example.org/archive\n"
    )
    masked = mask_markdown(text)
    assert (
        masked.split()
        == ("Read README.md and settings.py . Use ASP.NET and other.org , then visit or .").split()
    )
    for label in ("README.md", "settings.py", "ASP.NET", "other.org"):
        assert masked.index(label) == text.index(label)


@pytest.mark.parametrize("kind", ["text", "markdown"])
@pytest.mark.parametrize(
    "identifier",
    [
        "10.1159/000316976",
        "dOi:10.1016/j.cognition.2006.05.010",
        "DOI 10.1002/(SICI)1234-5678(1999)1:2<3::AID-X>3.0.CO;2-A",
        "doi.org/10.12345.67/a_(b)",
        "HTTPS://DX.DOI.ORG/10.1234/A.B",
    ],
)
def test_doi_preserves_punctuation_and_offsets(identifier, kind):
    text = f"Title ({identifier}).\r\nNext."
    source = make_source("input", text, kind)
    assert source.lint_text == f"Title ({' ' * len(identifier)}).\r\nNext."


def test_citation_titles_keep_labels_and_separate_at_the_middle_dot():
    text = "[First study](a) (DOI 10.1234/x) · [Second study](b)."
    masked = mask_markdown(text)
    assert masked.split() == ["First", "study", "(", ")", ".", "Second", "study", "."]
    assert masked.index("Second") == text.index("Second")
    assert make_source("input", "A · B", "text").lint_text == "A · B"


@pytest.mark.parametrize("kind", ["text", "markdown"])
def test_version_context_preserves_measurements_dates_and_ordinary_numbers(kind):
    text = "Python 3.12, KOKORO V1.0, версия 2.1.0-rc.1. In 2020 release 1.5 kg at 3.12 cm."
    source = make_source("input", text, kind)
    assert source.lint_text == text
    control = "10.123/42, 10.1234/, 10.1159 percent and 01.02.2024."
    assert make_source("input", control, kind).lint_text == control


def test_template_dots_preserve_surrounding_punctuation_and_ignore_unclosed_input():
    text = (
        "Résumé {{ entrée.0.nom|default:'a.b' }}. {{ a.b }}?\r\n"
        "{{ unclosed.path. Keep the next stop.\r\n"
        "This sentence ends here. }} Outside.name. {{ 2.75 }}. {{ total|add:2.75 }}."
    )
    expected = text.replace("entrée.0.nom", "entrée 0 nom").replace("{{ a.b }}", "{{ a b }}")
    assert make_source("sample.txt", text, "text").lint_text == expected


@pytest.mark.parametrize(
    ("expression", "expected"),
    [
        ('_("Use the default.")|default:page.title', '_("Use the default.")|default:page title'),
        ('page.title|default:_("Use the default.")', 'page title|default:_("Use the default.")'),
    ],
)
def test_translated_django_literals_retain_their_punctuation(expression, expected):
    text = "{{ " + expression + " }}."
    assert make_source("sample.txt", text, "text").lint_text == "{{ " + expected + " }}."
