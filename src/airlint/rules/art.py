"""Articulation rules (#9): consonant clusters, repeated onsets and sibilants, stress rhythm.

They work on phonemes after assimilation (the G2P junction pass), on **phrases** (tokens
spoken without a pause) and on **phonological words**: a vowelless proclitic (в, с, к) is
part of the next word (decision D2), so «в страну» is one word with an in-word /fstr/.
"""

from __future__ import annotations

import itertools
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from airlint.diagnostics import Diagnostic
from airlint.phonetics import Pause, PauseKind, Phoneme, PhonemeClass, Sentence, Syllable, Token
from airlint.rules.registry import REGISTRY, Rule, register

if TYPE_CHECKING:
    from airlint.linter import LintContext

SIBILANT_PLACE = {
    **dict.fromkeys(("s", "z", "ts", "dz"), "dental"),
    **dict.fromkeys(("ʂ", "ʐ"), "retroflex"),
    **dict.fromkeys(("ɕ", "ʑ", "tɕ", "dʑ"), "palatal"),
}
SONORANTS = frozenset({PhonemeClass.NASAL, PhonemeClass.LIQUID})


def base_symbol(p: Phoneme) -> str:
    return p.symbol.removesuffix("ː").removesuffix("ʲ")


def sibilant_place(p: Phoneme) -> str | None:
    return None if p.is_vowel else SIBILANT_PLACE.get(base_symbol(p))


@dataclass(slots=True)
class PWord:
    """A phonological word: a token plus any vowelless proclitics before it."""

    tokens: list[Token]

    @property
    def start(self) -> int:
        return self.tokens[0].start

    @property
    def end(self) -> int:
        return self.tokens[-1].end

    @property
    def phonemes(self) -> list[Phoneme]:
        return [p for t in self.tokens for p in t.phonemes]

    @property
    def head(self) -> Token:
        return self.tokens[-1]


def _vowelless(token: Token) -> bool:
    return bool(token.phonemes) and not any(p.is_vowel for p in token.phonemes)


def phrases(sentence: Sentence) -> Iterator[list[Token]]:
    """Runs of tokens with no pause between them.

    Expanded tokens (numbers, dates, Latin, symbols) also break a run: their spoken form is a
    guess (no case agreement), and the writer cannot fix how «22.12» sounds anyway.
    """
    run: list[Token] = []
    for item in sentence.items:
        if isinstance(item, Token) and not item.expanded:
            if item.phonemes:
                run.append(item)
        elif isinstance(item, Pause) and item.kind is PauseKind.SYNTAX:
            continue  # an inserted inhale point (#8) is not a pause in the text
        elif run:
            yield run
            run = []
    if run:
        yield run


def phonological_words(tokens: list[Token]) -> list[PWord]:
    words: list[PWord] = []
    pending: list[Token] = []
    for token in tokens:
        if _vowelless(token) and token.is_function_word:
            pending.append(token)
            continue
        words.append(PWord([*pending, token]))
        pending = []
    if pending:  # a proclitic before a pause: keep it as its own word
        words.append(PWord(pending))
    return words


