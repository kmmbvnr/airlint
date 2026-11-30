"""Spike for #2: stress-driven Russian G2P with character offsets and phoneme classes.

Pipeline: razdel tokens -> silero-stress -> russian_g2p `Grapheme2Phoneme` per word -> classes.
- russian_g2p (MIT, https://github.com/nsu-ai/russian_g2p) wants `+` AFTER the stressed vowel.
  silero-stress puts it BEFORE, so the script converts.
- Calling it per word keeps the character offsets. Cross-word voicing assimilation is lost
  (for example «с шестью»). The script measures how often the phrase-level and per-word
  outputs differ.
- Output symbols: `X0` on a vowel = stressed; `X0` on a consonant = palatalized.

Usage
    python -I g2p_spike.py checkset.tsv [UD.conllu N]   # second form collects the inventory

Requires: razdel, silero-stress, russian_g2p (pip install git+https://github.com/nsu-ai/russian_g2p).
"""

import collections
import csv
import re
import sys
import time

from razdel import tokenize
from russian_g2p.Grapheme2Phoneme import Grapheme2Phoneme
from silero_stress import load_accentor

VOWEL_LETTERS = "аеёиоуыэюя"
ERRORS = collections.Counter()
CLASSES = {
    "vowel": {"A", "E", "I", "O", "U", "Y"},
    "voiceless_stop": {"P", "T", "K"},
    "voiced_stop": {"B", "D", "G"},
    "voiceless_fricative": {"F", "S", "SH", "KH", "SH0"},  # SH0 = щ, KH = х
    "voiced_fricative": {"V", "Z", "ZH", "ZH0", "GH"},
    "affricate": {"TS", "TSH", "DZ", "DZH"},
    "nasal": {"M", "N"},
    "liquid": {"L", "R"},
    "glide": {"J"},
}


def phoneme_class(sym: str) -> str:
    base = sym[:-1] if sym.endswith("0") and sym not in ("SH0", "ZH0") else sym
    for cls, members in CLASSES.items():
        if base in members or sym in members:
            return cls
    return "unknown"


def is_stressed_vowel(sym: str) -> bool:
    return sym.endswith("0") and sym[:-1] in CLASSES["vowel"]


def to_g2p_stress(word: str) -> str:
    return re.sub(r"\+([" + VOWEL_LETTERS + "])", r"\1+", word.lower())


def analyse(text, accentor, g2p):
    text = text.replace("+", "\uff0b")  # a literal '+' in the input would break the offset map
    stressed = accentor(text)
    # silero only inserts '+' and swaps е->ё, so removing the '+' signs gives a string of the same
    # length as `text`. Map each original offset to a stressed offset by counting '+' signs.
    assert len(stressed.replace("+", "")) == len(text), "stresser changed text length"
    orig2str, j = [], 0
    for i in range(len(text)):
        while stressed[j] == "+":
            j += 1
        orig2str.append(j)
        j += 1
    orig2str.append(len(stressed))
    words = []
    for t in tokenize(text):  # razdel on the ORIGINAL text: '+' would split words
        if not re.search(r"[а-яё]", t.text.lower()):
            continue
        a, b = orig2str[t.start], orig2str[t.stop]
        if a > 0 and stressed[a - 1] == "+":
            a -= 1
        t.text = stressed[a:b]
        words.append(t)
    out = []
    for w in words:
        clean = to_g2p_stress(w.text).replace("ё", "ё+").replace("ё++", "ё+")
        try:
            ph = g2p.word_to_phonemes(clean)
        except Exception as e:  # report, do not hide
            ph = [f"<err:{type(e).__name__}>"]
            ERRORS[clean] += 1
        out.append((w.text, ph))
    phrase = " ".join(to_g2p_stress(w.text).replace("ё", "ё+").replace("ё++", "ё+") for w in words)
    try:
        phrase_ph = g2p.phrase_to_phonemes(phrase)
    except Exception:
        phrase_ph = None
    return stressed, out, phrase_ph


def main():
    accentor = load_accentor("ru")
    g2p = Grapheme2Phoneme()
    rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8"), delimiter="\t"))
    for r in rows:
        stressed, words, _ = analyse(r["text"], accentor, g2p)
        print(f"{r['id']}\t{stressed}")
        print("\t" + " | ".join(f"{w}:{' '.join(p)}" for w, p in words))
    if len(sys.argv) > 3:
        import conllu

        n = int(sys.argv[3])
        inv, unknown, errors, diff, nwords = collections.Counter(), collections.Counter(), 0, 0, 0
        texts = [s.metadata.get("text", "") for s in conllu.parse_incr(open(sys.argv[2], encoding="utf-8"))][:n]
        t0 = time.perf_counter()
        for t in texts:
            _, words, phrase_ph = analyse(t, accentor, g2p)
            flat = [p for _, ph in words for p in ph]
            nwords += len(words)
            for p in flat:
                if p.startswith("<err"):
                    errors += 1
                inv[p] += 1
                if phoneme_class(p) == "unknown":
                    unknown[p] += 1
            if phrase_ph is not None and phrase_ph != flat:
                diff += 1
        dt = time.perf_counter() - t0
        print(f"\n## inventory over {len(texts)} sentences, {nwords} words: {len(inv)} symbols, "
              f"{errors} word errors, {len(texts) / dt:.0f} sentences/s (stress + g2p)")
        print(f"sentences where per-word != phrase-level output: {diff}/{len(texts)}")
        print("symbol\tcount\tclass")
        for p, c in sorted(inv.items()):
            print(f"{p}\t{c}\t{phoneme_class(p)}{' (stressed)' if is_stressed_vowel(p) else ''}")
        print("unknown:", dict(unknown) or "none")
        print("words that raised:", dict(ERRORS.most_common(40)))


if __name__ == "__main__":
    main()
