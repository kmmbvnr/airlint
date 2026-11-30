"""Spike for #2 (notes for #8): how spaCy ru_core_news_sm parses tight commas and suspended predicates.

Prints each token's relation and head, then for every subject the distance from the
subject's left subtree edge and from the subject head to its predicate.

Usage: python -I syntax_notes.py
"""

import spacy

SENTENCES = [
    "Директор, который вчера подписал приказ, уехал в командировку.",
    "Он сказал, что придёт завтра, если не будет дождя.",
    "Подготовленный специалистами по информационной безопасности отчёт, содержащий рекомендации, "
    "был представлен руководству.",
]

nlp = spacy.load("ru_core_news_sm")
for text in SENTENCES:
    doc = nlp(text)
    print(text)
    print("  ", " ".join(f"{w.text}/{w.dep_}->{w.head.i}" for w in doc))
    for w in doc:
        if w.dep_.startswith("nsubj"):
            print(f"   subject {w.text!r} -> {w.head.text!r}: head distance {abs(w.head.i - w.i)} tokens, "
                  f"left-edge distance {w.head.i - w.left_edge.i} tokens (left edge {w.left_edge.text!r})")
