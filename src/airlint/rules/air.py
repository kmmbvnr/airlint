"""Breath rules (#6)."""

from __future__ import annotations

import re
from bisect import bisect_right
from collections.abc import Iterator
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from airlint.diagnostics import Diagnostic, Severity
from airlint.engine import BreathGroup
from airlint.phonetics import Pause, PauseKind, Sentence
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


_CLAUSE_START = re.compile(
    r"\s*(?:и|а|но|зато|однако|кто|что|чтобы|где|когда|если|пока|потому|котор\w*)\b", re.I
)


# A relative clause and additive list continuation cannot stand alone after a full stop.
_DEPENDENT_CONTINUATION = re.compile(
    r"\s*(?:(?:(?:и|а|но)\s+)?(?:котор\w*|чтобы|когда|поскольку)|а\s+также)\b", re.I
)


def _split_hint(ctx: LintContext, sentence: Sentence, group: BreathGroup) -> str:
    text = ctx.source.text
    limit = group.overflow_token[0] if group.overflow_token else group.end
    candidate = None
    tokens = sentence.tokens
    best = (0, False)
    for item in sentence.items:
        if item.start >= limit:
            break
        if not isinstance(item, Pause) or item.start <= sentence.start:
            continue
        if ctx.config.lang == "en":
            # Commas around English modifiers and a dash introducing an aside do not
            # license a full stop. An independent semicolon is a safe editorial hint.
            if item.kind is PauseKind.SEMICOLON:
                candidate, best = item, (2, item.start >= group.start)
            continue
        strong = item.kind in (PauseKind.SEMICOLON, PauseKind.COLON, PauseKind.DASH) or (
            item.kind is PauseKind.COMMA and bool(item.refill)
        )
        if strong or (item.kind is PauseKind.COMMA and _CLAUSE_START.match(text, item.end)):
            coordinating = re.match(
                r"\s*(?:а|но|однако|зато|и)\b", text[item.end : item.end + 24], re.I
            )
            if item.kind is PauseKind.DASH:
                # A nominal definition («Ледник — масса льда…») has no complete
                # clause on the left. With no parse, require overt coordination.
                if any(t.pos for t in tokens):
                    if not any(
                        t.end <= item.start and t.feats.get("VerbForm") == "Fin" for t in tokens
                    ):
                        continue
                elif not coordinating:
                    continue
            # Prefer an independent clause to a nearby relative modifier («импорт, который…»).
            rank = (3 if coordinating else 2 if strong else 1, item.start >= group.start)
            if _DEPENDENT_CONTINUATION.match(text, item.end):
                rank = (1, rank[1])
            if rank >= best:
                best, candidate = rank, item
    if candidate is not None:
        words = list(re.finditer(r"\S+", text[sentence.start : candidate.start]))
        if words:
            quote = text[sentence.start + words[-3:][0].start() : candidate.end]
            if best[0] == 1:
                return f"Rework the clause after «{quote}» as a separate sentence."
            return f"Try a sentence break after «{quote}»."
    if group.overflow_token:
        a, b = group.overflow_token
        line, column = ctx.index.position(a)
        return (
            f"Rewrite the passage before «{_quote(text[a:b])}» "
            f"(line {line}, column {column}) as shorter sentences."
        )
    return "Split this passage into shorter sentences."


def _duration(seconds: float) -> str:
    return "over 60 s" if seconds > 60 else f"{seconds:.1f} s"


def _message(
    ctx: LintContext,
    g: BreathGroup,
    sentence: Sentence,
    sentence_seconds: float,
    max_seconds: float,
) -> tuple[int, str]:
    text = ctx.source.text
    opening = _quote(text[sentence.start : min(sentence.start + 200, sentence.end)])
    message = f"Sentence «{opening}» takes {_duration(sentence_seconds)} of speech. "
    message += _split_hint(ctx, sentence, g)
    start = g.start
    if g.overflow_token:
        a, b = g.overflow_token
        detail = f"air runs out at «{_quote(text[a:b])}»"
        if g.air_at_start < 0.999:
            start = g.full_breath_start
            pause = PAUSE_NAMES.get(g.after_pause or "", "pause")
            after = _word_before(text, g.after_pause_at) if g.after_pause_at is not None else ""
            detail += (
                f" on {g.air_at_start:.0%} starting air after the {pause} at «{after}», "
                f"with no full breath since «{_first_words(text, start)}»"
            )
        message += f" Model: {detail}."
    else:
        if round(g.duration, 1) == max_seconds:
            message += f" This breath group is just over the {max_seconds:g} s limit."
        else:
            message += f" This breath group is longer than {max_seconds:g} s."
    return start, message


