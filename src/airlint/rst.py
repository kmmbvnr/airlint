"""Extract readable reStructuredText without evaluating directives or resolving references."""

import re

from airlint.sources import Boundary, SourceLayout, _blank, mask_identifiers

_DIRECTIVE = re.compile(r"\.\.\s+(?P<name>[\w:-]+)::\s*")
_COMMENT = re.compile(r"\.\.(?:\s|$)")
_OPTION = re.compile(r":[\w-]+:(?:\s|$)")
_ADORNMENT = re.compile(r"""([!"#$%&'()*+,./:;<=>?@\[\\\]^_`{|}~-])\1{2,}$""")
_BULLET = re.compile(r"(?:[-+*•]|(?:\d+|#)[.)]|\((?:\d+|#)\))\s+")
_READABLE = frozenset(
    "note warning caution tip important hint danger error attention admonition "
    "seealso list-table topic sidebar versionadded versionchanged deprecated".split()
)
# Sphinx Python domain object descriptions take a signature, then a prose body.
_PY_OBJECTS = frozenset(
    "py:attribute py:class py:classmethod py:data py:decorator py:decoratormethod "
    "py:exception py:function py:method py:property py:staticmethod".split()
)
_INLINE = re.compile(
    r"(?P<literal>``[\s\S]*?``)"
    r"|(?P<reference>(?P<role>:(?:[\w-]+:)*[\w-]+:)?`(?P<label>[^`]+)`_{0,2})"
    r"|(?P<sub>(?<!\w)\|[\w][^|\n]*?(?<!\s)\|_{0,2}(?!\w))"
    r"|(?P<emphasis>(?<!\w)\*{1,2}(?=\S)|(?<=\S)\*{1,2}(?!\w))"
    r"|(?P<suffix>(?<=\w)_{1,2}(?!\w))"
)


_PATH = re.compile(r"(?:[^\s<>]+/[^\s<>]+|(?:[.~]/|/|[A-Za-z]:\\)[^\s<>]+)")


def _mask_inline(chars: list[str], line: str, start: int) -> None:
    for match in _INLINE.finditer(line):
        left, right = match.span()
        if match["reference"]:
            label = match["label"]
            destination = re.search(r"\s*<[^<>]+>\s*$", label)
            if (
                destination
                or (not match["role"] and not _PATH.fullmatch(label.strip()))
                or match["role"] in {":emphasis:", ":strong:", ":title:"}
            ):
                label_start = match.start("label")
                label_end = label_start + destination.start() if destination else match.end("label")
                _blank(chars, start + left, start + label_start)
                _blank(chars, start + label_end, start + right)
                continue
        _blank(chars, start + left, start + right)


def rst_layout(text: str) -> SourceLayout:
    """Mask unspoken spans in place and keep independent reading blocks."""
    chars = list(text)
    lines = text.splitlines(keepends=True)
    starts = []
    indents = []
    pos = 0
    for line in lines:
        starts.append(pos)
        indents.append(len(line.expandtabs(8)) - len(line.expandtabs(8).lstrip(" \t")))
        pos += len(line)
    starts.append(pos)
    boundaries = []
    spans = []
    block = None

    def finish():
        nonlocal block
        if block:
            start, end, kind = block
            _mask_inline(chars, "".join(chars[start:end]), start)
            remaining = "".join(chars[start:end]).rstrip()
            if remaining.strip():
                end = start + len(remaining)
                boundaries.append(Boundary(end, kind))
                if kind in {"heading", "list_item"}:
                    spans.append((start, end))
            block = None

    def body_end(i):
        j = i + 1
        while j < len(lines) and (not lines[j].strip() or indents[j] > indents[i]):
            j += 1
        return j

    i = 0
    while i < len(lines):
        line = lines[i].rstrip("\r\n")
        content = line.lstrip(" \t")
        first = starts[i] + len(line) - len(content)
        kind = "paragraph"
        directive = _DIRECTIVE.match(content)
        if not content or _ADORNMENT.fullmatch(content.rstrip()):
            finish()
            _blank(chars, starts[i], starts[i + 1])
            i += 1
            continue
        if _COMMENT.match(content) or _OPTION.match(content):
            finish()
            name = directive["name"].lower() if directive else ""
            if name in _PY_OBJECTS:
                _blank(chars, starts[i], starts[i + 1])
                i += 1
                continue
            if name not in _READABLE:
                end = body_end(i)
                _blank(chars, starts[i], starts[end])
                i = end
                continue
            _blank(chars, first, first + directive.end())
            first += directive.end()
            content = content[directive.end() :]
        if i + 1 < len(lines) and _ADORNMENT.fullmatch(lines[i + 1].strip()):
            kind = "heading"
        while bullet := _BULLET.match(content):
            kind = "list_item"
            _blank(chars, first, first + bullet.end())
            first += bullet.end()
            content = content[bullet.end() :]
        if kind != "paragraph":
            finish()
        next_line = i + 1
        if content.rstrip().endswith("::"):
            # A paragraph ending in :: introduces an indented literal, after a blank line.
            end = body_end(i)
            if (
                next_line < len(lines)
                and not lines[next_line].strip()
                and any(line.strip() for line in lines[next_line:end])
            ):
                colon = first + len(content.rstrip()) - 2
                _blank(chars, colon if content.strip() == "::" else colon + 1, starts[end])
                next_line = end
        visible = "".join(chars[first : starts[i + 1]]).rstrip()
        if visible:
            if block is None:
                block = (first, first + len(visible), kind)
            else:
                block = (block[0], first + len(visible), block[2])
        else:
            finish()
        if kind == "heading" or next_line != i + 1 or directive:
            finish()
        i = next_line
    finish()
    return SourceLayout(mask_identifiers("".join(chars)), boundaries, spans)
