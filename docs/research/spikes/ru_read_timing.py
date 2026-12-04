"""Score pinned FLEURS recordings. Setup and protocol in ../russian-read-timing.md."""

import argparse
import json
import re
import statistics as st
import subprocess
import tarfile
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import torch
from vosk import KaldiRecognizer, Model, SetLogLevel

from airlint import REGISTRY, analyze_text, load_config


def recognize(model, wav):
    pcm = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            "pipe:0",
            "-f",
            "s16le",
            "-ac",
            "1",
            "-ar",
            "16000",
            "pipe:1",
        ],
        input=wav,
        capture_output=True,
        check=True,
    ).stdout
    rec = KaldiRecognizer(model, 16000)
    rec.SetWords(True)
    words = []
    for pos in range(0, len(pcm), 8000):
        if rec.AcceptWaveform(pcm[pos : pos + 8000]):
            words.extend(json.loads(rec.Result()).get("result", []))
    return words + json.loads(rec.FinalResult()).get("result", [])


def norm(word):
    return word.lower().replace("ё", "е")


def timeline(text, cfg):
    segments = analyze_text(text, config=cfg).reading.timeline
    by_span = defaultdict(list)
    spoken = 0
    for index, seg in enumerate(segments):
        if seg.pause is None:
            by_span[seg.start, seg.end].append((index, spoken, seg.duration))
            spoken += 1
    return (
        segments,
        {key: vals[0] for key, vals in by_span.items() if len(vals) == 1},
        spoken,
    )


def run(root):
    torch.set_num_threads(1)
    SetLogLevel(-1)
    model = Model(str(root / "vosk-model-small-ru-0.22"))
    configs = [
        load_config(
            known_rules=set(REGISTRY),
            overrides={"lang": "ru", "stress_backend": "ruaccent", "duration_backend": backend},
        )
        for backend in ("rules", "tts")
    ]
    prompts = {}
    for line in (root / "dev.tsv").read_text().splitlines():
        uid, wav, text, _, _, _, gender = line.split("\t")
        prompts.setdefault(uid, (wav, text, gender))
        if len(prompts) == 40:
            break
    assert len(prompts) == 40
    counts = Counter()
    errors = [[], []]
    context = None
    with tarfile.open(root / "dev.tar.gz") as archive:
        for uid, (wav, text, gender) in prompts.items():
            ref = recognize(model, archive.extractfile("dev/" + wav).read())
            tokens = list(re.finditer(r"[^\W_]+", text))
            names = [norm(t[0]) for t in tokens]
            seq = SequenceMatcher(
                None, names, [norm(r["word"]) for r in ref], autojunk=False
            )
            paired = {
                i + k: j + k for i, j, n in seq.get_matching_blocks() for k in range(n)
            }
            views = [timeline(text, cfg) for cfg in configs]
            kept = {
                i: j
                for i, j in paired.items()
                if all(tokens[i].span() in v[1] for v in views)
            }
            counts.update(
                written=len(tokens),
                recognized=len(ref),
                exact=len(paired),
                common=len(kept),
            )
            counts[gender] += 1
            local = [[], []]
            observations = {}
            for i, j in kept.items():
                observed = ref[j]["end"] - ref[j]["start"]
                values = [observed]
                for b, (segments, spans, _) in enumerate(views):
                    ix, ordinal, duration = spans[tokens[i].span()]
                    err = (duration - observed) * 1000
                    errors[b].append(err)
                    local[b].append(abs(err))
                    values.append(duration)
                    if (
                        kept.get(i + 1) != j + 1
                        or not text[tokens[i].end() : tokens[i + 1].start()].isspace()
                    ):
                        continue
                    if any(
                        v[1][tokens[i + 1].span()][1] != v[1][tokens[i].span()][1] + 1
                        for v in views
                    ):
                        continue
                    end = spans[tokens[i + 1].span()][0]
                    pred = any(
                        s.pause is not None and s.duration >= 0.15
                        for s in segments[ix + 1 : end]
                    )
                    actual = round(ref[j + 1]["start"] - ref[j]["end"], 6) >= 0.15
                    counts[b, actual, pred] += 1
                observations[i] = values
                delta = abs(local[1][-1]) - abs(local[0][-1])
                counts[
                    "token_tts"
                    if delta < -1e-6
                    else "token_rules"
                    if delta > 1e-6
                    else "token_tie"
                ] += 1
            if context is None:
                for i in sorted(kept):
                    for k in sorted(kept):
                        if k <= i or len(names[i]) < 4 or names[k] != names[i]:
                            continue
                        neighbours = lambda ix: (
                            names[ix - 1] if ix else "",
                            names[ix + 1 : ix + 2],
                        )
                        if neighbours(i) != neighbours(k):
                            context = (
                                uid,
                                wav,
                                names[i],
                                i,
                                k,
                                observations[i],
                                observations[k],
                            )
                            break
                    if context:
                        break
            if local[0]:
                diff = st.mean(local[1]) - st.mean(local[0])
                counts[
                    "clip_tts"
                    if diff < -1e-6
                    else "clip_rules"
                    if diff > 1e-6
                    else "clip_tie"
                ] += 1
            for b, v in enumerate(views):
                counts["engine_tokens", b] += v[2]
    print(counts)
    for backend, err in zip(("rules", "tts"), errors, strict=True):
        print(backend, "MAE and bias (ms)", st.mean(map(abs, err)), st.mean(err))
    print(
        "context: prompt, file, word, zero-based indices, reference/rules/tts (seconds)",
        context,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    run(parser.parse_args().data)
