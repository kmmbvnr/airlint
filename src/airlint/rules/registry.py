"""Rule registry.

A rule is an id, a name, a default severity and a ``check`` function. Rules with no check
are reserved: they appear in the registry and config but produce nothing yet.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from airlint.diagnostics import Diagnostic, Severity

if TYPE_CHECKING:
    from airlint.linter import LintContext

CheckFn = Callable[["LintContext"], Iterable[Diagnostic]]


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    name: str
    default_severity: Severity
    summary: str
    check: CheckFn | None = field(default=None, compare=False)
    # A rule that needs a non-default duration backend (PRO001 needs predicted pitch: "tts").
    backend: str | None = None

    @property
    def implemented(self) -> bool:
        """The rule runs in the default configuration (``duration_backend: rules``).

        A rule with ``backend`` set has a check, but finds nothing until that backend is
        selected, so it does not count as implemented for the default install (#10).
        """
        return self.check is not None and self.backend is None


REGISTRY: dict[str, Rule] = {}


def register(rule: Rule, *, replace: bool = False) -> Rule:
    if rule.id in REGISTRY and not replace:
        raise ValueError(f"rule {rule.id} is already registered")
    REGISTRY[rule.id] = rule
    return rule


def all_rules() -> list[Rule]:
    return [REGISTRY[k] for k in sorted(REGISTRY)]
