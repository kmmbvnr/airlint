"""Reading input texts.

A :class:`SourceText` keeps the original text (offsets and line/column refer to it) and a
``lint_text`` of the same length where non-prose regions are blanked out. In Markdown, code
blocks, code spans, HTML comments and YAML front matter are replaced by spaces, line breaks
kept, so every offset in ``lint_text`` is valid in ``text`` too.

Markdown structure (#16): block markers (``#``, ``-``, ``1.``, ``>``, table pipes, setext
underlines, thematic breaks) are blanked the same way, and every block that ends gets a
:class:`Boundary` at the end of its text. The pipeline turns boundaries into pauses: a heading,
paragraph or block quote ends with a paragraph break (full reset), a list item or table cell
with a full stop.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from markdown_it import MarkdownIt
from markdown_it.common.html_re import HTML_TAG_RE
from markdown_it.rules_inline import StateInline, autolink, image, link
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.front_matter import front_matter_plugin

STDIN = "-"
STDIN_NAME = "<stdin>"
SUPPORTED_SUFFIXES = {".txt": "text", ".md": "markdown", ".markdown": "markdown", ".rst": "rst"}

_SKIPPED_MARKDOWN_TOKENS = {"fence", "code_block", "front_matter"}

BLOCK_KINDS = ("heading", "paragraph", "list_item", "blockquote", "table_cell", "thematic_break")
# Kinds whose end is a full breath reset; the others (list item, table cell) are a full stop.
PARAGRAPH_KINDS = frozenset({"heading", "paragraph", "blockquote", "thematic_break"})


class SourceError(Exception):
    """An input cannot be read."""


@dataclass(frozen=True, slots=True)
class Boundary:
    """The end of a Markdown block: ``offset`` is just after its last character of text."""

    offset: int
    kind: str  # one of BLOCK_KINDS


@dataclass(frozen=True, slots=True)
class SourceText:
    path: str
    text: str
    lint_text: str
    kind: str  # "text" | "markdown" | "rst"
    boundaries: tuple[Boundary, ...] = ()
    # List items, table rows and headings: read in list mode by the rhythm rules (#16).
    list_spans: tuple[tuple[int, int], ...] = field(default=())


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


_INLINE_MARKER = re.compile(r"\\.|<|!?\[")
_FOOTNOTE = re.compile(r"\[\^([^\]\s]+)\]")


_CITATION = re.compile(r"\[(\d+)\]")
# A numbered bibliography line has publication metadata and ends in a web address.
_BIBLIOGRAPHY = re.compile(
    r"^ {0,3}\[(\d+)\][ \t]+[^\r\n]+?[,.;][ \t]+(?:1[5-9]|20)\d{2}"
    r"[.,;)]?[ \t]+<?https?://[^\s>]+>?[ \t]*\r?$",
    re.MULTILINE | re.IGNORECASE,
)
_DOMAIN = re.compile(r"(?:[\w-]+\.)+[^\W\d_]{2,}\.?", re.IGNORECASE)
_NOTES_POINTER = re.compile(
    r"[*_]{0,2}notes:[ \t]+(?:see[ \t]+)?\.{1,2}/[^\s*]+\.md[*_]{0,2}", re.IGNORECASE
)


def _caption_matches_host(spelling: str, label: str, md: MarkdownIt, env: dict) -> bool:
    """Resolve inline and reference destinations with the same Markdown parser."""
    tokens = []
    md.inline.parse(spelling, md, env, tokens)
    href = tokens[0].attrs.get("href", "")
    try:
        destination = urlsplit(href)
        caption_host = urlsplit(md.normalizeLink("https://" + label)).hostname
        return destination.scheme in {"http", "https"} and destination.hostname == caption_host
    except ValueError:  # A malformed authority has no comparable hostname.
        return False


def _mask_inline(
    text: str,
    chars: list[str],
    start: int,
    end: int,
    md: MarkdownIt,
    env: dict,
    citations: set[str],
):
    """Use markdown-it's link rules on the original spelling, preserving label offsets."""
    for match in _INLINE_SKIP.finditer(text, start, end):
        _blank(chars, match.start(), match.end())
    source = text[start:end]
    state = StateInline(source, md, env, [])
    for match in _INLINE_MARKER.finditer(source):
        pos = match.start()
        marker = match.group()
        if chars[start + pos] == " " or marker.startswith("\\"):
            continue
        if marker == "<":
            state.pos = pos
            if _HTTP_SCHEME.match(source, pos + 1) and autolink(state, silent=True):
                _blank(chars, start + pos, start + state.pos)
                continue
            tag = HTML_TAG_RE.match(source, pos)
            if tag:
                _blank(chars, start + pos, start + tag.end())
            continue
        note = _FOOTNOTE.match(source, pos)
        if note and ":" + note[1] in env.get("footnotes", {}).get("refs", {}):
            _blank(chars, start + pos, start + note.end())
            continue
        bracket = match.end() - 1
        state.pos = pos
        rule = image if marker == "![" else link
        if rule(state, silent=True):
            close = md.helpers.parseLinkLabel(state, bracket, marker == "[")
            label = source[bracket + 1 : close]
            if (
                marker == "["
                and _DOMAIN.fullmatch(label)
                and _caption_matches_host(source[pos : state.pos], label, md, env)
            ):
                _blank(chars, start + bracket + 1, start + close)
            _blank(chars, start + pos, start + bracket + 1)
            _blank(chars, start + close, start + state.pos)
        elif marker == "[":
            citation = _CITATION.match(source, pos)
            if citation and citation[1] in citations:
                _blank(chars, start + pos, start + citation.end())


