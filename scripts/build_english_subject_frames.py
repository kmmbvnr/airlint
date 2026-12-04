"""Build the bundled AIR002 selectional cues from Princeton WordNet 3.0.

Download https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz and run
python scripts/build_english_subject_frames.py WNdb-3.0.tar.gz in the checkout.
The format and frame numbers are documented at https://wordnet.princeton.edu/documentation/wndb5wn.
"""

import gzip
import hashlib
import json
import sys
import tarfile
from pathlib import Path

DIGEST = "658b1ba191f5f98c2e9bae3e25c186013158f30ef779f191d2a44e5d25046dc8"
PACKAGE = Path(__file__).resolve().parents[1] / "src/airlint/lang/en"


def senses(archive, pos):
    def lines(name):
        with archive.extractfile(f"dict/{name}.{pos}") as stream:
            return [line.decode("ascii").split() for line in stream if not line.startswith(b" ")]

    data = {row[0]: row for row in lines("data")}
    for row in lines("index"):
        lemma = row[0]
        if lemma.isalpha():
            # index records end in the synset offsets, ordered by the WordNet sense ranking.
            yield lemma, [data[offset] for offset in row[-int(row[2]) :]]


def verb_frames(row, lemma):
    end = 4 + 2 * int(row[3], 16)  # word/lex_id pairs
    position = [word.lower() for word in row[4:end:2]].index(lemma) + 1
    start = end + 1 + 4 * int(row[end])  # skip semantic pointers
    count = int(row[start])
    return {
        int(row[i + 1])
        for i in range(start + 1, start + 1 + 3 * count, 3)
        if int(row[i + 2], 16) in {0, position}  # 00 applies to every word in this synset
    }


def build(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("expected the original WordNet 3.0 WNdb-3.0.tar.gz archive")
    cues = {"person": [], "event": [], "personal_predicate": []}
    with tarfile.open(path) as archive:
        for lemma, rows in senses(archive, "noun"):
            classes = {int(row[1]) for row in rows}
            if int(rows[0][1]) == 18:  # noun.person
                cues["person"].append(lemma)
            # An act, event, phenomenon, process, state or time can end a temporal PP.
            # Any animal, group or person sense leaves a competing animate reading.
            if int(rows[0][1]) in {4, 11, 19, 22, 26, 28} and not classes & {5, 14, 18}:
                cues["event"].append(lemma)
        for lemma, rows in senses(archive, "verb"):
            senses_and_frames = [(int(row[1]), verb_frames(row, lemma)) for row in rows]
            # A documented intransitive change, state or weather reading can apply to
            # the temporal event even when the most frequent usage has a human agent.
            if any(cls in {30, 42, 43} and frames & {1, 3} for cls, frames in senses_and_frames):
                continue
            for cls, frames in senses_and_frames:
                if not frames & {1, 2, 3}:  # no bare intransitive use in this sense
                    continue
                # Require "Somebody ----s" in the first matching sense. Avoid ambiguous
                # frames, weather predicates and predicates of general change or motion.
                if frames & {1, 2, 3} == {2} and cls in {29, 31, 32, 37, 41}:
                    cues["personal_predicate"].append(lemma)
                break
        with archive.extractfile("dict/data.noun") as stream:
            notice = [line.decode().strip().split(" ", 1) for line in stream if line[:1] == b" "]
        (PACKAGE / "WordNet-LICENSE").write_text(
            "\n".join(parts[1] if len(parts) == 2 else "" for parts in notice) + "\n"
        )
    # mtime=0 makes regeneration deterministic. Sorted lists keep diffs reproducible.
    payload = json.dumps({key: sorted(words) for key, words in cues.items()}).encode()
    with (
        (PACKAGE / "subject-frames.json.gz").open("wb") as out,
        gzip.GzipFile(fileobj=out, mode="wb", mtime=0) as stream,
    ):
        stream.write(payload)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
