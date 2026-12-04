"""English dependency syntax with an explicitly installed, offline spaCy pipeline."""

from __future__ import annotations

import gzip
import json
from functools import lru_cache
from importlib.resources import files
from importlib.util import find_spec

from airlint import models
from airlint.engine import EngineConfig
from airlint.phonetics import Pause, PauseKind, Sentence, Text
from airlint.syntax import Tree, token_seconds, verb_group_start


@lru_cache(maxsize=1)
def _load(location: str):
    import spacy

    try:
        return spacy.load(location, exclude=["ner", "senter"])
    except (OSError, ValueError):
        return None


def _parser():
    path = models.model_path("spacy-en-core-web-sm")
    if path.is_dir():
        return _load(str(path))
    if find_spec("en_core_web_sm"):
        return _load("en_core_web_sm")
    return None


# Map the English model's Stanford-style labels to the UD relations used by the
# shared breath and insertion checks. Prepositions otherwise keep their original trees.
_RELATIONS = {"relcl": "acl:relcl", "nsubjpass": "nsubj:pass", "auxpass": "aux:pass"}


def _annotate(nlp, sentence: Sentence, source: str) -> None:
    """Keep the spoken tokens' indices and include source punctuation in the parse."""
    from spacy.tokens import Doc

    tokens = sentence.tokens
    if not tokens:
        return
    words = []
    word_indices = {}
    end = sentence.start
    for index, token in enumerate(tokens):
        gap = source[end : token.start].strip()
        if gap:
            words.extend(t.text for t in nlp.tokenizer(gap) if not t.is_space)
        word_indices[len(words)] = index
        words.append(token.norm if token.expanded else token.text)
        end = token.end
    tail = source[end : sentence.end].strip()
    if tail:
        words.extend(t.text for t in nlp.tokenizer(tail) if not t.is_space)
    doc = nlp(Doc(nlp.vocab, words=words))
    for i, j in word_indices.items():
        node = doc[i]
        token = tokens[j]
        head = node.head
        while head.i not in word_indices and head.head != head:
            head = head.head
        token.head = word_indices.get(head.i) if head.i != i else None
        token.pos = node.pos_
        token.lemma = node.lemma_
        token.dep = _RELATIONS.get(node.dep_, node.dep_.lower())
        token.feats = node.morph.to_dict()
        # "after reviewing the invoices" is prep+pcomp in this model and a
        # temporal clausal modifier for the shared insertion rule.
        if token.dep == "prep" and any(c.dep_ == "pcomp" for c in node.children):
            token.dep = "advcl"


def prepositional_asides(sentence: Sentence):
    """Complete prepositional subtrees set off between a subject and its predicate."""
    tokens = sentence.tokens
    if not any(t.dep == "prep" for t in tokens):
        return
    tree = Tree(tokens)
    # Keep source punctuation, ignoring any pauses inferred by the breath model.
    items = [i for i in sentence.items if not isinstance(i, Pause) or i.kind != PauseKind.SYNTAX]
    positions = {id(item): index for index, item in enumerate(items)}
    for s, subject in enumerate(tokens):
        v = subject.head
        if subject.dep not in {"nsubj", "nsubj:pass"} or v is None or v <= s:
            continue
        if not tree.is_predicate(v):
            continue
        for child in tree.children[s] + tree.children[v]:
            if tokens[child].dep != "prep" or tokens[child].pos != "ADP":
                continue
            span = tree.subtree(child)
            first, last = span[0], span[-1]
            if not (s < first <= last < v and tree.projective(child)):
                continue
            before = items[positions[id(tokens[first])] - 1]
            after = items[positions[id(tokens[last])] + 1]
            if (
                isinstance(before, Pause)
                and isinstance(after, Pause)
                and before.kind == after.kind
                and before.kind in {PauseKind.COMMA, PauseKind.DASH}
            ):
                yield subject, tokens[first : last + 1], tokens[v], after


@lru_cache(maxsize=1)
def _subject_frames() -> dict[str, frozenset[str]]:
    """WordNet noun classes and intransitive frames, built by build_english_subject_frames.py."""
    with (
        files(__package__).joinpath("subject-frames.json.gz").open("rb") as stream,
        gzip.open(stream, "rt", encoding="utf-8") as data,
    ):
        return {key: frozenset(lemmas) for key, lemmas in json.load(data).items()}


