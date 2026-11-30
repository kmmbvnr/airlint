"""Diagnostic model and offset → line/column mapping.

Offsets are indices into the decoded Python ``str`` of the original text (Unicode code
points). Lines and columns are 1-based; a column counts code points from the line start.
"""

from __future__ import annotations

import bisect
import re
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class Diagnostic:
    rule_id: str
    severity: Severity
    message: str
    path: str
    start: int
    end: int
    line: int
    column: int
    end_line: int
    end_column: int
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["severity"] = str(self.severity)
        return data


# A line ends at "\r\n", "\n" or a lone "\r". Other Unicode separators are not line breaks
# here, so line numbers match what editors show for ordinary files.
_NEWLINE = re.compile(r"\r\n|\n|\r")


class LineIndex:
    """Maps character offsets in a text to 1-based (line, column) pairs."""

    def __init__(self, text: str) -> None:
        self._length = len(text)
        self._starts = [0] + [m.end() for m in _NEWLINE.finditer(text)]

    def position(self, offset: int) -> tuple[int, int]:
        if not 0 <= offset <= self._length:
            raise ValueError(f"offset {offset} outside text of length {self._length}")
        line = bisect.bisect_right(self._starts, offset) - 1
        return line + 1, offset - self._starts[line] + 1
