"""English front-end spike for #70. See ../stack-en.md for data and setup."""

import argparse
import re
import shutil
import statistics
import subprocess
import time
from collections import defaultdict
from itertools import cycle, islice
from pathlib import Path

import inflect
import pysbd

PARAGRAPHS = (
    "Dr. Reed kept a record of 12 birds. Yesterday she read the list to the children.",
    "The wind rattled the blinds. Will you wind the clock before you close the shop?",
    "NASA sent a note to Quendlemere. The mayor and the FBI each received 21 copies.",
)
HARD = """
record read wind close lead bow bass tear live minute present object produce permit refuse
Siobhan Saoirse Worcester Leicester Greenwich Yosemite Nguyen Quendlemere Brilligton
NASA FBI NATO SQL HTML CPU
""".split()
TOKEN = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*|\d+")
TITLES = {"Dr.": "Doctor", "Mr.": "Mister", "Mrs.": "Missus"}


def dictionary(path):
    entries = defaultdict(list)
    for line in path.read_text().splitlines():
        spelling, *phones = line.partition("#")[0].split()
        entries[re.sub(r"\(\d+\)$", "", spelling)].append(" ".join(phones))
    return entries


def normalize(sentence, numbers):
    sentence = re.sub(r"\b(?:Dr|Mr|Mrs)\.", lambda m: TITLES[m[0]], sentence)
    words = []
    for token in TOKEN.findall(sentence):
        if token.isdigit():
            words.extend(TOKEN.findall(numbers.number_to_words(token, andword="")))
        else:
            words.append(token)
    return words


def espeak(text):
    result = subprocess.run(
        ["espeak-ng", "-q", "-v", "en-us", "--ipa", "--stdin"],
        input=text,
        text=True,
        capture_output=True,
        check=True,
    )
    return result.stdout.strip()


def pronunciations(words, entries):
    # Resolve each unknown spelling once per document. Keep the source alphabet explicit.
    unknown = {w.casefold() for w in words if w.casefold() not in entries}
    fallback = (
        {w: espeak(w) for w in sorted(unknown)} if shutil.which("espeak-ng") else {}
    )
    return [
        ("CMU", entries[w.casefold()])
        if w.casefold() in entries
        else ("IPA", [fallback[w.casefold()]])
        if w.casefold() in fallback
        else ("unknown", [])
        for w in words
    ]


def bench(name, fn):
    fn()
    samples = []
    for _ in range(7):
        start = time.perf_counter()
        fn()
        samples.append(1000 * (time.perf_counter() - start))
    print(f"{name}: {statistics.median(samples):.3f} ms/1000 input words")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dictionary", type=Path)
    parser.add_argument("--bench", action="store_true")
    args = parser.parse_args()
    entries = dictionary(args.dictionary)
    segment = pysbd.Segmenter(language="en", clean=False).segment
    numbers = inflect.engine()
    for paragraph in PARAGRAPHS:
        for sentence in segment(paragraph):
            print(sentence.strip())
            words = normalize(sentence, numbers)
            for word, (alphabet, variants) in zip(
                words, pronunciations(words, entries), strict=True
            ):
                print(f"  {word}: {alphabet} {' | '.join(variants)}")
    if args.bench:
        for word, (alphabet, variants) in zip(
            HARD, pronunciations(HARD, entries), strict=True
        ):
            print(f"{word}\t{alphabet}\t{' | '.join(variants)}")
        words = list(islice(cycle(" ".join(PARAGRAPHS).split()), 1000))
        text = " ".join(words)
        tokens = normalize(text, numbers)
        bench("pySBD", lambda: segment(text))
        bench("expansion + tokenization", lambda: normalize(text, numbers))
        bench(
            "dictionary probes, misses retained",
            lambda: [entries.get(w.lower()) for w in tokens],
        )
        bench("dictionary + optional OOV", lambda: pronunciations(tokens, entries))
        if shutil.which("espeak-ng"):
            bench("eSpeak NG whole document", lambda: espeak(text))
        if flite := shutil.which("flite"):
            bench(
                "Flite whole document",
                lambda: subprocess.run(
                    [flite, "-psstress", "-t", text, "-o", "none"],
                    capture_output=True,
                    check=True,
                ),
            )


if __name__ == "__main__":
    main()
