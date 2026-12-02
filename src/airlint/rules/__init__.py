"""Built-in rules. Importing this package fills the registry."""

from __future__ import annotations

from airlint.diagnostics import Severity
from airlint.rules.registry import REGISTRY, Rule, all_rules, register

WARN, INFO = Severity.WARNING, Severity.INFO

# Reserved ids; each issue that implements a rule replaces its entry with a real check.
for _rule in (
    Rule("AIR001", "breath-overflow", WARN, "Speech unit too long for one breath (#6)"),
    Rule("AIR002", "suspended-predicate", WARN, "Long distance from subject to its verb (#8)"),
    Rule("RHY001", "telegraph", WARN, "Run of under-used breaths (#7)"),
    Rule("RHY002", "pause-heavy", INFO, "Pause duty cycle too high (#7)"),
    Rule("RHY003", "cadence-hammering", WARN, "Too many terminal falls per 10 s (#7)"),
    Rule("RHY004", "metronome", WARN, "Breath-group lengths too uniform (#7)"),
    Rule("ART001", "consonant-cluster", WARN, "Hard consonant cluster at a word junction (#9)"),
    Rule("ART002", "consonant-repeat", INFO, "Repeated same-place consonants (#9)"),
    Rule("ART003", "stress-rhythm", INFO, "Long unstressed run or stress clash (#9)"),
    Rule("PRO001", "pitch-monotony", INFO, "Flat pitch across sentences, level 2 (#10)"),
):
    register(_rule)

from airlint.rules import air, art, pro, rhy  # noqa: E402, F401  (implemented rules replace reserved ids)

__all__ = ["REGISTRY", "Rule", "all_rules", "register"]
