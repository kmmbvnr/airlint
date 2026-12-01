"""Spike for #2 / #19: compare Russian stress placers (and ё restoration) on a check set.

Input TSV columns: id, text, expected_stress [, categories, lemmas, notes].
Notation: `+` before the stressed vowel; `ё` counts as stressed without `+`; one-vowel words
have implied stress. A gold token may list alternatives separated by `/`; any of them counts.
A word is a hit if the accented word appears anywhere in the backend's output for the sentence.

Usage
    python -I stress_compare.py SET.tsv [silero] [ruaccent_turbo] [ruaccent_tiny]

Prints overall and per-category accuracy with Wilson 95% confidence intervals and the misses.
Requires: ruaccent (MIT) and/or silero-stress (MIT, torch). Models download on first use.
"""

import collections
import csv
import math
import re
import sys
import time

VOWELS = set("аеёиоуыэюя")
WORD = re.compile(r"[+А-Яа-яЁё-]+")


def norm(word: str) -> str:
    w = word.lower().strip("-")
    w = w.replace("+ё", "ё")
    if sum(ch in VOWELS for ch in w) == 1:  # one-vowel word: stress is implied
        w = w.replace("+", "")
    return w


def words(text: str) -> set:
    return {norm(w) for w in WORD.findall(text)}


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def load_ruaccent(size):
    def make():
        from ruaccent import RUAccent

        acc = RUAccent()
        acc.load(omograph_model_size=size, use_dictionary=True, tiny_mode=False)
        return acc.process_all

    return make


def load_silero():
    from silero_stress import load_accentor

    return load_accentor("ru")


BACKENDS = {"silero": load_silero, "ruaccent_turbo": load_ruaccent("turbo3.1"), "ruaccent_tiny": load_ruaccent("tiny2.1")}


def main():
    path = sys.argv[1]
    which = sys.argv[2:] or list(BACKENDS)
    rows = list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"))
    results = {}
    for name in which:
        t0 = time.perf_counter()
        fn = BACKENDS[name]()
        load = time.perf_counter() - t0
        fn(rows[0]["text"])  # warm-up
        t0 = time.perf_counter()
        outs = [fn(r["text"]) for r in rows]
        dt = time.perf_counter() - t0
        per_cat = collections.defaultdict(lambda: [0, 0])
        misses = []
        for r, out in zip(rows, outs):
            got = words(out)
            golds = r["expected_stress"].split()
            cats = (r.get("categories") or "").split() or ["all"] * len(golds)
            for g, c in zip(golds, cats):
                hit = any(norm(alt) in got for alt in g.split("/"))
                for key in (c, "ALL"):
                    per_cat[key][1] += 1
                    per_cat[key][0] += hit
                if not hit:
                    misses.append(f"{r['id']}:{g}({c})")
        results[name] = per_cat
        k, n = per_cat["ALL"]
        lo, hi = wilson(k, n)
        print(f"## {name}: {k}/{n} = {100 * k / n:.1f}% [95% CI {100 * lo:.1f}–{100 * hi:.1f}], "
              f"load {load:.1f}s, {len(rows) / dt:.0f} sentences/s")
        print("misses:", ", ".join(misses) or "none")
        print()
    cats = sorted({c for r in results.values() for c in r if c != "ALL"}) + ["ALL"]
    print("| category | n | " + " | ".join(which) + " |")
    print("|---|---|" + "---|" * len(which))
    for c in cats:
        n = next(iter(results.values()))[c][1]
        cells = []
        for name in which:
            k, nn = results[name][c]
            lo, hi = wilson(k, nn)
            cells.append(f"{100 * k / nn:.1f}% [{100 * lo:.0f}–{100 * hi:.0f}]")
        print(f"| {c} | {n} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
