"""Reading input texts.

A :class:`SourceText` keeps the original text (offsets and line/column refer to it) and a
``lint_text`` of the same length where non-prose regions are blanked out. Markdown code
blocks and YAML front matter are replaced by spaces, line breaks kept, so every offset in
``lint_text`` is valid in ``text`` too.
"""

from __future__ import annotations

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


def mask_markdown(text: str) -> str:
    """Blank out code blocks and front matter, keeping length and line breaks."""
    md = MarkdownIt("commonmark").use(front_matter_plugin)
    lines = text.splitlines(keepends=True)
    skipped: set[int] = set()
    for token in md.parse(text):
        if token.type in _SKIPPED_MARKDOWN_TOKENS and token.map:
            skipped.update(range(*token.map))
    for i in skipped:
        if i < len(lines):
            line = lines[i]
            body = line.rstrip("\r\n")
            lines[i] = " " * len(body) + line[len(body) :]
    return "".join(lines)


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


def expand_paths(paths: list[str]) -> list[str]:
    """Expand directories into the supported files they contain, sorted."""
    result: list[str] = []
    for path in paths:
        p = Path(path)
        if path != STDIN and p.is_dir():
            found = sorted(
                str(f)
                for f in p.rglob("*")
                if f.is_file() and f.suffix.lower() in SUPPORTED_SUFFIXES
            )
            result.extend(found)
        else:
            result.append(path)
    return result
