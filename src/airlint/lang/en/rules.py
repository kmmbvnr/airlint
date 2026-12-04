"""English editorial checks with evidence from lexical pronunciations and clause boundaries."""

from __future__ import annotations

import itertools
from collections.abc import Iterator

from airlint.diagnostics import Diagnostic
from airlint.engine import EngineConfig
from airlint.phonetics import Pause, PauseKind, Sentence, Token
from airlint.syntax import token_seconds


def _phrases(ctx, *, inflections=False) -> Iterator[list[Token]]:
    sources = {"cmudict", "variants", "override"}
    if inflections:
        sources.add("inflection")
    for sentence in ctx.analysis.text.sentences:
        phrase = []
        for item in sentence.items:
            if isinstance(item, Token) and item.pronunciation_source in sources:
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
    for phrase in _phrases(ctx, inflections=True):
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


def _onset(token):
    if token.is_function_word:
        return None
    candidates = {r[0] if not r[0][-1].isdigit() else None for r in token.pronunciations}
    return candidates.pop() if len(candidates) == 1 else None


def _starts_stressed(token):
    return all(next((p[-1] for p in r if p[-1].isdigit()), "") == "1" for r in token.pronunciations)


# English has two sibilant places in the US dictionary. Voicing alone does not
# move the tongue between them; CH and JH have a postalveolar release.
_SIBILANTS = {"S": 0, "Z": 0, "SH": 1, "ZH": 1, "CH": 1, "JH": 1}


def _sibilants(ctx, phrase):
    # An unresolved variant may add or remove a sibilant. Only use word-level
    # sequences common to every reading, within the longest possible syllable count.
    evidence = []
    for word in phrase:
        places = {tuple(_SIBILANTS[p] for p in r if p in _SIBILANTS) for r in word.pronunciations}
        syllables = max(sum(p[-1].isdigit() for p in r) for r in word.pronunciations)
        # A medial sibilant on its own provides little evidence of a difficult
        # transition to a neighbouring word (as in “measures speech inserted”).
        edge = all(r[0] in _SIBILANTS or r[-1] in _SIBILANTS for r in word.pronunciations)
        evidence.append((places.pop() if edge and len(places) == 1 else None, syllables))

    window = ctx.params["sibilant_window"]
    last_end = -1
    for i, (first, _) in enumerate(evidence):
        if not first or i < last_end:
            continue
        places = []
        syllables = edge_changes = 0
        for j in range(i, len(phrase)):
            sounds, count = evidence[j]
            syllables += count
            if not sounds or not count or syllables > window:
                break
            if places and places[-1] != sounds[0]:
                edge_changes += 1
            places.extend(sounds)
            changes = sum(a != b for a, b in itertools.pairwise(places))
            if (
                j - i + 1 >= 3
                and edge_changes
                and len(places) >= ctx.params["min_sibilants"]
                and changes >= ctx.params["min_place_changes"]
            ):
                a, b = phrase[i].start, phrase[j].end
                yield ctx.diagnostic(
                    a,
                    b,
                    f"Sibilant run: {len(places)} hissing sounds switch between s-like and "
                    f"sh-like positions {changes} times in “{ctx.source.text[a:b]}”. "
                    "Try replacing one word.",
                    {"sibilants": len(places), "place_changes": changes},
                )
                last_end = j + 1
                break


def _onset_runs(words, minimum):
    # A few weak initial syllables can repeat the same consonant. Require a
    # stressed majority inside each window. Merge overlapping accepted windows.
    counts = list(itertools.accumulate(map(_starts_stressed, words), initial=0))
    start = end = 0
    for right in range(minimum, len(words) + 1):
        left = right - minimum
        if (counts[right] - counts[left]) * 2 <= minimum:
            continue
        if left > end and end:
            yield start, end, counts[end] - counts[start]
        if not end or left > end:
            start = left
        end = right
    if end:
        yield start, end, counts[end] - counts[start]


def onsets(ctx):
    for phrase in _phrases(ctx):
        for onset, group in itertools.groupby(phrase, key=_onset):
            words = list(group)
            if onset is None or len(words) < ctx.params["min_onset_run"]:
                continue
            for left, right, stressed in _onset_runs(words, ctx.params["min_onset_run"]):
                a, b = words[left].start, words[right - 1].end
                yield ctx.diagnostic(
                    a,
                    b,
                    f"Repeated onset: {right - left} consecutive words begin with "
                    f"{onset} in “{ctx.source.text[a:b]}”. Try varying one word.",
                    {"count": right - left, "onset": onset, "stressed_onsets": stressed},
                )

        yield from _sibilants(ctx, phrase)


def stress_clashes(ctx):
    weak_words = set(ctx.params["chain_weak_words"])
    for phrase in _phrases(ctx):
        # Several timing tokens may represent one written number. Their dictionary
        # stresses are not independent lexical choices. A single spoken numeral is.
        numeric_expansions = {
            a.start
            for a, b in itertools.pairwise(phrase)
            if a.start == b.start and a.expanded and any(ch.isdecimal() for ch in a.text)
        }
        for target, minimum in (
            ("1", ctx.params["clash_chain"]),
            ("0", ctx.params["max_unstressed_run"]),
        ):
            run = []
            for token in [*phrase, None]:
                pattern = ()
                if token and token.start not in numeric_expansions:
                    pattern = _agreed_stresses(token, target, weak_words)
                for matches in pattern or (False,):
                    if matches:
                        run.append(token)
                        continue
                    if len(run) >= minimum and run[0] is not run[-1]:
                        a, b = run[0].start, run[-1].end
                        description = (
                            "Stress clash: {n} adjacent primary lexical stresses"
                            if target == "1"
                            else "Long unstressed stretch: {n} syllables without lexical stress"
                        ).format(n=len(run))
                        yield ctx.diagnostic(
                            a,
                            b,
                            f"{description} in “{ctx.source.text[a:b]}”. Read the sequence aloud.",
                            {"run": len(run), "stressed": target == "1"},
                        )
                    run = []


