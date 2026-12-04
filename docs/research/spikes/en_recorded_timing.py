"""Compare an unmodified English airlint install with CMU ARCTIC and FLEURS recordings."""

import io
import json
import os
import re
import sys
import tarfile
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from statistics import mean

import numpy as np
import pyarrow.parquet as pq
import soundfile as sf
from scipy.signal import find_peaks
from vosk import KaldiRecognizer, Model, SetLogLevel

from airlint import REGISTRY, analyze_text, load_config
from airlint.lang.en.pronunciation import dictionary


def recognize(model, wave, rate):
    decoder = KaldiRecognizer(model, rate)
    decoder.SetWords(True)
    pcm = wave.astype("<i2").tobytes()
    result = []
    for offset in range(0, len(pcm), 8000):
        if decoder.AcceptWaveform(pcm[offset : offset + 8000]):
            result.extend(json.loads(decoder.Result()).get("result", []))
    return result + json.loads(decoder.FinalResult()).get("result", [])


def stress_proxy(word, sound, rate):
    readings = dictionary().get(word, ())
    patterns = {tuple(p[-1] for p in row if p[-1].isdigit()) for row in readings}
    if len(patterns) != 1 or next(iter(patterns)) not in {("1", "0"), ("0", "1")}:
        return None
    # Exactly two well-separated local energy peaks. These are candidate nuclei.
    width, hop = round(0.025 * rate), round(0.010 * rate)
    if len(sound) < width:
        return ()
    energy = np.array(
        [
            np.mean(sound[i : i + width].astype(float) ** 2)
            for i in range(0, len(sound) - width + 1, hop)
        ]
    )
    db = 10 * np.log10(np.maximum(1, energy))
    peaks, _ = find_peaks(db, distance=7, prominence=3)
    if len(peaks) != 2 or db[peaks[0]] == db[peaks[1]]:
        return ()
    return (next(iter(patterns)).index("1"), int(np.argmax(db[peaks])))


def prediction(text, backend):
    cfg = load_config(
        known_rules=set(REGISTRY), overrides={"lang": "en", "duration_backend": backend}
    )
    analysis = analyze_text(text, lang="en", config=cfg)
    required_parser = os.environ.get("AIRLINT_REPLAY_PARSER")
    if required_parser and getattr(analysis, "syntax_backend", None) != required_parser:
        raise RuntimeError(f"Required parser {required_parser} was unavailable")
    segments = analysis.reading.timeline
    by_span = defaultdict(list)
    for i, s in enumerate(segments):
        if s.pause is None:
            by_span[s.start, s.end].append(i)
    return segments, {span: idx[0] for span, idx in by_span.items() if len(idx) == 1}


def arctic(root):
    for speaker in ("bdl", "clb", "slt"):
        (path,) = root.glob(speaker + "-*.parquet")
        batch = next(pq.ParquetFile(path).iter_batches(batch_size=12)).to_pylist()
        for n, row in enumerate(batch, 1):
            assert row["file"] == f"{speaker}-a{n:04d}.wav"
            yield row["file"], row["text"], row["audio"]["bytes"]


def fleurs(directory):
    prompts = {}
    for line in (directory / "dev.tsv").read_text().splitlines():
        uid, filename, text, *_ = line.split("\t")
        prompts.setdefault(uid, (filename, text))
        if len(prompts) == 20:
            break
    assert len(prompts) == 20
    with tarfile.open(directory / "dev.tar.gz") as archive:
        for filename, text in prompts.values():
            yield filename, text, archive.extractfile("dev/" + filename).read()


