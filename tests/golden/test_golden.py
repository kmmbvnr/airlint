"""Golden acceptance cases for airlint (issue #11).

Every ``tests/golden/cases/*.yaml`` file is one case: a short Russian text and what
airlint must (or must not) report on it. The format is described in
``tests/golden/README.md``.

The runner talks to airlint only through the public API:

* ``airlint.check_text(text, lang="ru", mode="prose") -> list[Diagnostic]``
* ``airlint.rules.REGISTRY[rule_id].implemented`` (bool)
* ``airlint.analyze_text(text, lang="ru", mode="prose")`` with breath groups
  (only for the ``expect_inhale_after`` / ``expect_no_inhale_after`` checks)

Anything that is not there yet makes the affected expectations ``xfail`` instead of
erroring, so the suite runs against the bare scaffold from #4.
"""

from __future__ import annotations

import importlib
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pytest
import yaml

CASES_DIR = Path(__file__).parent / "cases"

RULE_IDS = frozenset(
    {
        "AIR001",
        "AIR002",
        "RHY001",
        "RHY002",
        "RHY003",
        "RHY004",
        "ART001",
        "ART002",
        "ART003",
        "PRO001",
    }
)
MODES = frozenset({"prose", "dialogue", "list"})
# "breath" stands for the expect_inhale_after / expect_no_inhale_after checks.
DISPUTABLE = RULE_IDS | {"breath"}
# The breath-group engine arrives together with AIR001 (#6).
ENGINE_RULE = "AIR001"

REQUIRED_KEYS = {"id", "text", "source"}
OPTIONAL_KEYS = {
    "backend",
    "lang",
    "mode",
    "expect",
    "expect_not",
    "expect_inhale_after",
    "expect_no_inhale_after",
    "requires",
    "disputed",
    "qa_note",
}
EXPECT_KEYS = {"rule", "span_contains", "span_overlaps"}
MIN_CASES = 40


# --------------------------------------------------------------------------- cases