def _agreed_stresses(token, target, weak_words):
    if target == "1" and (token.is_function_word or token.norm in weak_words):
        return ()
    patterns = {tuple(p[-1] == target for p in r if p[-1].isdigit()) for r in token.pronunciations}
    # Some dictionary name entries have no marked stress at all. Such a reading
    # cannot establish that every syllable of a lexical word is genuinely weak.
    if target == "0" and not token.is_function_word and any(all(p) for p in patterns):
        return ()
    if len(patterns) == 1:
        return patterns.pop()
    # With differing syllable counts or stress positions, keep only the run length
    # guaranteed at either edge. Secondary stress breaks both kinds of run.
    leading = min(sum(1 for _ in itertools.takewhile(bool, p)) for p in patterns)
    if all(all(p) for p in patterns):
        return (True,) * leading
    trailing = min(sum(1 for _ in itertools.takewhile(bool, reversed(p))) for p in patterns)
    return (True,) * leading + (False,) + (True,) * trailing


_SUBJECT_INTROS = set("a an the my your our his her their this that these those".split())
_SUBJECT_PRONOUNS = set("i you he she it we they".split())
_MODIFIERS = set("who whom whose which a an the".split())
_FINITE = set(
    "am is are was were has have had did does will would can could must "
    "became began came went said stood took".split()
)


def _insertions(sentence: Sentence):
    """A sentence-initial nominal subject followed by a delimited modifier and a finite verb."""
    from .syntax import prepositional_asides

    yield from prepositional_asides(sentence)
    items = sentence.items
    if any(isinstance(x, Pause) and x.kind is PauseKind.QUESTION for x in items):
        return
    items = [x for x in items if not isinstance(x, Pause) or x.kind is not PauseKind.SYNTAX]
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
    first = inserted[0].norm
    # In "the supervisor, who …, withdrew the application", the following object
    # determiner identifies the transitive slot even for an unfamiliar irregular verb.
    following = items[right + 2] if right + 2 < len(items) else None
    object_follows = (
        first in {"who", "whom", "whose", "which"}
        and not verb.is_function_word
        and not verb.norm.endswith("ing")
        and isinstance(following, Token)
        and following.norm in _SUBJECT_INTROS
    )
    if verb.norm not in _FINITE and not verb.norm.endswith("ed") and not object_follows:
        return
    if (
        first in _MODIFIERS
        # Without dependencies, accept explicit adjunct introductions only.
        or (
            subject[-1].dep is None
            and (
                first in {"despite", "notwithstanding"}
                or [w.norm for w in inserted[:3]] == ["in", "spite", "of"]
            )
        )
        or first.endswith("ing")
        or (
            first in {"after", "before", "while", "without"}
            and len(inserted) > 1
            and inserted[1].norm.endswith("ing")
        )
    ):
        yield subject[-1], inserted, verb, closing


def _simple_clause(words):
    """Conservative offline evidence for 'we waited' or 'the river overflowed'."""
    if len(words) < 2:
        return False
    if words[0].norm in _SUBJECT_PRONOUNS or (
        words[0].text.istitle() and words[0].norm not in _SUBJECT_INTROS
    ):
        verb = words[1]
    elif len(words) >= 3 and words[0].norm in _SUBJECT_INTROS:
        verb = words[2]
    else:
        return False
    return verb.norm in _FINITE or verb.norm.endswith("ed")


def _coordinate_pauses(sentence, settings):
    # A comma before a conjunction can also precede the last item of a list.
    # Require subject/verb evidence in both adjacent clauses.
    left = []
    items = sentence.items
    for j, item in enumerate(items):
        if isinstance(item, Token):
            left.append(item)
        else:
            if item.kind is PauseKind.COMMA and _simple_clause(left):
                after = items[j + 1 : j + 5]
                if (
                    after
                    and isinstance(after[0], Token)
                    and after[0].norm in {"and", "but", "so", "yet", "or"}
                    and _simple_clause(
                        list(itertools.takewhile(lambda x: isinstance(x, Token), after[1:]))
                    )
                ):
                    item.optional = True
                    item.refill = settings["clause_comma_refill"]
            left = []


def syntax_pauses(text, settings, engine):
    from airlint.lang.en.syntax import apply

    parsed = apply(text, engine, settings)
    for sentence in text.sentences:
        if not parsed:
            _coordinate_pauses(sentence, settings)
        for _, _, _, closing in _insertions(sentence):
            closing.optional = True
            closing.refill = settings["clause_comma_refill"]
    return "spacy-en-core-web-sm" if parsed else "english-rules"


def delay(ctx) -> Iterator[Diagnostic]:
    if not ctx.config.raw["syntax"]["enabled"]:
        return
    engine = EngineConfig.from_dict(ctx.config.engine)
    from airlint.lang.en.syntax import restrictive_relative_insertion
    from airlint.rules.air import check_suspended_predicate

    reported = set()
    for finding in check_suspended_predicate(ctx, predict_duration=True):
        reported.add(finding.end)
        yield finding
    for sentence in ctx.analysis.text.sentences:
        delimited = ((s, words, v) for s, words, v, _ in _insertions(sentence))
        for subject, inserted, verb in itertools.chain(
            delimited, restrictive_relative_insertion(sentence)
        ):
            if verb.end in reported:
                continue
            duration = sum(
                t.tts_seconds if t.tts_seconds is not None else token_seconds(t, engine)
                for t in inserted
            )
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
