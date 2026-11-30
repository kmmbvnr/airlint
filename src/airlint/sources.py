"""Reading input texts.

A :class:`SourceText` keeps the original text (offsets and line/column refer to it) and a
``lint_text`` of the same length where non-prose regions are blanked out. In Markdown, code
blocks, code spans, HTML comments and YAML front matter are replaced by spaces, line breaks
kept, so every offset in ``lint_text`` is valid in ``text`` too.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from markdown_it import MarkdownIt
from mdit_py_plugins.front_matter import front_matter_plugin

STDIN = "-"
STDIN_NAME = "<stdin>"
SUPPORTED_SUFFIXES = {".txt": "text", ".md": "markdown", ".markdown": "markdown"}

_SKIPPED_MARKDOWN_TOKENS = {"fence", "code_block", "front_matter"}


class SourceError(Exception):
    """An input cannot be read."""


@dataclass(frozen=True, slots=True)
class SourceText:
    path: str
    text: str
    lint_text: str
    kind: str  # "text" | "markdown"


# Inline spans to blank inside paragraphs and headings: an HTML comment, or a code span
# (a run of N backticks closed by exactly N backticks, CommonMark 6.1). The alternation
# makes the leftmost construct win, as in CommonMark. A backslash-escaped backtick does
# not open a span.
_INLINE_SKIP = re.compile(
    r"<!--.*?-->"
    r"|(?<![`\\])(?P<ticks>`+)(?!`).+?(?<!`)(?P=ticks)(?!`)",
    re.DOTALL,
)
# Same line breaks as markdown-it (it normalises \r\n and \r to \n before parsing).
_LINE_START = re.compile(r"\r\n|\r|\n")


def _blank(chars: list[str], start: int, end: int) -> None:
    for i in range(start, end):
        if chars[i] not in "\r\n":
            chars[i] = " "


def mask_markdown(text: str) -> str:
    """Blank out non-prose Markdown, keeping length and line breaks.

    Whole lines: fenced and indented code blocks, YAML front matter, HTML comment blocks.
    Inline: code spans and HTML comments inside paragraphs and headings.
    """
    md = MarkdownIt("commonmark").use(front_matter_plugin)
    starts = [0] + [m.end() for m in _LINE_START.finditer(text)] + [len(text)]

    def line_span(first: int, last: int) -> tuple[int, int]:
        return starts[min(first, len(starts) - 1)], starts[min(last, len(starts) - 1)]

    chars = list(text)
    for token in md.parse(text):
        if not token.map:
            continue
        start, end = line_span(*token.map)
        if token.type in _SKIPPED_MARKDOWN_TOKENS or (
            token.type == "html_block" and token.content.lstrip().startswith("<!--")
        ):
            _blank(chars, start, end)
        elif token.type == "inline":
            for m in _INLINE_SKIP.finditer(text, start, end):
                _blank(chars, m.start(), m.end())
    return "".join(chars)


def _decode(data: bytes, name: str) -> str:
    try:
        # utf-8-sig drops a BOM so column 1 is the first visible character.
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SourceError(f"{name}: not valid UTF-8 ({exc.reason} at byte {exc.start})") from exc


def make_source(path: str, text: str, kind: str) -> SourceText:
    lint_text = mask_markdown(text) if kind == "markdown" else text
    return SourceText(path=path, text=text, lint_text=lint_text, kind=kind)


def read_source(path: str) -> SourceText:
    """Read one file, or stdin for ``-``. Line endings are kept as they are in the input."""
    if path == STDIN:
        return make_source(STDIN_NAME, _decode(sys.stdin.buffer.read(), STDIN_NAME), "text")
    p = Path(path)
    kind = SUPPORTED_SUFFIXES.get(p.suffix.lower())
    if kind is None:
        raise SourceError(f"{path}: unsupported file type (expected .txt or .md)")
    try:
        data = p.read_bytes()
    except OSError as exc:
        raise SourceError(f"{path}: {exc.strerror}") from exc
    return make_source(path, _decode(data, path), kind)


# Directories never searched when a PATH is a directory (they hold tooling, not prose).
# Any directory whose name starts with "." (.git, .venv, .pytest_cache, ...) is skipped too.
SKIPPED_DIRS = frozenset({"node_modules", "__pycache__", "venv"})


def _skip_dir(name: str) -> bool:
    return name.startswith(".") or name in SKIPPED_DIRS


def expand_paths(paths: list[str]) -> list[str]:
    """Expand directories into the supported files they contain, sorted.

    Inside a directory, dot-directories and :data:`SKIPPED_DIRS` are not entered. A path
    given explicitly is always used, even if it is or sits in such a directory.
    """
    result: list[str] = []
    for path in paths:
        if path != STDIN and Path(path).is_dir():
            found: list[str] = []
            for root, dirs, files in os.walk(path):
                dirs[:] = [d for d in dirs if not _skip_dir(d)]
                found.extend(
                    os.path.join(root, f)
                    for f in files
                    if Path(f).suffix.lower() in SUPPORTED_SUFFIXES
                )
            result.extend(sorted(found))
        else:
            result.append(path)
    return result
