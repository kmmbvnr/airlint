"""Build recording references, score an installed English engine, or compare two runs."""

import argparse
import csv
import io
import json
import re
import tarfile
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from statistics import mean

TOKEN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)*")


def inputs(manifest, directory):
    rows = list(csv.DictReader(manifest.open(), delimiter="\t"))
    selected = {r["recording"]: r["prompt"] for r in rows}
    texts = {}
    for line in (directory / "dev.tsv").read_text().splitlines():
        uid, filename, text, *_ = line.split("\t")
        if filename in selected:
            assert uid == selected[filename]
            texts[filename] = text
    assert len(rows) == len(texts) == len(selected)
    return selected, texts


def references(manifest, directory, model_dir):
    import numpy as np
    import soundfile as sf
    from vosk import KaldiRecognizer, Model, SetLogLevel

    selected, texts = inputs(manifest, directory)
    SetLogLevel(-1)
    model = Model(str(model_dir))
    seen = set()
    with tarfile.open(directory / "dev.tar.gz", "r|gz") as archive:
        for member in archive:
            name = Path(member.name).name
            if name not in selected:
                continue
            assert name not in seen
            seen.add(name)
            audio, rate = sf.read(io.BytesIO(archive.extractfile(member).read()))
            assert audio.ndim == 1 and rate == 16000
            pcm = np.clip(np.rint(audio * 32768), -32768, 32767).astype("<i2").tobytes()
            decoder = KaldiRecognizer(model, rate)
            decoder.SetWords(True)
            words = []
            for offset in range(0, len(pcm), 8000):
                if decoder.AcceptWaveform(pcm[offset : offset + 8000]):
                    words.extend(json.loads(decoder.Result()).get("result", []))
            words.extend(json.loads(decoder.FinalResult()).get("result", []))
            tokens = list(TOKEN.finditer(texts[name]))
            matcher = SequenceMatcher(
                None, [t[0].lower() for t in tokens], [w["word"] for w in words], autojunk=False
            )
            aligned = []
            for i, j, count in matcher.get_matching_blocks():
                for k in range(count):
                    word = words[j + k]
                    aligned.append(
                        [i + k, j + k, *tokens[i + k].span(), word["start"], word["end"]]
                    )
            yield dict(
                clip=name,
                prompt=selected[name],
                seconds=len(audio) / rate,
                text=texts[name],
                source_words=len(tokens),
                aligned=aligned,
            )
    assert seen == set(selected)


def predictions(refs, texts):
    from airlint import REGISTRY, analyze_text, load_config

    cached = {}
    for ref in refs:
        text = texts[ref["clip"]]
        assert ref["text"] == text
        if text not in cached:
            views = []
            for backend in ("rules", "tts"):
                cfg = load_config(
                    known_rules=set(REGISTRY), overrides={"lang": "en", "duration_backend": backend}
                )
                analysis = analyze_text(text, lang="en", config=cfg)
                assert analysis.syntax_backend == "spacy-en-core-web-sm"
                timeline = analysis.reading.timeline
                indices = defaultdict(list)
                for i, s in enumerate(timeline):
                    if s.pause is None:
                        indices[s.start, s.end].append(i)
                views.append((timeline, {s: ix[0] for s, ix in indices.items() if len(ix) == 1}))
            cached[text] = views
        views = cached[text]
        aligned = ref["aligned"]
        words, gaps = {}, {}
        for ix, (i, j, a, b, start, end) in enumerate(aligned):
            if any((a, b) not in indices for _, indices in views):
                continue
            words[str(i)] = [end - start, *[tl[idx[a, b]].duration for tl, idx in views]]
            if ix + 1 == len(aligned):
                continue
            ni, nj, na, nb, onset, _ = aligned[ix + 1]
            if (ni, nj) != (i + 1, j + 1) or any((na, nb) not in idx for _, idx in views):
                continue
            between = [tl[idx[a, b] + 1 : idx[na, nb]] for tl, idx in views]
            sep = text[b:na]
            if (
                not sep
                or any(c.isalnum() for c in sep)
                or any(s.pause is None for group in between for s in group)
            ):
                continue
            gaps[str(i)] = [
                "space" if sep.isspace() else "punct",
                round(onset - end, 6),
                *[sum(s.duration for s in group) for group in between],
            ]
        yield dict(
            clip=ref["clip"],
            prompt=ref["prompt"],
            seconds=ref["seconds"],
            totals=[sum(s.duration for s in tl) for tl, _ in views],
            words=words,
            gaps=gaps,
        )