@dataclass(slots=True)
class SourceLayout:
    lint_text: str
    boundaries: list[Boundary]
    list_spans: list[tuple[int, int]]


_ATX_CLOSE = re.compile(r"[ \t]+#+[ \t]*$")


def mask_markdown(text: str) -> str:
    """Blank out non-prose Markdown, keeping length and line breaks."""
    return markdown_layout(text).lint_text


def markdown_layout(text: str) -> SourceLayout:
    """Blank non-prose Markdown and block markers; collect block boundaries.

    Whole lines: fenced and indented code blocks, YAML front matter, HTML comment blocks,
    thematic breaks, setext underlines and table delimiter rows. Inline: code spans and HTML
    comments. Markers: ATX ``#``, list markers, ``>`` and table pipes.
    """
    md = (
        MarkdownIt("commonmark")
        .use(front_matter_plugin)
        .use(footnote_plugin, move_to_end=False)
        .enable("table")
    )
    starts = [0] + [m.end() for m in _LINE_START.finditer(text)] + [len(text)]

    def line_span(first: int, last: int) -> tuple[int, int]:
        return starts[min(first, len(starts) - 1)], starts[min(last, len(starts) - 1)]

    chars = list(text)

    def first_visible(start: int, end: int) -> int:
        """Offset of the first non-blank character in [start, end), or ``end``."""
        i = start
        while i < end and chars[i] in " \t":
            i += 1
        return i

    def text_end(start: int, end: int) -> int | None:
        """Offset just after the last non-blank character in [start, end)."""
        i = end
        while i > start and chars[i - 1].isspace():
            i -= 1
        return i if i > start else None

    boundaries: list[Boundary] = []
    list_spans: list[tuple[int, int]] = []
    containers: list[str] = []  # list_item / blockquote, innermost last
    leaf = "paragraph"  # the leaf block being read: heading or paragraph
    in_table = False
    env: dict = {}
    tokens = md.parse(text, env)
    # Reference definitions have no inline token: their destinations are never spoken.
    for ref in (*env.get("references", {}).values(), *env.get("duplicate_refs", [])):
        _blank(chars, *line_span(*ref["map"]))
    ranges = {tuple(t.map) for t in tokens if t.map and t.type in ("inline", "html_block")}
    citations: set[str] = set()
    for token in tokens:
        if token.type == "inline" and token.map:
            start, end = line_span(*token.map)
            for entry in _BIBLIOGRAPHY.finditer(text, start, end):
                citations.add(entry[1])
                _blank(chars, entry.start(), entry.end())
            if _NOTES_POINTER.fullmatch(text[start:end].strip()):
                _blank(chars, start, end)
    for lines in sorted(ranges):
        _mask_inline(text, chars, *line_span(*lines), md, env, citations)
    # Mask bare URLs after Markdown links so destinations cannot consume adjacent prose.
    chars = list(mask_identifiers("".join(chars)))
    for token in tokens:
        t = token.type
        if t in ("list_item_close", "blockquote_close"):
            containers.pop()
            continue
        if t in ("table_open", "table_close"):
            in_table = t == "table_open"
        if t in ("heading_open", "paragraph_open"):
            leaf = "heading" if t == "heading_open" else "paragraph"
        if not token.map:
            continue
        start, end = line_span(*token.map)
        if (
            t in _SKIPPED_MARKDOWN_TOKENS
            or t == "hr"
            or (t == "html_block" and token.content.lstrip().startswith("<!--"))
        ):
            _blank(chars, start, end)
        elif t == "footnote_reference_open":
            marker = "[^" + token.meta["label"] + "]:"
            at = text.find(marker, start, starts[token.map[0] + 1])
            if at >= 0:
                _blank(chars, at, at + len(marker))
        elif t == "blockquote_open":
            containers.append("blockquote")
            for line in range(*token.map):
                ls, le = line_span(line, line + 1)
                i = first_visible(ls, le)
                if i < le and chars[i] == ">":
                    chars[i] = " "
        elif t == "list_item_open":
            containers.append("list_item")
            ls, le = line_span(token.map[0], token.map[0] + 1)
            marker = token.info + token.markup  # "-" / "*" / "1." / "2)"
            i = first_visible(ls, le)
            if text.startswith(marker, i):
                _blank(chars, i, i + len(marker))
            item_end = text_end(start, end)
            if item_end is not None:
                list_spans.append((first_visible(ls, le), item_end))
        elif t == "heading_open":
            heading_end = text_end(*line_span(token.map[0], token.map[1]))
            if heading_end is not None:
                list_spans.append((first_visible(start, end), heading_end))
            if token.markup.startswith("#"):
                ls, le = line_span(token.map[0], token.map[0] + 1)
                i = first_visible(ls, le)
                _blank(chars, i, i + len(token.markup))
                body = text[ls:le].rstrip("\r\n")
                m = _ATX_CLOSE.search(body)
                if m:
                    _blank(chars, ls + m.start(), ls + m.end())
            else:  # setext: the underline is the heading's last line
                _blank(chars, *line_span(token.map[1] - 1, token.map[1]))
        elif t == "tr_open":
            ls, le = line_span(*token.map)
            for k in range(ls, le):
                if text[k] == "|" and (k == 0 or text[k - 1] != "\\"):
                    cell_end = text_end(ls, k)
                    if cell_end is not None and not any(
                        b.offset == cell_end for b in boundaries[-1:]
                    ):
                        boundaries.append(Boundary(cell_end, "table_cell"))
                    chars[k] = " "
            row_end = text_end(ls, le)
            if row_end is not None:
                list_spans.append((first_visible(ls, le), row_end))
            if row_end is not None and (not boundaries or boundaries[-1].offset != row_end):
                boundaries.append(Boundary(row_end, "table_cell"))
        elif t == "thead_open":
            # The delimiter row is not a tr; blank it (the line after the header row).
            _blank(chars, *line_span(token.map[1], token.map[1] + 1))
        elif t == "inline":
            # Closing emphasis after terminal punctuation can hide the end from razdel.
            for marker in re.finditer(r"(?<=[.!?…])(?:\*{1,3}|_{1,3})(?=\s|$)", text[start:end]):
                _blank(chars, start + marker.start(), start + marker.end())
            if in_table:  # cells get their boundaries from the row (tr_open)
                continue
            block_end = text_end(start, end)
            if block_end is not None:
                kind = leaf if leaf == "heading" else (containers[-1] if containers else leaf)
                boundaries.append(Boundary(block_end, kind))
    return SourceLayout(
        "".join(chars), sorted(set(boundaries), key=lambda b: b.offset), sorted(list_spans)
    )


