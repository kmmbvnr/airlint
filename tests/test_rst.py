import io
import json
import sys

import pytest

from airlint import cli
from airlint.sources import expand_paths, make_source

SAMPLE = """.. _target:

Read this
=========

.. meta::
   :description: hidden metadata

.. autoclass:: private.Symbol
   :members:

.. py:data:: private.SIGNATURE
   :type: str

   Human description.

.. note::
   :class: hidden_option

   Read the :doc:`visible words </hidden/path>` and `caption <https://example.org>`_.
   Skip :py:class:`private.Symbol` and ``literal_code``.

.. list-table:: Public caption
   :header-rows: 1

   * - First cell
     - Next cell

.. seealso:: Related material

1. First item
2. Second item

Example::

   ignored_literal()

.. code-block:: python

   ignored_code()

.. raw:: html

   <p>hidden</p>

.. include:: private.rst

.. toctree::

   hidden/path

.. hidden comment
   ignored too

Résumé after the blocks.
"""


def test_source_positions_and_reading_blocks():
    text = SAMPLE.replace("\n", "\r\n")
    source = make_source("<rst>", text, "rst")
    masked = source.lint_text
    assert len(masked) == len(text)
    assert all(masked[i] == c for i, c in enumerate(text) if c in "\r\n")
    assert (
        masked.split()
        == (
            "Read this Human description. Read the visible words and caption . Skip and . "
            "Public caption First cell "
            "Next cell Related material First item Second item Example: Résumé after the blocks."
        ).split()
    )
    for visible in ("Read this", "visible words", "caption", "First cell", "Résumé"):
        start = text.index(visible)
        assert masked[start : start + len(visible)] == visible
    assert [(masked[start:end].strip(), end) for start, end in source.list_spans] == [
        (s, text.index(s) + len(s))
        for s in ("Read this", "First cell", "Next cell", "First item", "Second item")
    ]


@pytest.mark.parametrize("lang", ["en", "ru"])
@pytest.mark.parametrize("fmt", ["json", "text"])
def test_cli_rst_stdin_directory_equivalence(tmp_path, capsys, monkeypatch, lang, fmt):
    nested = tmp_path / "sub"
    nested.mkdir()
    path = nested / "guide.RST"
    path.write_bytes(SAMPLE.replace("\n", "\r\n").encode())
    for directory in ["_build", "html/_sources"]:
        generated = tmp_path / directory / "guide.rst.txt"
        generated.parent.mkdir(parents=True)
        generated.write_bytes(path.read_bytes())
        assert expand_paths([str(generated)]) == [str(generated)]
    assert expand_paths([str(tmp_path)]) == [str(path)]
    args = ["check", "--backend", "rules", "--format", fmt, "--lang", lang]
    file_code = cli.main([*args, str(tmp_path)])
    stdout = capsys.readouterr().out
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(path.read_bytes())))
    assert cli.main([*args, "--stdin-format", "rst", "-"]) == file_code
    pipe = capsys.readouterr().out
    assert pipe == stdout.replace(str(path), "<stdin>")
    if fmt == "json":
        assert len(json.loads(pipe)["texts"]) == 1


def test_wrapped_roles_links_literals_and_standalone_path():
    text = (
        "Open `$BASE_DIR/templates/readme.html` and follow :doc:`the first\r\n"
        "caption <dest>`. Use ``some\r\ncode`` or `two\r\nwords <https://example.org>`_."
    )
    masked = make_source("x.rst", text, "rst").lint_text
    assert masked.split() == "Open and follow the first caption . Use or two words .".split()
    for caption in ("caption", "words"):
        assert masked.index(caption) == text.index(caption)