def _load_cases() -> list[dict[str, Any]]:
    cases = []
    for path in sorted(CASES_DIR.glob("*.yaml")):
        with path.open(encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        data["_path"] = path
        cases.append(data)
    return cases


CASES = _load_cases()


def _case_id(case: dict[str, Any]) -> str:
    return str(case.get("id") or case["_path"].stem)


def _expect(case: dict[str, Any]) -> list[dict[str, Any]]:
    return list(case.get("expect") or [])


def _expect_not(case: dict[str, Any]) -> list[str]:
    return list(case.get("expect_not") or [])


def _has_breath_checks(case: dict[str, Any]) -> bool:
    return bool(case.get("expect_inhale_after") or case.get("expect_no_inhale_after"))


# ----------------------------------------------------------------- airlint adapter


def _field(obj: Any, *names: str) -> Any:
    for name in names:
        if isinstance(obj, dict) and name in obj:
            return obj[name]
        if hasattr(obj, name):
            return getattr(obj, name)
    return None


def _import(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ImportError:
        return None


AIRLINT = _import("airlint")


def _implemented_rules(backend: str) -> frozenset[str]:
    rules_mod = _import("airlint.rules") if AIRLINT is not None else None
    registry = getattr(rules_mod, "REGISTRY", None)
    if registry is None:
        return frozenset()
    if hasattr(registry, "items"):
        items: Iterable[tuple[Any, Any]] = registry.items()
    else:
        items = ((_field(rule, "id", "rule_id"), rule) for rule in registry)
    return frozenset(
        str(rid)
        for rid, rule in items
        if _field(rule, "implemented") is True
        or (_field(rule, "backend") == backend and _field(rule, "check") is not None)
    )


def _options(case: dict[str, Any]) -> dict[str, Any]:
    options = {"lang": case.get("lang", "ru"), "mode": case.get("mode", "prose")}
    if case.get("backend") == "tts":
        from airlint.models import ModelError, require
        from airlint.rules import REGISTRY

        pytest.importorskip("torch", reason="TTS golden cases require torch")
        try:
            require("silero-v5-cis-base")
        except ModelError as exc:
            pytest.skip(str(exc))
        options["config"] = AIRLINT.load_config(
            known_rules=set(REGISTRY),
            overrides={"lang": options["lang"], "duration_backend": "tts"},
        )
    return options


def _breath_groups(case: dict[str, Any], options: dict[str, Any]) -> list[Any] | None:
    analyze = getattr(AIRLINT, "analyze_text", None)
    if analyze is None:
        return None
    result = analyze(case["text"], **options)
    groups = _field(result, "breath_groups")
    if groups is None:
        summary = _field(result, "summary")
        groups = _field(summary, "breath_groups") if summary is not None else None
    return None if groups is None else list(groups)


# ------------------------------------------------------------------------ matching


def _diag_span(diag: Any) -> tuple[int, int]:
    return int(_field(diag, "start")), int(_field(diag, "end"))


def _diag_rule(diag: Any) -> str:
    return str(_field(diag, "rule_id", "rule"))


def _matches(expectation: dict[str, Any], diag: Any, text: str) -> bool:
    if _diag_rule(diag) != expectation["rule"]:
        return False
    start, end = _diag_span(diag)
    if "span_contains" in expectation and expectation["span_contains"] not in text[start:end]:
        return False
    if "span_overlaps" in expectation:
        s = text.index(expectation["span_overlaps"])
        e = s + len(expectation["span_overlaps"])
        if not (start < e and s < end):
            return False
    return True


def _describe(diags: list[Any], text: str) -> str:
    if not diags:
        return "  (no diagnostics)"
    lines = []
    for d in diags:
        start, end = _diag_span(d)
        lines.append(
            f"  {_diag_rule(d)} [{start}:{end}] «{text[start:end]}»: {_field(d, 'message')}"
        )
    return "\n".join(lines)


def _inhale_after(text: str, anchor: str, boundaries: list[int]) -> bool:
    """True if a breath-group boundary sits right after ``anchor``.

    "Right after" means only spaces and punctuation lie between the end of the
    anchor and the boundary, on either side.
    """
    anchor_end = text.index(anchor) + len(anchor)
    for b in boundaries:
        lo, hi = sorted((anchor_end, b))
        if not any(ch.isalnum() for ch in text[lo:hi]):
            return True
    return False


# --------------------------------------------------------------------------- tests


@pytest.mark.parametrize("case", CASES, ids=_case_id)
def test_golden(case: dict[str, Any]) -> None:
    text = case["text"]
    requires = set(case.get("requires") or [])
    disputed = set(case.get("disputed") or [])

    if AIRLINT is None or not hasattr(AIRLINT, "check_text"):
        pytest.xfail("airlint.check_text is not available yet")
    implemented = _implemented_rules(case.get("backend", "rules"))
    missing_required = sorted(requires - implemented)
    if missing_required:
        pytest.xfail(f"case requires rules not implemented yet: {', '.join(missing_required)}")

    options = _options(case)
    diags = AIRLINT.check_text(text, **options)
    failures: list[tuple[str, str]] = []  # (rule or "breath" or "span", message)
    pending: set[str] = set()

    for d in diags:
        start, end = _diag_span(d)
        if not (0 <= start < end <= len(text)):
            failures.append(("span", f"{_diag_rule(d)} has an invalid span [{start}:{end}]"))

    for exp in _expect(case):
        rule = exp["rule"]
        if rule not in implemented:
            pending.add(rule)
        elif not any(_matches(exp, d, text) for d in diags):
            where = {k: v for k, v in exp.items() if k != "rule"}
            failures.append((rule, f"expected {rule} {where or ''} but it did not fire"))

    for rule in _expect_not(case):
        if rule not in implemented:
            pending.add(rule)
        elif any(_diag_rule(d) == rule for d in diags):
            failures.append((rule, f"{rule} fired but must not"))

    if _has_breath_checks(case):
        groups = _breath_groups(case, options) if ENGINE_RULE in implemented else None
        if groups is None:
            pending.add("breath groups (airlint.analyze_text)")
        else:
            boundaries = [int(_field(g, "end")) for g in groups[:-1]]
            for anchor in case.get("expect_inhale_after") or []:
                if not _inhale_after(text, anchor, boundaries):
                    failures.append(("breath", f"expected an inhale right after «{anchor}»"))
            for anchor in case.get("expect_no_inhale_after") or []:
                if _inhale_after(text, anchor, boundaries):
                    failures.append(("breath", f"unexpected inhale right after «{anchor}»"))

    if failures:
        report = "\n".join(f"- {msg}" for _, msg in failures)
        report += "\nDiagnostics:\n" + _describe(diags, text)
        if all(kind in disputed for kind, _ in failures):
            pytest.xfail(f"disputed expectation (see qa_note), pending PM decision:\n{report}")
        pytest.fail(f"{_case_id(case)}: {case.get('source', '')}\n{report}")

    if pending:
        pytest.xfail(f"not implemented yet: {', '.join(sorted(pending))}")


# ------------------------------------------------------------- suite self-checks


@pytest.mark.parametrize("case", CASES, ids=_case_id)
def test_case_schema(case: dict[str, Any]) -> None:
    path: Path = case["_path"]
    keys = set(case) - {"_path"}
    assert keys >= REQUIRED_KEYS, f"missing keys: {REQUIRED_KEYS - keys}"
    assert keys <= REQUIRED_KEYS | OPTIONAL_KEYS, (
        f"unknown keys: {keys - REQUIRED_KEYS - OPTIONAL_KEYS}"
    )
    assert case["id"] == path.stem, "id must equal the file name"
    text = case["text"]
    assert isinstance(text, str) and text.strip()
    assert case.get("backend", "rules") in {"rules", "tts"}
    assert case.get("mode", "prose") in MODES
    assert _expect(case) or _expect_not(case) or _has_breath_checks(case), "case checks nothing"

    for exp in _expect(case):
        assert set(exp) <= EXPECT_KEYS, f"unknown expect keys: {set(exp) - EXPECT_KEYS}"
        assert exp["rule"] in RULE_IDS, exp["rule"]
        for key in ("span_contains", "span_overlaps"):
            if key in exp:
                assert text.count(exp[key]) >= 1, f"{key} «{exp[key]}» is not in the text"
    for rule in _expect_not(case):
        assert rule in RULE_IDS, rule
    assert not {e["rule"] for e in _expect(case)} & set(_expect_not(case)), (
        "rule both expected and forbidden"
    )
    for rule in case.get("requires") or []:
        assert rule in RULE_IDS, rule
    for anchor in (case.get("expect_inhale_after") or []) + (
        case.get("expect_no_inhale_after") or []
    ):
        assert text.count(anchor) == 1, f"breath anchor «{anchor}» must occur exactly once"
    disputed = case.get("disputed") or []
    assert set(disputed) <= DISPUTABLE, disputed
    if disputed:
        assert case.get("qa_note"), "a disputed case must explain itself in qa_note"


def test_case_ids_unique() -> None:
    ids = [_case_id(c) for c in CASES]
    assert len(ids) == len(set(ids))


def test_coverage() -> None:
    """At least MIN_CASES cases; every rule has an undisputed positive and a negative case."""
    assert len(CASES) >= MIN_CASES, f"only {len(CASES)} cases"
    positive = {
        e["rule"] for c in CASES for e in _expect(c) if e["rule"] not in (c.get("disputed") or [])
    }
    negative = {r for c in CASES for r in _expect_not(c)}
    assert RULE_IDS - positive == set(), (
        f"rules without a positive case: {sorted(RULE_IDS - positive)}"
    )
    assert RULE_IDS - negative == set(), (
        f"rules without a negative case: {sorted(RULE_IDS - negative)}"
    )
