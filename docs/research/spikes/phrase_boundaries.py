"""Replay the frozen word pairs against the source revision on PYTHONPATH."""

import csv
import re
import sys
import tarfile
from difflib import SequenceMatcher
from itertools import pairwise
from pathlib import Path

import torch
from ru_read_timing import norm, recognize
from vosk import Model, SetLogLevel

import airlint
from airlint.phonetics import PauseKind


def measured_gap(ref, words, i):
    sequence = SequenceMatcher(None, words, [norm(r["word"]) for r in ref], autojunk=False)
    for left, right, size in sequence.get_matching_blocks():
        if left <= i and i + 1 < left + size:
            j = right + i - left
            return round(1000 * (ref[j + 1]["start"] - ref[j]["end"]))
    return "unmatched"


def run(root):
    torch.set_num_threads(1)
    SetLogLevel(-1)
    model = Model(str(root / "vosk-model-small-ru-0.22"))
    cfg = airlint.load_config(
        known_rules=set(airlint.REGISTRY),
        overrides={"lang": "ru", "stress_backend": "ruaccent", "duration_backend": "tts"},
    )
    prompts = {}
    for line in (root / "dev.tsv").read_text().splitlines():
        uid, wav, text, *_ = line.split("\t")
        prompts.setdefault(uid, (wav, text))
    vaccine = Path("corpus/human/nonfiction/nf-vaccine.txt").read_text()
    print("source:", airlint.__file__, file=sys.stderr)
    print("id\tcue_ms\tsyntax_ms\tvosk_gap_ms")
    with (
        Path(__file__).with_suffix(".tsv").open() as rows,
        tarfile.open(root / "dev.tar.gz") as archive,
    ):
        for row in csv.DictReader(rows, delimiter="\t"):
            uid = row["source"]
            text = prompts[uid][1] if uid.isdigit() else row["text"] or vaccine
            tokens = list(re.finditer(r"[^\W_]+", text))
            words = [norm(token[0]) for token in tokens]
            pair = [norm(row[key]) for key in ("left", "right")]
            (i,) = [i for i in range(len(words) - 1) if words[i : i + 2] == pair]
            assert text[tokens[i].end() : tokens[i + 1].start()].isspace()
            result = airlint.analyze_text(text, config=cfg)
            spans = [s for s in result.reading.timeline if s.pause is None]
            assert any(
                (a.start, a.end, b.start, b.end) == (*tokens[i].span(), *tokens[i + 1].span())
                for a, b in pairwise(spans)
            )
            boundary = tokens[i].end()
            cues = [
                item.tts_seconds
                for sentence in result.text.sentences
                for item in sentence.items
                if getattr(item, "kind", None) == PauseKind.SYNTAX
                and item.start == boundary
                and item.tts_seconds is not None
            ]
            pauses = [
                s.duration
                for s in result.reading.timeline
                if s.pause == "syntax" and boundary <= s.start <= tokens[i + 1].start()
            ]
            gap = "-"
            if uid.isdigit():
                ref = recognize(model, archive.extractfile("dev/" + prompts[uid][0]).read())
                gap = measured_gap(ref, words, i)
            print(
                row["id"],
                round(1000 * max(cues, default=0)),
                round(1000 * sum(pauses)),
                gap,
                sep="\t",
                flush=True,
            )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
