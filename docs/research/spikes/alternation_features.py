"""Spike for #51: alternation features for tongue-twister detection (ART002 extension prototype).

Motivation (Goldstein et al. 2007, Cognition 103): errors in tongue twisters come from
alternating similar gestures around repeated material, not from the raw number of
difficult sounds. Two features are tested on orthography, which is close enough to phonology
for Russian consonants. This is a prototype; the real rule would use the G2P output.

1. sibilant_switches: split the text into syllables (each vowel plus the consonants
   before it). Walk a run of consecutive syllables whose onset contains a sibilant, and count
   the switches between dental {с з ц} and post-alveolar {ш ж щ ч} place. The score is the
   largest number of switches in one run. A non-sibilant onset breaks the run.
2. liquid_switches: in a window of N consecutive syllables, take the onsets that are an
   obstruent + liquid cluster (кр, кл, гр, пл ...) or a bare liquid after a repeated anchor
   consonant, and count the р<->л switches. The score is the maximum over windows.

Usage: python -I alternation_features.py   (prints scores for twisters vs corpus literary texts)
"""

import re
import statistics
from pathlib import Path

VOW = "аеёиоуыэюя"
DENT, POST = set("сзц"), set("шжщч")
LIQ = set("рл")


def syllable_onsets(text):
    """Onset = consonant letters between the previous vowel and this vowel (word gaps ignored)."""
    letters = re.sub(r"[^а-яё]", "", text.lower().replace("ь", "").replace("ъ", ""))
    onsets, cur = [], ""
    for ch in letters:
        if ch in VOW:
            onsets.append(cur)
            cur = ""
        else:
            cur += ch
    return onsets


def sibilant_switches(text):
    best = run_switches = 0
    prev = None
    for on in syllable_onsets(text):
        places = [("d" if c in DENT else "p") for c in on if c in DENT | POST]
        if not places:
            prev, run_switches = None, 0
            continue
        for p in places:
            if prev is not None and p != prev:
                run_switches += 1
            prev = p
        best = max(best, run_switches)
    return best


def liquid_switches(text, window=6):
    seq = []  # liquid seen in each syllable onset (or None)
    for on in syllable_onsets(text):
        liq = [c for c in on if c in LIQ]
        seq.append(liq[-1] if liq else None)
    best = 0
    for i in range(len(seq)):
        w = [x for x in seq[i:i + window] if x]
        sw = sum(1 for a, b in zip(w, w[1:]) if a != b)
        best = max(best, sw)
    return best


def anchored_liquid_switches(text, window=6, min_anchor=3):
    """Like liquid_switches, but only count windows where liquid-bearing syllables share one
    anchor obstruent (the same consonant letter in >= min_anchor of them), as in кр/кл/кар/кор."""
    letters = re.sub(r"[^а-яё]", "", text.lower().replace("ь", "").replace("ъ", ""))
    sylls, cur = [], ""
    for ch in letters:  # syllable = onset + vowel + following consonants up to next onset
        cur += ch
        if ch in VOW:
            sylls.append(cur)
            cur = ""
    if cur and sylls:
        sylls[-1] += cur
    items = []
    for sy in sylls:
        liq = [c for c in sy if c in LIQ]
        obs = [c for c in sy if c not in VOW and c not in LIQ and c not in "ймнв"]
        items.append((liq[0] if liq else None, set(obs)))
    best = 0
    for i in range(len(items)):
        w = [x for x in items[i:i + window] if x[0]]
        if len(w) < 3:
            continue
        counts = {}
        for _, obs in w:
            for o in obs:
                counts[o] = counts.get(o, 0) + 1
        if not counts or max(counts.values()) < min_anchor:
            continue
        sw = sum(1 for a, b in zip(w, w[1:]) if a[0] != b[0])
        best = max(best, sw)
    return best


TWISTERS = {
    "sasha": "Шла Саша по шоссе и сосала сушку.",
    "myshata": "Шесть мышат в камышах шуршат.",
    "karl": "Карл у Клары украл кораллы, а Клара у Карла украла кларнет.",
    "korabli": "Корабли лавировали, лавировали, да не вылавировали.",
    "dvor": "На дворе трава, на траве дрова.",
    "greka": "Ехал Грека через реку, видит Грека — в реке рак.",
    "osip": "Осип охрип, Архип осип.",
    "pokupki": "Расскажите про покупки.",
    "kolpak": "Сшит колпак не по-колпаковски, вылит колокол не по-колоколовски.",
    "shishki": "Саша шапкой шишку сшиб.",
}
CHEKHOV_FP = {
    "chekhov_vizg": "Слышен собачий визг.",
    "chekhov_glaza": "Он смотрел слезящихся глазах на огонь.",
}


def corpus_scores():
    root = Path(__file__).resolve().parents[3] / "corpus" / "human" / "literary"
    out = []
    for f in sorted(root.glob("*.txt")):
        for sent in re.split(r"(?<=[.!?…])\s+", f.read_text(encoding="utf-8")):
            if len(sent) > 10:
                out.append((f.stem, sent, sibilant_switches(sent), liquid_switches(sent),
                            anchored_liquid_switches(sent)))
    return out


def main():
    print("text\tsibilant_switches\tliquid_switches\tanchored_liquid_switches")
    for k, t in {**TWISTERS, **CHEKHOV_FP}.items():
        print(f"{k}\t{sibilant_switches(t)}\t{liquid_switches(t)}\t{anchored_liquid_switches(t)}")
    sc = corpus_scores()
    print(f"\ncorpus human/literary: {len(sc)} sentences")
    for name, idx in [("sibilant_switches", 2), ("liquid_switches", 3), ("anchored_liquid_switches", 4)]:
        vals = [s[idx] for s in sc]
        for thr in (2, 3, 4):
            n = sum(v >= thr for v in vals)
            print(f"{name} >= {thr}: {n} sentences ({100 * n / len(vals):.1f}%)")
        print(f"{name}: median {statistics.median(vals)}, max {max(vals)}")
        top = sorted(sc, key=lambda s: -s[idx])[:3]
        for t in top:
            print(f"   top: {t[idx]}  {t[0]}: {t[1][:90]}")


if __name__ == "__main__":
    main()
