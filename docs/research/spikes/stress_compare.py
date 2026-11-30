"""Spike for #2: compare Russian stress placers (and ё restoration) on checkset.tsv.

Output notation: `+` before the stressed vowel; `ё` counts as stressed without `+`.
A word from `expected_stress` is a hit if the same accented word appears in the output.

Usage
    python -I stress_compare.py checkset.tsv [ruaccent] [silero]

Requires: ruaccent (MIT, ONNX models from HF `ruaccent/accentuator`),
silero-stress (MIT, torch). Models are downloaded on first use.
"""

import csv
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


def load_ruaccent():
    from ruaccent import RUAccent

    acc = RUAccent()
    acc.load(omograph_model_size="turbo3.1", use_dictionary=True, tiny_mode=False)
    return acc.process_all


def load_silero():
    from silero_stress import load_accentor

    acc = load_accentor("ru")
    return acc


def main():
    path = sys.argv[1]
    which = sys.argv[2:] or ["ruaccent", "silero"]
    rows = list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"))
    loaders = {"ruaccent": load_ruaccent, "silero": load_silero}
    for name in which:
        t0 = time.perf_counter()
        fn = loaders[name]()
        t_load = time.perf_counter() - t0
        fn(rows[0]["text"])  # warm-up
        hits = total = 0
        misses = []
        t0 = time.perf_counter()
        outs = [fn(r["text"]) for r in rows]
        dt = time.perf_counter() - t0
        for r, out in zip(rows, outs):
            got = words(out)
            for exp in r["expected_stress"].split():
                total += 1
                if norm(exp) in got:
                    hits += 1
                else:
                    misses.append((r["id"], exp))
        print(f"## {name}: {hits}/{total} words correct ({100 * hits / total:.0f}%), "
              f"load {t_load:.1f}s, {len(rows) / dt:.1f} sentences/s")
        for r, out in zip(rows, outs):
            print(f"{r['id']}\t{out}")
        print("misses:", ", ".join(f"{i}:{w}" for i, w in misses) or "none")
        print()


if __name__ == "__main__":
    main()
