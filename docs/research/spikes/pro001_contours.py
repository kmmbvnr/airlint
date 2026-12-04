"""Compare PRO001 sentence windows using the actual installed Silero predictor."""

import itertools
import statistics as st
from collections import Counter
from pathlib import Path

import numpy as np
import torch

from airlint import REGISTRY, analyze_text, check_text, load_config
from airlint.rules.pro import monotone_windows


def cohorts():
    defects = Path("corpus/defects")
    authors = {}
    for path in sorted(Path("corpus/human/literary").glob("*.txt")):
        authors.setdefault(path.stem.split("-")[1], path)
    rhythm = sorted(defects.glob("rhy004-*.txt"))
    return {
        "even": [p for p in rhythm if not p.stem.startswith("rhy004-10")],
        "contrast": [p for p in rhythm if p.stem.startswith("rhy004-10")],
        "none": sorted(defects.glob("none-*.txt")),
        "literary": list(authors.values())[:5],
    }


def similar(pitches, lengths, points, max_length_cv):
    if st.pstdev(lengths) / st.mean(lengths) >= max_length_cv:
        return False
    shapes = []
    spans = []
    for values in pitches:
        n = len(values)
        bins = np.array(
            [
                st.median(values[k * n // points : (k + 1) * n // points])
                for k in range(points)
            ]
        )
        shapes.append(bins - np.median(bins))
        spans.append(np.diff(np.quantile(values, [0.1, 0.9])).item())
    distance = max(np.mean(abs(a - b)) for a, b in itertools.combinations(shapes, 2))
    return bool(max(spans) > 0 and distance <= 0.25 * max(spans))


def measure(path, config):
    text = path.read_text()
    params = config.rule("PRO001").params.copy()
    min_vowels = params.pop("min_vowels")
    rows = []
    for index, sentence in enumerate(analyze_text(text, config=config).text.sentences):
        tokens = sentence.tokens
        pitch = [v for token in tokens for v in token.pitch]
        if len(pitch) >= min_vowels:
            rows.append((index, pitch, sum(t.tts_seconds or 0 for t in tokens)))
    counts = Counter(texts=1)
    current_hits = set()
    alternative_hits = set()
    for start in range(len(rows) - params["window"] + 1):
        indices, pitches, lengths = zip(
            *rows[start : start + params["window"]], strict=True
        )
        current = bool(monotone_windows(pitches, lengths, **params))
        adjacent = indices[-1] - indices[0] == len(indices) - 1
        alternative = similar(
            pitches, lengths, params["points"], params["max_length_cv"]
        )
        counts.update(
            windows=1,
            adjacent=adjacent,
            current=current,
            current_gap=current and not adjacent,
            distance=alternative,
            adjacent_distance=adjacent and alternative,
        )
        if current:
            current_hits.add(indices)
        if adjacent and alternative:
            alternative_hits.add(indices)
    diagnostics = sum(d.rule_id == "PRO001" for d in check_text(text, config=config))
    assert bool(diagnostics) == bool(current_hits), path
    counts.update(
        diagnostics=diagnostics,
        current_texts=bool(current_hits),
        alternative_texts=bool(alternative_hits),
    )
    return counts, current_hits, alternative_hits


def main():
    torch.set_num_threads(1)
    previous = {}
    for speaker in ("ru_dmitriy", "ru_ekaterina"):
        config = load_config(
            known_rules=set(REGISTRY),
            overrides={
                "lang": "ru",
                "duration_backend": "tts",
                "stress_backend": "ruaccent",
                "tts": {"speaker": speaker},
            },
        )
        for name, paths in cohorts().items():
            total = Counter()
            for path in paths:
                counts, current, alternative = measure(path, config)
                total.update(counts)
                if path in previous:
                    older, other = previous[path]
                    total.update(
                        current_voice_disagreements=len(older ^ current),
                        alternative_voice_disagreements=len(other ^ alternative),
                    )
                previous[path] = current, alternative
            print(speaker, name, dict(total), flush=True)


if __name__ == "__main__":
    main()
