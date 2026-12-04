"""Replay the predeclared development policies and scan the natural development paragraphs."""

import csv
import itertools
import json
from pathlib import Path

from airlint import REGISTRY, analyze_text, check_text, load_config
from airlint.phonetics import Token

ROOT = Path(__file__).parent
STOPS = {"P": "lip", "B": "lip", "T": "alveolar", "D": "alveolar", "K": "velar", "G": "velar"}
FRICATIVES = set("F V TH DH S Z SH ZH HH".split())


def edge(reading):
    return tuple(itertools.takewhile(lambda p: not p[-1].isdigit(), reading))


def policies(a, b):
    edges = {
        (edge(x[::-1])[::-1], edge(y))
        for x, y in itertools.product(a.pronunciations, b.pronunciations)
    }
    if not edges or any(not coda or not onset for coda, onset in edges):
        return "-", (False, False, False)
    seqs = [coda + onset for coda, onset in edges]

    def exception(s):
        return any(
            p in FRICATIVES
            and q in STOPS
            and r in STOPS
            and STOPS[q] != STOPS[r]
            and t in FRICATIVES
            for p, q, r, t in zip(s, s[1:], s[2:], s[3:], strict=False)
        )

    size = min(map(len, seqs))
    return "/".join(sorted(" ".join(coda) + " | " + " ".join(onset) for coda, onset in edges)), (
        size >= 6,
        size >= 5,
        all(len(s) >= 6 or (len(s) == 5 and exception(s)) for s in seqs),
    )


def boundaries(text):
    doc = analyze_text(text, lang="en").text
    for sentence in doc.sentences:
        for a, b in itertools.pairwise(sentence.items):
            if isinstance(a, Token) and isinstance(b, Token):
                yield text[a.start : b.end], policies(a, b)


def main():
    for row in csv.DictReader((ROOT / "controls.tsv").open(), delimiter="\t"):
        if row["split"] != "dev":
            continue
        text, span = row["text"], row["span"]
        result = dict(boundaries(text)).get(span, ("-", (False, False, False)))
        actual = []
        for b in ("rules", "tts"):
            cfg = load_config(
                known_rules=set(REGISTRY), overrides={"lang": "en", "duration_backend": b}
            )
            actual.append(
                [
                    text[d.start : d.end]
                    for d in check_text(text, config=cfg)
                    if d.rule_id == "ART001"
                ]
            )
        print(row["judgment"], span, result, actual)
    for neutral in ("risked flooding", "risked frostbite"):
        print("published", neutral, dict(boundaries(neutral))[neutral])
    counts = [0, 0, 0]
    for line in Path("corpus/en-read-aloud/dev.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["kind"] != "human":
            continue
        for span, (_, hits) in boundaries(row["text"]):
            for i, hit in enumerate(hits):
                counts[i] += hit
            if hits[1] and not hits[0]:
                print("natural", row["id"], span, hits)
    print("Natural counts", counts)


if __name__ == "__main__":
    main()
