"""Throughput of the Russian level-1 phonetic pipeline (#5).

Usage:
    OMP_NUM_THREADS=1 uv run python scripts/bench_phonetics.py [ruaccent|silero]

With spaCy and its ru_core_news_sm model available (the parser lands in #8), it also
reports the rate including a dependency parse. Without installing them into the project:
    OMP_NUM_THREADS=1 uv run --with spacy --with <ru_core_news_sm 3.8.0 wheel URL> \\
        python scripts/bench_phonetics.py ruaccent
The wheel URL is on https://github.com/explosion/spacy-models/releases (ru_core_news_sm-3.8.0).
"""

import csv
import itertools
import sys
import time
from pathlib import Path

from airlint.lang import get_backend

CHECKSET = Path(__file__).resolve().parent.parent / "docs" / "research" / "spikes" / "checkset.tsv"
N_TEXTS = 400


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else "ruaccent"
    with CHECKSET.open(encoding="utf-8") as f:
        texts = [r["text"] for r in csv.DictReader((x for x in f if x[0] != "#"), delimiter="\t")]
    backend = get_backend("ru", stress_backend=name)
    backend.analyze(texts[0])  # load models, warm up
    batch = list(itertools.islice(itertools.cycle(texts), N_TEXTS))

    t0 = time.perf_counter()
    docs = [backend.analyze(t) for t in batch]
    elapsed = time.perf_counter() - t0
    n = sum(1 for d in docs for _ in d.sentences)
    print(f"{name}: {n} sentences, pipeline {n / elapsed:.0f} sentences/s")

    try:
        import spacy
        from spacy.tokens import Doc
    except ImportError:
        print("spaCy not installed: parse not measured")
        return
    nlp = spacy.load("ru_core_news_sm")
    t0 = time.perf_counter()
    for d in docs:
        for s in d.sentences:
            nlp(Doc(nlp.vocab, words=[t.text for t in s.tokens] or ["."]))
    parse = time.perf_counter() - t0
    print(f"{name}: pipeline + spaCy parse {n / (elapsed + parse):.0f} sentences/s")


if __name__ == "__main__":
    main()