def compare(first, second):
    runs = [{r["clip"]: r for r in rows} for rows in (first, second)]
    assert runs[0].keys() == runs[1].keys()
    clips = list(runs[0])
    pairs = defaultdict(list)
    for c in clips:
        pairs[runs[0][c]["prompt"]].append(c)
    eligible = {
        key: {c: runs[0][c][key].keys() & runs[1][c][key].keys() for c in clips}
        for key in ("words", "gaps")
    }
    for key in eligible:
        print(
            key,
            "baseline/candidate/common",
            *[sum(len(r[c][key]) for c in clips) for r in runs],
            sum(map(len, eligible[key].values())),
        )
    for c in clips:
        left, right = (run[c] for run in runs)
        assert left["prompt"] == right["prompt"] and left["seconds"] == right["seconds"]
        for key, ref_columns in (("words", 1), ("gaps", 2)):
            for site in eligible[key][c]:
                assert left[key][site][:ref_columns] == right[key][site][:ref_columns]
    for label, run in zip(("baseline", "candidate"), runs, strict=True):
        print(label)
        for model in range(2):
            print(
                ("rules", "tts")[model],
                "clip MAE s / word MAE ms",
                round(mean(abs(run[c]["totals"][model] - run[c]["seconds"]) for c in clips), 3),
                round(
                    1000
                    * mean(
                        abs(run[c]["words"][k][0] - run[c]["words"][k][model + 1])
                        for c in clips
                        for k in eligible["words"][c]
                    ),
                    1,
                ),
            )
            for site in ("space", "punct"):
                counts = Counter(
                    (g[1] >= 0.15, g[2 + model] >= 0.15)
                    for c in clips
                    for k in eligible["gaps"][c]
                    if (g := run[c]["gaps"][k])[0] == site
                )
                tp, fp, fn, tn = (counts[q] for q in ((1, 1), (0, 1), (1, 0), (0, 0)))
                print(
                    site,
                    "TP FP FN TN",
                    tp,
                    fp,
                    fn,
                    tn,
                    "P/R",
                    round(tp / (tp + fp), 3) if tp + fp else None,
                    round(tp / (tp + fn), 3) if tp + fn else None,
                )
    counts = Counter()
    for x, y in pairs.values():
        for k in eligible["gaps"][x] & eligible["gaps"][y]:
            a, b = (runs[0][c]["gaps"][k] for c in (x, y))
            counts[(a[0], int(a[1] >= 0.15) + int(b[1] >= 0.15))] += 1
    print("shared boundary, readings with event", sorted(counts.items()))


def read_rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="action", required=True)
    for action in ("reference", "score"):
        p = cmd.add_parser(action)
        for key in ("manifest", "directory", "model" if action == "reference" else "reference"):
            p.add_argument(key, type=Path)
    p = cmd.add_parser("compare")
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    args = parser.parse_args()
    if args.action == "compare":
        compare(read_rows(args.before), read_rows(args.after))
    else:
        if args.action == "reference":
            result = references(args.manifest, args.directory, args.model)
        else:
            _, texts = inputs(args.manifest, args.directory)
            refs = read_rows(args.reference)
            assert len(refs) == len(texts) and {r["clip"] for r in refs} == texts.keys()
            result = predictions(refs, texts)
        for row in result:
            print(json.dumps(row), flush=True)