def _quote(ctx: LintContext, start: int, end: int, limit: int = 60) -> str:
    text = " ".join(ctx.source.text[start:end].split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _accented_quote(ctx: LintContext, run: list[Token]) -> str:
    start, end = run[0].start, run[-1].end
    offsets = {t.start + i for t in run for i in (*t.secondary_stresses, t.stress) if i is not None}
    return "".join(
        ch + ("́" if i in offsets and ch.lower() != "ё" else "")
        for i, ch in enumerate(ctx.source.text[start:end], start)
    )


def _ipa(phonemes: list[Phoneme]) -> str:
    return "".join(p.symbol for p in phonemes)


# --- ART001 consonant-cluster -------------------------------------------------------------


def cluster_score(run: list[Phoneme], params: dict) -> float:
    """Weighted difficulty of a consonant run (decision D1)."""
    score = 0.0
    for i, p in enumerate(run):
        if sibilant_place(p):
            w = params["weight_sibilant"]
        elif p.cls in SONORANTS:
            w = params["weight_sonorant"]
        else:
            w = params["weight_obstruent"]
        if p.symbol.endswith("ː"):
            w *= params["long_factor"]
        score += w
        if i:
            a, b = sibilant_place(run[i - 1]), sibilant_place(p)
            if a and b and a != b:
                score += params["place_change"]
    return score


def _consonant(p: Phoneme) -> bool:
    return not p.is_vowel and p.cls is not PhonemeClass.GLIDE  # glides end a cluster


def _tail(phonemes: list[Phoneme]) -> list[Phoneme]:
    out: list[Phoneme] = []
    for p in reversed(phonemes):
        if not _consonant(p):
            break
        out.append(p)
    return out[::-1]


def _head(phonemes: list[Phoneme]) -> list[Phoneme]:
    out: list[Phoneme] = []
    for p in phonemes:
        if not _consonant(p):
            break
        out.append(p)
    return out


def _inner_clusters(phonemes: list[Phoneme]) -> Iterator[list[Phoneme]]:
    run: list[Phoneme] = []
    for p in [*phonemes, None]:
        if p is not None and _consonant(p):
            run.append(p)
        elif run:
            yield run
            run = []


def check_consonant_cluster(ctx: LintContext) -> Iterator[Diagnostic]:
    params = ctx.params
    for sentence in ctx.analysis.text.sentences:
        for phrase in phrases(sentence):
            words = phonological_words(phrase)
            for left, right in itertools.pairwise(words):
                tail, head = _tail(left.phonemes), _head(right.phonemes)
                if not tail or not head:
                    continue
                score = cluster_score(tail + head, params)
                if score >= params["junction_threshold"]:
                    yield ctx.diagnostic(
                        left.start,
                        right.end,
                        f"Hard junction: {len(tail) + len(head)} consonants in "
                        f"«{ctx.source.text[tail[0].start : head[-1].end]}» /{_ipa(tail + head)}/ "
                        f"in «{_quote(ctx, left.start, right.end)}». "
                        "Reorder the words or insert a word beginning with a vowel.",
                        {"score": round(score, 2), "phonemes": _ipa(tail + head)},
                    )
            for word in words:
                for run in _inner_clusters(word.phonemes):
                    score = cluster_score(run, params)
                    if score >= params["in_word_threshold"]:
                        yield ctx.diagnostic(
                            word.start,
                            word.end,
                            f"Hard cluster: {len(run)} consonants in "
                            f"«{ctx.source.text[run[0].start : run[-1].end]}» /{_ipa(run)}/ "
                            f"in «{_quote(ctx, word.start, word.end)}». Try a synonym.",
                            {"score": round(score, 2), "phonemes": _ipa(run)},
                        )


# --- ART002 consonant-repeat --------------------------------------------------------------


def _onset(word: PWord) -> str | None:
    """Onset of the host word: «в удобное» starts with a vowel, «с вашей» with /v/."""
    first = word.head.phonemes[0] if word.head.phonemes else None
    if first is None or first.is_vowel or first.cls is PhonemeClass.GLIDE:
        return None
    return base_symbol(first)


def _merge(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for s, e in sorted(spans):
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(e, merged[-1][1]))
        else:
            merged.append((s, e))
    return merged


def _onset_repeats(ctx: LintContext, sentence: Sentence) -> Iterator[Diagnostic]:
    """Consecutive content words with the same onset: «процесс производства продуктов».

    Function words in between (на, и, для) neither count nor break the run; a pause does.
    """
    for phrase in phrases(sentence):
        yield from _onset_run(ctx, phrase)


def _onset_run(ctx: LintContext, phrase: list[Token]) -> Iterator[Diagnostic]:
    need = int(ctx.params["min_onset_run"])
    words = [
        w for w in phonological_words(phrase) if not w.head.is_function_word and w.head.syllables
    ]
    run: list[PWord] = []
    for w in [*words, None]:
        if w is not None and run and _onset(w) is not None and _onset(w) == _onset(run[-1]):
            run.append(w)
            continue
        if len(run) >= need:
            start, end, onset = run[0].start, run[-1].end, _onset(run[0])
            yield ctx.diagnostic(
                start,
                end,
                f"Repeated onset: {len(run)} words begin with "
                f"«{', '.join(w.head.text[0] for w in run)}» /{onset}/ "
                f"in «{_quote(ctx, start, end)}». Try replacing one of the words.",
                {"onset": onset, "count": len(run)},
            )
        run = [w] if w is not None else []


def _sibilant_runs(ctx: LintContext, sentence: Sentence) -> Iterator[Diagnostic]:
    window = int(ctx.params["sibilant_window"])
    need = int(ctx.params["min_sibilants"])
    need_changes = int(ctx.params["min_place_changes"])
    for phrase in phrases(sentence):  # a pause breaks the run
        yield from _sibilant_run(ctx, phrase, window, need, need_changes)


def _sibilant_run(
    ctx: LintContext, phrase: list[Token], window: int, need: int, need_changes: int
) -> Iterator[Diagnostic]:
    syllables: list[Syllable] = [
        s for t in phrase for s in t.syllables if any(p.is_vowel for p in s.phonemes)
    ]
    spans: list[tuple[int, int]] = []
    for i in range(len(syllables)):
        chunk = syllables[i : i + window]
        sib = [p for s in chunk for p in s.phonemes if sibilant_place(p)]
        places = [sibilant_place(p) for p in sib]
        changes = sum(1 for a, b in itertools.pairwise(places) if a != b)
        if len(sib) >= need and changes >= need_changes:
            spans.append((sib[0].start, sib[-1].end))
    for start, end in _merge(spans):
        # Widen to whole words for a readable quote.
        words = [t for t in phrase if t.start < end and start < t.end]
        start, end = words[0].start, words[-1].end
        sib = [p for t in words for p in t.phonemes if sibilant_place(p)]
        yield ctx.diagnostic(
            start,
            end,
            f"Sibilant run: {len(sib)} hissing sounds "
            f"({', '.join(ctx.source.text[p.start : p.end] for p in sib)}) "
            f"/{_ipa(sib)}/ in «{_quote(ctx, start, end)}». Try replacing one of the words.",
            {"sibilants": len(sib)},
        )


def _liquid_alternations(ctx: LintContext, phrase: list[Token]) -> Iterator[Diagnostic]:
    # Follow the research window from vowel to vowel across spoken word boundaries.
    # Retain the first liquid and distinct obstruents in each interval.
    intervals = []
    liquid = None
    anchors = set()
    for token in phrase:
        for phone in token.phonemes:
            if phone.is_vowel:
                intervals.append((liquid, anchors))
                liquid, anchors = None, set()
            elif phone.cls is PhonemeClass.LIQUID:
                if liquid is None:
                    liquid = (base_symbol(phone), token)
            elif phone.cls not in SONORANTS and phone.cls is not PhonemeClass.GLIDE:
                # The research anchor inventory excludes Russian в.
                symbol = base_symbol(phone)
                if symbol != "v":
                    anchors.add(symbol)
    if intervals and (liquid or anchors):
        prev, obs = intervals[-1]
        intervals[-1] = (prev or liquid, obs | anchors)
    spans = []
    window = int(ctx.params["liquid_alternation_window"])
    for i in range(len(intervals)):
        voiced = [(liq, obs) for liq, obs in intervals[i : i + window] if liq]
        common = Counter(a for _, obs in voiced for a in obs)
        if max(common.values(), default=0) < 3:
            continue
        changes = sum(a[0] != b[0] for (a, _), (b, _) in itertools.pairwise(voiced))
        if changes >= ctx.params["liquid_alternation_min_switches"]:
            spans.append((voiced[0][0][1].start, voiced[-1][0][1].end))
    for start, end in _merge(spans):
        yield ctx.diagnostic(
            start,
            end,
            f"Alternating р and л around a repeated consonant in «{_quote(ctx, start, end)}». "
            "Try replacing one of the words.",
            {"liquid_alternation": True},
        )


def check_consonant_repeat(ctx: LintContext) -> Iterator[Diagnostic]:
    for sentence in ctx.analysis.text.sentences:
        yield from _onset_repeats(ctx, sentence)
        yield from _sibilant_runs(ctx, sentence)
        for phrase in phrases(sentence):
            yield from _liquid_alternations(ctx, phrase)


# --- ART003 stress-rhythm -----------------------------------------------------------------


def _rhythm(
    phrase: list[Token], weak_function_words: bool, chain_weak: frozenset[str] = frozenset()
) -> list[tuple[Token, bool]]:
    """(token, stressed) per voiced syllable of a phrase.

    A monosyllabic function word (как, что, вот) leans on its neighbour and counts as
    unstressed when ``weak_function_words`` is on. Words in ``chain_weak`` (pronouns,
    possessives, particles; decision D13) count as unstressed too.
    """
    out: list[tuple[Token, bool]] = []
    for t in phrase:
        voiced = [s for s in t.syllables if any(p.is_vowel for p in s.phonemes)]
        weak = (weak_function_words and t.is_function_word and len(voiced) == 1) or (
            t.norm in chain_weak
        )
        out.extend((t, s.stressed and not weak) for s in voiced)
    return out


def check_stress_rhythm(ctx: LintContext) -> Iterator[Diagnostic]:
    chain_len = int(ctx.params["clash_chain"])
    max_run = int(ctx.params["max_unstressed_run"])
    weak = bool(ctx.params["weak_function_words"])
    chain_weak = frozenset(ctx.params["chain_weak_words"])
    for sentence in ctx.analysis.text.sentences:
        for phrase in phrases(sentence):
            for uncertain, group in itertools.groupby(
                phrase, key=lambda t: t.stress_unknown or t.stress_guessed
            ):
                if uncertain:
                    continue
                tokens = list(group)
                yield from _runs(
                    ctx, _rhythm(tokens, weak, chain_weak), stressed=True, minimum=chain_len
                )
                yield from _runs(ctx, _rhythm(tokens, weak), stressed=False, minimum=max_run)


def _runs(
    ctx: LintContext, syllables: list[tuple[Token, bool]], *, stressed: bool, minimum: int
) -> Iterator[Diagnostic]:
    run: list[Token] = []  # the token of each syllable in the run
    for item in [*syllables, None]:
        if item is not None and item[1] == stressed:
            run.append(item[0])
            continue
        if len(run) >= minimum:
            start, end = run[0].start, run[-1].end  # whole words, for a readable quote
            what = "Stress clash" if stressed else "Long unstressed stretch"
            kind = "stressed" if stressed else "unstressed"
            yield ctx.diagnostic(
                start,
                end,
                f"{what}: {len(run)} {kind} syllables in a row in «{_accented_quote(ctx, run)}». "
                "Try changing the word order or replacing a word to vary the stresses.",
                {"run": len(run), "stressed": stressed},
            )
        run = []


for _rule_id, _check in (
    ("ART001", check_consonant_cluster),
    ("ART002", check_consonant_repeat),
    ("ART003", check_stress_rhythm),
):
    _old = REGISTRY[_rule_id]
    register(
        Rule(_old.id, _old.name, _old.default_severity, _old.summary.split(" (#")[0], _check),
        replace=True,
    )