def _decode(data: bytes, name: str) -> str:
    try:
        # utf-8-sig drops a BOM so column 1 is the first visible character.
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SourceError(f"{name}: not valid UTF-8 ({exc.reason} at byte {exc.start})") from exc


_HTTP_SCHEME = re.compile(r"(?<!\w)https?://(?=[\w\[])", re.IGNORECASE)
_URL_DELIMITERS = frozenset('<>"«»“”‘’')
_CLOSING = {")": "(", "]": "[", "}": "{"}


# Recognize the registry prefix before scanning the suffix. Ordinary decimal numbers
# have neither the required registrant length nor the slash and nonempty suffix.
_DOI_PREFIX = r"10\.[0-9]{4,9}(?:\.[0-9]+)*/(?=[^\s.,;!?)>])"
_DOI_ANGLE = re.compile(r"<[^<>\s]+>")  # Legacy SICI suffixes can contain angle brackets.
_CITATION_SEPARATOR = re.compile(r"[)\]]?[ \t]+(?P<dot>·)[ \t]+")
_ADDRESS = re.compile(
    rf"(?<!\w)(?:"
    rf"(?P<doi>(?:doi[ \t]*:[ \t]*|doi[ \t]+)?"
    rf"(?:(?:https?://)?(?:dx\.)?doi\.org/)?{_DOI_PREFIX})"
    rf"|https?://(?=[\w\[]))",
    re.IGNORECASE,
)


