"""Breath rules (#6)."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from airlint.diagnostics import Diagnostic, Severity
from airlint.engine import BreathGroup
from airlint.rules.registry import REGISTRY, Rule, register

if TYPE_CHECKING:
    from airlint.linter import LintContext

PAUSE_NAMES = {
    "semicolon": "semicolon",
    "colon": "colon",
    "dash": "dash",
    "ellipsis": "ellipsis",
    "comma": "clause comma",  # a D9 comma that allowed a breath (#8)
    "syntax": "unpunctuated break",  # an inhale before the verb group (#8)
}
_WORD = re.compile(r"\w[\w-]*")


def _quote(text: str, limit: int = 40) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _word_before(text: str, offset: int) -> str:
    words = _WORD.findall(text[:offset])
    return words[-1] if words else ""


def _first_words(text: str, offset: int, n: int = 3) -> str:
    return " ".join(_WORD.findall(text[offset : offset + 200])[:n])


def _message(ctx: LintContext, g: BreathGroup, max_seconds: float) -> tuple[int, str]:
    """(span start, message). A group that starts with partial air is explained by the
    stretch since the last full breath, which is what the reader actually lives through."""
    text = ctx.source.text
    runs_out = ""
    if g.overflow_token is not None:
        a, b = g.overflow_token
        runs_out = f"«{_quote(text[a:b])}»"
    if g.air_at_start < 0.999 and g.overflow_token is not None:
        pause = PAUSE_NAMES.get(g.after_pause or "", "pause")
        after = _word_before(text, g.after_pause_at) if g.after_pause_at is not None else ""
        return g.full_breath_start, (
            f"Air runs out at {runs_out}: this breath group starts at "
            f"{round(g.air_at_start * 100)}% air after the {pause} at «{after}», with no full "
            f"breath since «{_first_words(text, g.full_breath_start)}» "
            f"({g.seconds_since_full_breath:.1f} s ago)"
        )
    if g.overflow_token is not None:
        return g.start, f"Breath group lasts {g.duration:.1f} s; air runs out at {runs_out}"
    return g.start, f"Breath group lasts {g.duration:.1f} s (longer than {max_seconds:g} s)"


def check_breath_overflow(ctx: LintContext) -> Iterator[Diagnostic]:
    max_seconds = float(ctx.params["max_breath_seconds"])
    error_seconds = float(ctx.params["error_breath_seconds"])
    for group in ctx.analysis.breath_groups:
        if group.overflow_at is None and group.duration <= max_seconds:
            continue
        start, message = _message(ctx, group, max_seconds)
        stretch = max(group.duration, group.seconds_since_full_breath)
        diag = ctx.diagnostic(
            start,
            group.end,
            message,
            {
                "duration": round(group.duration, 2),
                "air_used": round(group.air_used, 3),
                "air_at_start": round(group.air_at_start, 3),
                "seconds_since_full_breath": round(group.seconds_since_full_breath, 2),
                "overflow_at": group.overflow_at,
            },
        )
        # «error» for a long stretch without a full breath, unless the user pinned a severity.
        if stretch >= error_seconds and ctx.rule_config.severity is None:
            diag = replace(diag, severity=Severity.ERROR)
        yield diag


register(
    Rule(
        "AIR001",
        "breath-overflow",
        REGISTRY["AIR001"].default_severity,
        "Speech unit too long for one breath",
        check_breath_overflow,
    ),
    replace=True,
)


# --- AIR002 suspended-predicate (#8) -------------------------------------------------------

SUBJECT_DEPS = frozenset({"nsubj", "nsubj:pass"})
SUBJECT_POS = frozenset({"NOUN", "PROPN", "PRON"})
INSERTED_SUBJECT_DEPS = frozenset({"acl", "acl:relcl", "appos", "parataxis"})
INSERTED_VERB_DEPS = frozenset({"advcl", "parataxis"})


def check_suspended_predicate(ctx: LintContext) -> Iterator[Diagnostic]:
    """D8: the speech time of material inserted between the subject group and its verb.

    Fires only on a confident pattern (#2 parser accuracy): a noun or pronoun subject of a
    predicate to its right, and inserted material made of whole, projective acl / appos /
    advcl / parataxis subtrees.
    """
    from airlint.engine import EngineConfig
    from airlint.syntax import Tree, token_seconds

    max_seconds = float(ctx.params["max_suspension_seconds"])
    cfg = EngineConfig.from_dict(ctx.config.engine)
    subordinators = frozenset((ctx.config.raw.get("syntax") or {}).get("subordinators", []))
    for sentence in ctx.analysis.text.sentences:
        tokens = sentence.tokens
        if not tokens or all(t.dep is None for t in tokens):
            continue
        tree = Tree(tokens)
        for s, subj in enumerate(tokens):
            v = subj.head
            if subj.dep not in SUBJECT_DEPS or subj.pos not in SUBJECT_POS or v is None:
                continue
            converb = _misattached_converb(tree, s, v, subordinators)
            if converb is not None:
                # spaCy often hangs the subject on a converb/participle that opens the
                # insertion («Директор, выслушав…, согласился»). The predicate is then the next
                # finite verb after that phrase, and the phrase is the insertion.
                v = converb
            if v <= s or not _verbal_predicate(tree, v):
                continue
            parts = [
                c for c in tree.children[s] if tokens[c].dep in INSERTED_SUBJECT_DEPS and s < c < v
            ] + [c for c in tree.children[v] if tokens[c].dep in INSERTED_VERB_DEPS and s < c < v]
            parts = [c for c in parts if tree.subtree(c)[-1] < v and tree.projective(c)]
            # The subject group itself: the subject and its non-inserted dependents.
            own = {s} | {
                i
                for c in tree.children[s]
                if tokens[c].dep not in INSERTED_SUBJECT_DEPS
                for i in tree.subtree(c)
            }
            if converb is not None:  # everything between the subject group and the verb
                inserted = [i for i in range(s + 1, v) if i not in own]
            else:
                inserted = sorted({i for c in parts for i in tree.subtree(c)} - own)
            if not inserted:
                continue
            seconds = sum(token_seconds(tokens[i], cfg) for i in inserted)
            if seconds <= max_seconds:
                continue
            a, b = tokens[inserted[0]].start, tokens[inserted[-1]].end
            yield ctx.diagnostic(
                subj.start,
                tokens[v].end,
                f"Suspended predicate: «{subj.text}» waits {seconds:.1f} s for its verb "
                f"«{tokens[v].text}» while «{_quote(ctx.source.text[a:b])}» is inserted",
                {"seconds": round(seconds, 2), "subject": subj.text, "verb": tokens[v].text},
            )


def _has_aux(tree: Any, i: int) -> bool:
    return any(d.startswith(("aux", "cop")) for d in tree.deps(i))


def _verbal_predicate(tree: Any, i: int) -> bool:
    """A real clause predicate: a finite verb, a short form («устроена»), or anything with a
    copula or auxiliary. A parser-attached ``nsubj`` alone is not enough (#8 corpus review)."""
    t = tree.tokens[i]
    if t.expanded:
        return False  # «1983»: a number is never the verb
    finite = t.pos in ("VERB", "AUX") and t.feats.get("VerbForm") == "Fin"
    return finite or t.feats.get("Variant") == "Short" or _has_aux(tree, i)


def _misattached_converb(
    tree: Any, s: int, head: int, subordinators: frozenset[str] = frozenset()
) -> int | None:
    """The finite predicate when the subject ``s`` hangs on a converb ``head`` right after
    it («Директор, выслушав…, согласился»); else None."""
    h = tree.tokens[head]
    if head <= s or h.feats.get("VerbForm") != "Conv" or _has_aux(tree, head):
        return None
    # The converb is often parsed as the root, so its subtree swallows the real predicate:
    # take the next finite verb after it that is not the verb of a nested clause
    # («…, которые привели сотрудники, согласился»): no subject of its own, and no subordinator
    # since the clause-opening word.
    nested = False
    for i in range(head + 1, len(tree.tokens)):
        t = tree.tokens[i]
        if t.norm in subordinators:
            nested = True
        if t.feats.get("VerbForm") != "Fin":
            continue
        if nested or tree.deps(i) & {"nsubj", "nsubj:pass"}:
            nested = False  # this verb closes the nested clause; keep looking
            continue
        return i
    return None


register(
    Rule(
        "AIR002",
        "suspended-predicate",
        REGISTRY["AIR002"].default_severity,
        "Long insertion between the subject and its verb",
        check_suspended_predicate,
    ),
    replace=True,
)
