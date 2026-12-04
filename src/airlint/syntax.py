"""Syntax-aware breathing (#8): where a reader inhales is a matter of syntax, not only commas.

Works on a parsed :class:`~airlint.phonetics.Text` (UD labels on every token) and adjusts the
pauses before the air-tank engine runs:

- **Clause commas (D9).** A comma whose right side starts a clause with its own predicate
  (a ``conj``/``parataxis`` predicate, or a repeated parallel subordinate clause «где…, где…»)
  gets a partial refill. A single subordinate clause right after its head keeps the comma tight
  (no refill): «Я знаю, что он придёт».
- **Unpunctuated inhale.** Before the verb group, after more than ``subject_breath_seconds`` of
  speech without a pause, a ``syntax`` pause is inserted («Решение о строительстве … города |
  было принято»). The boundary must close every constituent on its left, so it never falls
  inside a noun phrase or between a preposition and its noun.

Language-independent: only UD relations, parts of speech and features are used.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from airlint.engine import EngineConfig, phoneme_duration
from airlint.phonetics import Item, Pause, PauseKind, Sentence, Text, Token

PREDICATE_DEPS = frozenset({"conj", "parataxis"})
SUBORDINATE_DEPS = frozenset({"ccomp", "csubj", "advcl", "acl", "acl:relcl", "xcomp"})
VERB_GROUP_DEPS = frozenset({"aux", "aux:pass", "cop", "advmod", "obl", "discourse", "expl"})


# --- tree helpers ------------------------------------------------------------------------


class Tree:
    def __init__(self, tokens: Sequence[Token]) -> None:
        self.tokens = tokens
        self.children: list[list[int]] = [[] for _ in tokens]
        for i, t in enumerate(tokens):
            if t.head is not None and 0 <= t.head < len(tokens):
                self.children[t.head].append(i)
        self._subtree: dict[int, list[int]] = {}

    def subtree(self, i: int) -> list[int]:
        if i not in self._subtree:
            # Only cache the requested subtree. Caching every suffix of a long
            # dependency chain would materialise a quadratic number of indices.
            out = []
            pending = [i]
            while pending:
                node = pending.pop()
                out.append(node)
                pending.extend(self.children[node])
            self._subtree[i] = sorted(out)
        return self._subtree[i]

    def deps(self, i: int) -> set[str]:
        return {self.tokens[c].dep or "" for c in self.children[i]}

    def is_predicate(self, i: int) -> bool:
        t = self.tokens[i]
        finite = t.feats.get("VerbForm") == "Fin" or (t.pos == "VERB" and "Mood" in t.feats)
        return finite or bool(self.deps(i) & {"nsubj", "nsubj:pass", "cop"})

    def projective(self, i: int) -> bool:
        span = self.subtree(i)
        return span[-1] - span[0] + 1 == len(span)

    def clause_starting_at(self, r: int) -> int:
        """The highest ancestor of token ``r`` whose subtree starts at ``r``."""
        p = r
        while True:
            h = self.tokens[p].head
            if h is None or self.subtree(h)[0] != r:
                return p
            p = h


# --- clause commas (D9) --------------------------------------------------------------------


def _first_word(tree: Tree, i: int) -> str:
    return tree.tokens[tree.subtree(i)[0]].norm


def comma_refill(tree: Tree, left: int, right: int, params: dict[str, Any]) -> float | None:
    """Refill for the comma between tokens ``left`` and ``right``, or None to keep the default."""
    p = tree.clause_starting_at(right)
    t = tree.tokens[p]
    head = t.head
    if head is None or head > left:
        return None
    dep = t.dep or ""
    # The word list wins over the parse: «…, что делает его…» is a subordinate clause even when
    # the small model labels it conj/parataxis (#8 corpus check).
    word = tree.tokens[right].norm
    if dep in SUBORDINATE_DEPS or word in params["subordinators"]:
        # A repeated parallel subordinate clause («где…, где…») breathes; the first one is tight.
        siblings = [
            c
            for c in tree.children[head]
            if c != p
            and tree.tokens[c].dep == dep
            and tree.subtree(c)[-1] <= left
            and _first_word(tree, c) == _first_word(tree, p)
        ]
        if siblings:
            return float(params["clause_comma_refill"])
        return None  # tight comma: keeps the configured comma refill (none)
    if dep in PREDICATE_DEPS and tree.is_predicate(p) and tree.is_predicate(head):
        return float(params["clause_comma_refill"])  # two clauses, each with its own predicate
    return None


# --- unpunctuated inhale before the verb group ---------------------------------------------


def verb_group_start(tree: Tree, v: int, max_child: int) -> int:
    """First token of the verb group: the verb plus short left dependents (aux, cop, adverbs,
    one- or two-word obliques like «ещё раз»)."""
    j = v - 1
    while j >= 0:
        child = next((c for c in tree.children[v] if j in tree.subtree(c)), None)
        if child is None or child > v:
            break
        span = tree.subtree(child)
        if (
            (tree.tokens[child].dep or "") not in VERB_GROUP_DEPS
            or len(span) > max_child
            or span[-1] != j
            or not tree.projective(child)
        ):
            break
        j = span[0] - 1
    return j + 1


def joined_words(tree: Tree, right: int) -> bool:
    """Keep a clitic, bound verbal complement or nominal modifier with its head."""
    tokens = tree.tokens
    left = right - 1
    a, b = tokens[left], tokens[right]
    if a.end > b.start:
        return True
    if a.pos == "PART" and b.pos in {"AUX", "VERB"}:
        return True
    if a.feats.get("VerbForm") == "Inf" and a.dep == "xcomp" and a.head in {right, right + 1}:
        return True
    if (
        a.pos in {"NUM", "NOUN", "PROPN"}
        and b.pos in {"NOUN", "PROPN"}
        and (b.feats.get("Case") == "Gen" or a.dep in {"nummod", "nummod:gov"})
    ):
        return True
    if b.feats.get("VerbForm") == "Part" and b.dep == "acl" and b.head == left:
        return True
    if b.pos == "CCONJ" and b.head is not None:
        conjunct = tokens[b.head]
        if (
            conjunct.dep == "conj"
            and conjunct.pos in {"NOUN", "PROPN"}
            and tree.deps(b.head) <= {"cc"}
        ):
            return True
    return False


def _closed(tree: Tree, lo: int, boundary: int, v: int) -> bool:
    """Every token in [lo, boundary) attaches inside that range, to the verb, or above it."""
    ancestors = set()
    a: int | None = v
    while a is not None:
        ancestors.add(a)
        a = tree.tokens[a].head
    for i in range(lo, boundary):
        h = tree.tokens[i].head
        if h is None or lo <= h < boundary or h in ancestors:
            continue
        return False
    return tree.tokens[boundary - 1].pos != "ADP"


def _token_seconds(token: Token, cfg: EngineConfig) -> float:
    return token.estimated_seconds or sum(
        phoneme_duration(p, cfg, final=False) for p in token.phonemes
    )


def apply_to_sentence(sentence: Sentence, cfg: EngineConfig, params: dict[str, Any]) -> None:
    tokens = sentence.tokens
    if not tokens or all(t.dep is None for t in tokens):
        return
    tree = Tree(tokens)
    index = {id(t): i for i, t in enumerate(tokens)}

    # Clause commas.
    items = sentence.items
    seen_after_comma: set[str] = set()  # first words after earlier commas («где…, где…»)
    for k, item in enumerate(items):
        if not (isinstance(item, Pause) and item.kind is PauseKind.COMMA):
            continue
        left = next((index[id(x)] for x in reversed(items[:k]) if isinstance(x, Token)), None)
        right = next((index[id(x)] for x in items[k + 1 :] if isinstance(x, Token)), None)
        if left is None or right is None:
            continue
        refill = comma_refill(tree, left, right, params)
        first = tokens[right]
        head = first.head
        # A subordinate attached to the next predicate can reach to its left
        # across this comma, so its subtree does not start at the subject.
        if (
            head is not None
            and head > right
            and first.norm not in params["subordinators"]
            and first.dep in {"nsubj", "nsubj:pass"}
            and tokens[head].dep in PREDICATE_DEPS
            and tree.is_predicate(head)
        ):
            refill = float(params["clause_comma_refill"])
        if (
            first.dep == "mark"
            and head is not None
            and right + 1 < len(tokens)
            and tokens[right + 1].dep in {"nsubj", "nsubj:pass"}
            and any(
                c < left
                and tokens[c].dep == "mark"
                and tokens[c].norm == first.norm
                and tokens[c + 1].dep in {"nsubj", "nsubj:pass"}
                and tokens[c + 1].head == head
                for c in tree.children[head]
            )
        ):
            # The parser can attach both repeated markers («что она…, что она…»)
            # to a single shared predicate across an intervening nominal list.
            refill = float(params["clause_comma_refill"])
        word = tokens[right].norm
        if refill is None and word in params["parallel_subordinators"] and word in seen_after_comma:
            refill = float(params["clause_comma_refill"])  # repeated parallel subordinate (D9)
        seen_after_comma.add(word)
        if refill is not None:
            item.refill = refill
            item.optional = True  # allowed, taken only when the tank is low enough

    # Unpunctuated inhale points: before the verb group, or before a short dependent that
    # clings to it («… в Москве | мы обсуждали», not «… мы | обсуждали»).
    min_seconds = float(params["subject_breath_seconds"])
    max_child = int(params["verb_group_max_child"])
    cling = float(params["cling_seconds"])
    inserts: dict[int, int] = {}  # token index -> verb that opens there
    for v, _ in enumerate(tokens):
        if not tree.is_predicate(v):
            continue
        b = verb_group_start(tree, v, max_child)
        while b > 0:
            child = next(
                (c for c in tree.children[v] if c < v and tree.subtree(c)[-1] == b - 1), None
            )
            if child is None or not tree.projective(child):
                break
            span = tree.subtree(child)
            if sum(_token_seconds(tokens[i], cfg) for i in span) >= cling:
                break
            b = span[0]
        if b > 0 and not joined_words(tree, b):
            inserts[b] = v
    if not inserts:
        return
    out: list[Item] = []
    since_pause = 0.0
    run_start = 0  # token index where the current pause-free run begins
    position = 0
    for item in items:
        if isinstance(item, Pause):
            out.append(item)
            since_pause = 0.0
            run_start = position
            continue
        i = index[id(item)]
        v = inserts.get(i)
        if v is not None and since_pause > min_seconds and _closed(tree, run_start, i, v):
            prev = tokens[i - 1]
            out.append(Pause(PauseKind.SYNTAX, prev.end, prev.end, optional=True))
            since_pause = 0.0
            run_start = i
        out.append(item)
        since_pause += _token_seconds(item, cfg)
        position = i + 1
    sentence.items[:] = out


def apply(text: Text, cfg: EngineConfig, params: dict[str, Any]) -> Text:
    for sentence in text.sentences:
        apply_to_sentence(sentence, cfg, params)
    return text


def token_seconds(token: Token, cfg: EngineConfig) -> float:
    """Speech time of a token without phrase-final lengthening."""
    return _token_seconds(token, cfg)