# A Django variable and its filter arguments can each be lookups or constants.
# Match complete single-line expressions before touching punctuation. Quoted strings
# and numbers have their own spelling, including dots that are not lookup separators.
_TEMPLATE_STRING = r"""(?:"(?:\\[^\r\n]|[^"\\\r\n])*"|'(?:\\[^\r\n]|[^'\\\r\n])*')"""
_TEMPLATE_LOOKUP = r"[^\W\d]\w*(?:\.\w+)*"
_TEMPLATE_NUMBER = r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"
_TEMPLATE_LITERAL = rf"(?:{_TEMPLATE_STRING}|_\({_TEMPLATE_STRING}\))"
_TEMPLATE_ATOM = rf"(?:{_TEMPLATE_LITERAL}|{_TEMPLATE_NUMBER}|{_TEMPLATE_LOOKUP})"
_TEMPLATE_VARIABLE = re.compile(
    r"\{\{[ \t]*"
    + _TEMPLATE_ATOM
    + rf"(?:[ \t]*\|[ \t]*\w+(?:[ \t]*:[ \t]*{_TEMPLATE_ATOM})?)*[ \t]*"
    + r"\}\}"
)
_TEMPLATE_TOKEN = re.compile(
    rf"{_TEMPLATE_STRING}|{_TEMPLATE_NUMBER}|(?P<lookup>{_TEMPLATE_LOOKUP})"
)


def _mask_lookup_dots(variable: re.Match[str]) -> str:
    def spoken(token: re.Match[str]) -> str:
        return token[0].replace(".", " ") if token["lookup"] else token[0]

    return _TEMPLATE_TOKEN.sub(spoken, variable[0])


def mask_identifiers(text: str) -> str:
    """Mask addresses, DOIs and template lookup separators at their original offsets."""
    if "{{" in text:
        text = _TEMPLATE_VARIABLE.sub(_mask_lookup_dots, text)
    match = _ADDRESS.search(text)
    if match is None:
        return text
    chars = list(text)
    while match:
        end = match.end()
        opened = []
        while end < len(text):
            char = text[end]
            if match["doi"] and char == "<":
                angle = _DOI_ANGLE.match(text, end)
                if angle:
                    end = angle.end()
                    continue
            if char.isspace() or char in _URL_DELIMITERS:
                break
            # Keep balanced paths like /wiki/Title_(film), but leave an outer ')' in prose.
            if char in "([{":
                opened.append(char)
            elif char in _CLOSING and (not opened or opened.pop() != _CLOSING[char]):
                break
            end += 1
        address = text[match.start() : end].rstrip(".,;:!?…'")
        _blank(chars, match.start(), match.start() + len(address))
        if match["doi"] and (separator := _CITATION_SEPARATOR.match(text, end)):
            # A middle dot separates citation titles that are read as independent entries.
            chars[separator.start("dot")] = "."
        match = _ADDRESS.search(text, end)
    return "".join(chars)


def make_source(path: str, text: str, kind: str) -> SourceText:
    if kind not in {"markdown", "rst"}:
        from airlint.structure import plain_list

        lint_text = mask_identifiers(text)
        items = tuple(plain_list(lint_text).items)
        return SourceText(path=path, text=text, lint_text=lint_text, kind=kind, list_spans=items)
    if kind == "rst":
        from airlint.rst import rst_layout

        layout = rst_layout(text)
    else:
        layout = markdown_layout(text)
    return SourceText(
        path=path,
        text=text,
        lint_text=layout.lint_text,
        kind=kind,
        boundaries=tuple(layout.boundaries),
        list_spans=tuple(layout.list_spans),
    )


def read_source(path: str, stdin_format: str = "text") -> SourceText:
    """Read one file, or stdin for ``-`` (``stdin_format``: "text", "md" or "rst").

    Line endings are kept as they are in the input.
    """
    if path == STDIN:
        kind = SUPPORTED_SUFFIXES.get("." + stdin_format, "text")
        return make_source(STDIN_NAME, _decode(sys.stdin.buffer.read(), STDIN_NAME), kind)
    p = Path(path)
    kind = SUPPORTED_SUFFIXES.get(p.suffix.lower())
    if kind is None:
        raise SourceError(f"{path}: unsupported file type (expected .txt, .md or .rst)")
    try:
        data = p.read_bytes()
    except OSError as exc:
        raise SourceError(f"{path}: {exc.strerror}") from exc
    return make_source(path, _decode(data, path), kind)


# Directories never searched when a PATH is a directory (they hold tooling, not prose).
# Any directory whose name starts with "." (.git, .venv, .pytest_cache, ...) is skipped too.
SKIPPED_DIRS = frozenset({"node_modules", "__pycache__", "venv", "_build", "_sources"})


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