def score(root, recordings):
    SetLogLevel(-1)
    model = Model(str(root / "vosk-model-small-en-us-0.15"))
    for filename, text, audio in recordings:
        samples, rate = sf.read(io.BytesIO(audio), dtype="float64")
        wave = np.clip(np.rint(samples * 32768), -32768, 32767).astype("<i2")
        assert wave.ndim == 1 and rate == 16000
        ref = recognize(model, wave, rate)
        tokens = list(re.finditer(r"[A-Za-z]+(?:'[A-Za-z]+)*", text))
        names = [t[0].lower() for t in tokens]
        matcher = SequenceMatcher(None, names, [r["word"] for r in ref], autojunk=False)
        match = {
            i + k: j + k for i, j, count in matcher.get_matching_blocks() for k in range(count)
        }
        views = [prediction(text, b) for b in ("rules", "tts")]
        shared = {
            i: j for i, j in match.items() if all(tokens[i].span() in spans for _, spans in views)
        }
        out = dict(
            clip=filename,
            recorded=len(wave) / rate,
            predicted=[sum(s.duration for s in segs) for segs, _ in views],
            written=len(names),
            recognized=len(ref),
            matched=len(match),
            words=[],
            gaps=[],
            punctuation=[],
            stress=[],
        )
        for i, j in shared.items():
            t = tokens[i]
            start, end = ref[j]["start"], ref[j]["end"]
            out["words"].append(
                [end - start, *[segs[spans[t.span()]].duration for segs, spans in views]]
            )
            proxy = stress_proxy(names[i], wave[round(start * rate) : round(end * rate)], rate)
            if proxy is not None:
                out["stress"].append(proxy)
            if shared.get(i + 1) != j + 1:
                continue
            between = [
                segs[spans[t.span()] + 1 : spans[tokens[i + 1].span()]] for segs, spans in views
            ]
            if any(s.pause is None for group in between for s in group):
                continue
            separator = text[t.end() : tokens[i + 1].start()]
            if any(ch.isalnum() for ch in separator):
                continue
            stratum = "gaps" if separator.isspace() else "punctuation"
            out[stratum].append(
                [
                    round(ref[j + 1]["start"] - end, 6),
                    *[max((s.duration for s in group), default=0) for group in between],
                ]
            )
        print(json.dumps(out), flush=True)


def summarize(rows):
    for who in ("bdl", "clb", "slt", "all"):
        clips = [r for r in rows if who == "all" or r["clip"].startswith(who + "-")]
        if not clips:
            continue
        words = [w for c in clips for w in c["words"]]
        gaps = [g for c in clips for g in c["gaps"]]
        candidates = [s for c in clips for s in c["stress"]]
        peaks = Counter(tuple(s) for s in candidates if s)
        print(
            who,
            "clips",
            len(clips),
            "seconds",
            sum(c["recorded"] for c in clips),
            "words",
            [sum(c[k] for c in clips) for k in ("written", "recognized", "matched")],
            len(words),
            "gaps",
            len(gaps),
            "eligible stress",
            len(candidates),
            "stress counts",
            sorted(peaks.items()),
        )
        punctuation = [g for c in clips for g in c["punctuation"]]
        print("punctuation n/events", len(punctuation), sum(g[0] >= 0.15 for g in punctuation))
        for i, name in enumerate(("rules", "tts"), 1):
            print(
                name,
                "total",
                round(sum(c["predicted"][i - 1] for c in clips), 3),
                "clip MAE",
                round(mean(abs(c["predicted"][i - 1] - c["recorded"]) for c in clips), 3),
                "word MAE ms",
                round(1000 * mean(abs(w[i] - w[0]) for w in words), 1),
                "punctuation TP FP FN",
                [
                    sum((g[0] >= 0.15, g[i] >= 0.15) == pair for g in punctuation)
                    for pair in ((True, True), (False, True), (True, False))
                ],
                "gap TP FP FN",
                [
                    sum((g[0] >= 0.15, g[i] >= 0.15) == pair for g in gaps)
                    for pair in ((True, True), (False, True), (True, False))
                ],
            )


if __name__ == "__main__":
    if sys.argv[1] == "--summary":
        summarize([json.loads(line) for line in sys.stdin])
    else:
        root = Path(sys.argv[1])
        recordings = fleurs(Path(sys.argv[2])) if len(sys.argv) > 2 else arctic(root)
        score(root, recordings)
