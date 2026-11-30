import pytest

from airlint.diagnostics import LineIndex
from airlint.sources import make_source


def test_ascii():
    idx = LineIndex("ab\ncd")
    assert idx.position(0) == (1, 1)
    assert idx.position(2) == (1, 3)  # the newline itself
    assert idx.position(3) == (2, 1)
    assert idx.position(5) == (2, 3)  # end of text


def test_cyrillic_counts_code_points_not_bytes():
    text = "Он вошёл.\nВстреч с шестью"
    idx = LineIndex(text)
    off = text.index("шестью")
    assert idx.position(off) == (2, 10)
    assert idx.position(text.index("вошёл")) == (1, 4)


def test_combining_accent_is_its_own_code_point():
    text = "заме́тка да"  # stress mark as a combining character
    assert LineIndex(text).position(text.index("да")) == (1, 10)


def test_crlf_and_lone_cr():
    text = "один\r\nдва\rтри\n"
    idx = LineIndex(text)
    assert idx.position(text.index("два")) == (2, 1)
    assert idx.position(text.index("три")) == (3, 1)
    assert idx.position(len(text)) == (4, 1)


def test_empty_text():
    assert LineIndex("").position(0) == (1, 1)


@pytest.mark.parametrize("offset", [-1, 4])
def test_out_of_range(offset):
    with pytest.raises(ValueError):
        LineIndex("abc").position(offset)


def test_markdown_offsets_match_original():
    text = "---\ntitle: Пример\n---\n# Заголовок\n\n```python\nprint('код')\n```\n\nТекст здесь.\n"
    src = make_source("a.md", text, "markdown")
    assert len(src.lint_text) == len(text)
    off = src.lint_text.index("Текст")
    assert text[off:].startswith("Текст")
    assert LineIndex(text).position(off) == (10, 1)
