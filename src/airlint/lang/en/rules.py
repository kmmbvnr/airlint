"""English editorial checks with evidence from lexical pronunciations and clause boundaries."""

from __future__ import annotations

import itertools
from collections.abc import Iterator

from airlint.diagnostics import Diagnostic
from airlint.engine import EngineConfig
from airlint.phonetics import Pause, PauseKind, Sentence, Token
from airlint.syntax import token_seconds


def _phrases(ctx) -> Iterator[list[Token]]:
    for sentence in ctx.analysis.text.sentences:
        phrase = []
        for item in sentence.items:
            if isinstance(item, Token) and item.pronunciation_source in {
                "cmudict",
                "variants",
                "override",
            }:
                phrase.append(item)
            elif phrase:
                yield phrase
                phrase = []
        if phrase:
            yield phrase


def _consonant_edge(reading, reverse=False):
    phones = reversed(reading) if reverse else iter(reading)
    return sum(1 for _ in itertools.takewhile(lambda p: not p[-1].isdigit(), phones))


def clusters(ctx):
    minimum = int(ctx.params["junction_threshold"])
    for phrase in _phrases(ctx):
        for a, b in itertools.pairwise(phrase):
            # Every supported coda and onset must give a dense word junction.
            coda = min(_consonant_edge(r, True) for r in a.pronunciations)
            onset = min(_consonant_edge(r) for r in b.pronunciations)
            if coda and onset and coda + onset >= minimum:
                yield ctx.diagnostic(
                    a.start,
                    b.end,
                    f"Hard junction: at least {coda + onset} consecutive consonants in "
                    f"“{ctx.source.text[a.start : b.end]}”. Try reordering or replacing one word.",
                    {"min_consonants": coda + onset},
                )


def _stressed_onset(t):
    if t.is_function_word:
        return None
    candidates = {
        r[0]
        if not r[0][-1].isdigit() and next((p[-1] for p in r if p[-1].isdigit()), "") == "1"
        else None
        for r in t.pronunciations
    }
    return candidates.pop() if len(candidates) == 1 else None


def onsets(ctx):
    for phrase in _phrases(ctx):
        for onset, group in itertools.groupby(phrase, key=_stressed_onset):
            words = list(group)
            if onset is not None and len(words) >= ctx.params["min_onset_run"]:
                a, b = words[0].start, words[-1].end
                yield ctx.diagnostic(
                    a,
                    b,
                    f"Repeated onset: {len(words)} consecutive words begin with "
                    f"{onset} in “{ctx.source.text[a:b]}”. Try varying one word.",
                    {"count": len(words), "onset": onset},
                )


def stress_clashes(ctx):
    # A warning describes robust primary lexical stress, never an initialism or unverified OOV.
    for phrase in _phrases(ctx):
        # Several timing tokens may represent one written number. Their dictionary
        # stresses are not independent lexical choices. A single spoken numeral is.
        numeric_expansions = {
            a.start
            for a, b in itertools.pairwise(phrase)
            if a.start == b.start and a.expanded and any(ch.isdecimal() for ch in a.text)
        }
        run = []
        for token in [*phrase, None]:
            patterns = (
                {
                    tuple(p[-1] for p in reading if p[-1].isdigit())
                    for reading in token.pronunciations
                }
                if token and token.start not in numeric_expansions
                else set()
            )
            if not patterns or token.is_function_word:
                pattern = ("0",)
            elif len(patterns) == 1:
                pattern = patterns.pop()
            else:
                # Keep stress evidence shared by all readings at the word edges.
                # A difference in the middle must not suppress an agreed edge run.
                leading = min(
                    sum(1 for _ in itertools.takewhile(lambda v: v == "1", r)) for r in patterns
                )
                trailing = min(
                    sum(1 for _ in itertools.takewhile(lambda v: v == "1", reversed(r)))
                    for r in patterns
                )
                pattern = ("1",) * leading
                if not all(all(v == "1" for v in r) for r in patterns):
                    pattern += ("0",) + ("1",) * trailing
            for stress in pattern:
                if stress == "1":
                    run.append(token)
                else:
                    if len(run) >= ctx.params["clash_chain"] and run[0] is not run[-1]:
                        a, b = run[0].start, run[-1].end
                        yield ctx.diagnostic(
                            a,
                            b,
                            f"Stress clash: {len(run)} adjacent primary lexical "
                            f"stresses in “{ctx.source.text[a:b]}”. Read the sequence aloud.",
                            {"run": len(run), "stressed": True},
                        )
                    run = []


_SUBJECT_INTROS = set("a an the my your our his her their this that these those".split())
_SUBJECT_PRONOUNS = set("i you he she it we they".split())
_MODIFIERS = set("who whom whose which a an the".split())
_FINITE = set(
    "am is are was were has have had did does will would can could must "
    "became began came went said stood took".split()
)


def _insertions(sentence: Sentence):
    """A sentence-initial nominal subject followed by a delimited modifier and a finite verb."""
    items = sentence.items
    if any(isinstance(x, Pause) and x.kind is PauseKind.QUESTION for x in items):
        return
    separators = [(i, x) for i, x in enumerate(items) if isinstance(x, Pause)]
    if len(separators) < 2:
        return
    (left, opening), (right, closing) = separators[:2]
    if opening.kind not in {PauseKind.COMMA, PauseKind.DASH} or opening.kind != closing.kind:
        return
    subject = items[:left]
    inserted = items[left + 1 : right]
    verb = items[right + 1] if right + 1 < len(items) else None
    if not subject or not inserted or not isinstance(verb, Token):
        return
    # Restrict the attachment to a simple head. A preposition can introduce a different noun.
    if any(w.is_function_word for w in subject[1:]) or len(subject) > 5:
        return
    if not (
        subject[0].norm in _SUBJECT_INTROS
        or (
            len(subject) == 1
            and (subject[0].text.istitle() or subject[0].norm in _SUBJECT_PRONOUNS)
        )
    ):
        return
    if verb.norm not in _FINITE and not verb.norm.endswith("ed"):
        return
    first = inserted[0].norm
    if (
        first in _MODIFIERS
        or first.endswith("ing")
        or (
            first in {"after", "before", "while", "without"}
            and len(inserted) > 1
            and inserted[1].norm.endswith("ing")
        )
    ):
        yield subject[-1], inserted, verb, closing


def syntax_pauses(text, settings):
    for sentence in text.sentences:
        for _, _, _, closing in _insertions(sentence):
            closing.optional = True
            closing.refill = settings["clause_comma_refill"]


def delay(ctx) -> Iterator[Diagnostic]:
    if not ctx.config.raw["syntax"]["enabled"]:
        return
    engine = EngineConfig.from_dict(ctx.config.engine)
    for sentence in ctx.analysis.text.sentences:
        for subject, inserted, verb, _ in _insertions(sentence):
            duration = sum(token_seconds(t, engine) for t in inserted)
            if duration > ctx.params["max_suspension_seconds"]:
                yield ctx.diagnostic(
                    subject.start,
                    verb.end,
                    f"Suspended predicate: “{subject.text}” waits {duration:.1f} s "
                    f"for “{verb.text}”. "
                    "Try moving the insertion after the main clause.",
                    {"subject": subject.text, "verb": verb.text, "seconds": round(duration, 2)},
                )


CHECKS = {"ART001": clusters, "ART002": onsets, "ART003": stress_clashes, "AIR002": delay}