def restrictive_relative_insertion(sentence: Sentence):
    """Recover a stranded nominal root in 'the author who … before the storm resigned'."""
    tokens = sentence.tokens
    if not tokens or tokens[-1].dep != "advcl":
        return
    verb = tokens[-1]
    if verb.feats.get("VerbForm") != "Fin" or verb.head is None:
        return
    relative = tokens[verb.head]
    if relative.dep != "acl:relcl" or relative.head is None:
        return
    s = relative.head
    subject = tokens[s]
    if (
        subject.head is not None
        or subject.pos not in {"NOUN", "PROPN"}
        or s + 1 >= verb.head
        or tokens[s + 1].norm not in {"who", "whose"}
        or any(isinstance(i, Pause) and subject.end <= i.start < verb.start for i in sentence.items)
    ):
        return
    cues = _subject_frames()
    if subject.lemma not in cues["person"] or verb.lemma not in cues["personal_predicate"]:
        return
    tree = Tree(tokens)
    v = len(tokens) - 1
    if tree.subtree(verb.head) != list(range(s + 1, len(tokens))):
        return
    if not tree.deps(verb.head) & {"nsubj", "nsubj:pass"}:
        return
    # Reject a new subordinate subject (e.g. "before the mayor resigned") and
    # a phrase merely containing an event ("before the flood victims resigned").
    if tree.deps(v) - {"mark", "nsubj", "advmod"}:
        return
    markers = [i for i in tree.children[v] if tokens[i].dep == "mark"]
    subjects = [i for i in tree.children[v] if tokens[i].dep == "nsubj"]
    if len(markers) != 1 or len(subjects) != 1:
        return
    marker, event = markers[0], subjects[0]
    if not (
        verb.head < marker < event < v
        and tokens[marker].norm in {"after", "before", "since"}
        and tokens[event].lemma in cues["event"]
        and tokens[event].pos == "NOUN"
        and tree.deps(event) <= {"det", "amod"}
    ):
        return
    # The temporal noun phrase belongs to the relative. A following adverb such as
    # "finally" belongs to the main verb and does not count as inserted speech.
    end = tree.subtree(event)[-1] + 1
    yield subject, tokens[s + 1 : end], verb


def _clause_ends(sentence: Sentence, tree: Tree, settings) -> None:
    """Allow a breath after a fronted or parenthetical clause, and between clauses."""
    tokens = tree.tokens
    ends = set()
    for i, token in enumerate(tokens):
        if token.dep in {"advcl", "acl", "acl:relcl", "appos"} and tree.projective(i):
            last = tree.subtree(i)[-1]
            governor = token.head
            if governor is not None and token.dep in {"acl", "acl:relcl", "appos"}:
                governor = tokens[governor].head
            if governor is not None and last < governor:
                ends.add(tokens[last].end)
        if (
            token.dep == "conj"
            and tree.deps(i) & {"nsubj", "nsubj:pass"}
            and token.head is not None
        ):
            # spaCy attaches "and" to the preceding clause in "we spoke, and they left".
            first = tree.subtree(i)[0]
            if first >= 2 and tokens[first - 1].pos == "CCONJ" and tree.is_predicate(token.head):
                ends.add(tokens[first - 2].end)
    previous = None
    for item in sentence.items:
        if isinstance(item, Pause):
            if item.kind is PauseKind.COMMA and previous in ends:
                item.optional = True
                item.refill = settings["clause_comma_refill"]
            previous = None
        else:
            previous = item.end


def _subject_breaks(sentence: Sentence, tree: Tree, engine: EngineConfig, settings: dict) -> None:
    """Optional break after a complete, substantial subject, before the verb group."""
    starts = set()
    for i, subject in enumerate(tree.tokens):
        verb = subject.head
        if subject.dep not in {"nsubj", "nsubj:pass"} or verb is None or verb <= i:
            continue
        span = tree.subtree(i)
        if not tree.projective(i):
            continue
        start = verb_group_start(tree, verb, settings["verb_group_max_child"])
        if span[-1] + 1 != start:
            continue
        if sum(token_seconds(tree.tokens[j], engine) for j in span) >= settings["cling_seconds"]:
            starts.add(id(tree.tokens[start]))
    if not starts:
        return
    items = []
    seconds = 0.0
    end = sentence.start
    for item in sentence.items:
        if isinstance(item, Pause):
            seconds = 0.0
        else:
            if id(item) in starts and seconds > settings["subject_breath_seconds"]:
                items.append(Pause(PauseKind.SYNTAX, end, end, optional=True))
                seconds = 0.0
            seconds += token_seconds(item, engine)
        end = item.end
        items.append(item)
    sentence.items[:] = items


def parse(text: Text) -> bool:
    """Attach dependencies when the model is installed; report whether it was available."""
    nlp = _parser()
    if nlp is None:
        return False
    for sentence in text.sentences:
        _annotate(nlp, sentence, text.text)
    return True


def apply(text: Text, engine: EngineConfig, settings: dict) -> bool:
    if not parse(text):
        return False
    for sentence in text.sentences:
        if sentence.tokens:
            tree = Tree(sentence.tokens)
            _clause_ends(sentence, tree, settings)
            _subject_breaks(sentence, tree, engine, settings)
    return True