def check_breath_overflow(ctx: LintContext) -> Iterator[Diagnostic]:
    max_seconds = float(ctx.params["max_breath_seconds"])
    error_seconds = float(ctx.params["error_breath_seconds"])
    sentences = list(ctx.analysis.text.sentences)
    starts = [s.start for s in sentences]
    speech = [0.0] * len(sentences)
    for segment in ctx.analysis.reading.timeline:
        if segment.pause is None:
            speech[segment.sentence] += segment.duration
    for group in ctx.analysis.breath_groups:
        if group.overflow_at is None and group.duration <= max_seconds:
            continue
        index = bisect_right(starts, group.start) - 1
        start, message = _message(ctx, group, sentences[index], speech[index], max_seconds)
        diag = ctx.diagnostic(
            start,
            group.end,
            message,
            {
                "duration": round(group.duration, 2),
                "sentence_seconds": round(speech[index], 2),
                "air_used": round(group.air_used, 3),
                "air_at_start": round(group.air_at_start, 3),
                "seconds_since_full_breath": round(group.seconds_since_full_breath, 2),
                "overflow_at": group.overflow_at,
            },
        )
        if speech[index] >= error_seconds and ctx.rule_config.severity is None:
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


def check_suspended_predicate(
    ctx: LintContext, *, predict_duration: bool = False
) -> Iterator[Diagnostic]:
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
        colons = [
            i.start for i in sentence.items if isinstance(i, Pause) and i.kind is PauseKind.COLON
        ]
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
            # A singular noun cannot alone control a finite plural verb. Russian
            # inanimate accusatives often look identical to nominatives (#110).
            if (
                subj.feats.get("Number") == "Sing"
                and tokens[v].feats.get("Number") == "Plur"
                and not tree.deps(s) & {"conj", "nummod", "nummod:gov"}
            ):
                continue
            # A colon can introduce a new clause even when the parser attaches its
            # predicate to a subject in the preceding clause (#162).
            if any(subj.end <= colon < tokens[v].start for colon in colons):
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
            subject_end = s
            if subj.pos == "PROPN":
                while subject_end + 1 < v:
                    following = tokens[subject_end + 1]
                    gap = ctx.source.text[tokens[subject_end].end : following.start]
                    if (
                        following.pos not in {"PROPN", "ADJ"}
                        or not following.text.istitle()
                        or not gap.isspace()
                    ):
                        break
                    subject_end += 1
                inserted = [i for i in inserted if i > subject_end]
            if not inserted:
                continue
            seconds = sum(
                token.tts_seconds
                if predict_duration and token.tts_seconds is not None
                else token_seconds(token, cfg)
                for token in (tokens[i] for i in inserted)
            )
            if seconds <= max_seconds:
                continue
            a, b = tokens[inserted[0]].start, tokens[inserted[-1]].end
            subject_text = ctx.source.text[subj.start : tokens[subject_end].end]
            yield ctx.diagnostic(
                subj.start,
                tokens[v].end,
                f"Suspended predicate: «{subject_text}» waits {seconds:.1f} s for its verb "
                f"«{tokens[v].text}» while «{_quote(ctx.source.text[a:b])}» is inserted",
                {"seconds": round(seconds, 2), "subject": subject_text, "verb": tokens[v].text},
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
    # A converb governed by a following finite predicate already provides
    # a direct attachment. Other (misparsed) verbs may occur much later.
    if h.head is not None and h.head > head and _verbal_predicate(tree, h.head):
        return h.head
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
