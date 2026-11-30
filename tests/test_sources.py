import io
import sys

import pytest

from airlint.sources import SourceError, expand_paths, mask_markdown, read_source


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
    assert mask_markdown(text) == text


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
    p = tmp_path / "a.rst"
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
