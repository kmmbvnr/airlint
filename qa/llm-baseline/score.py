"""Score the frozen CLI output and three complete blind passes from the repository root."""

import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent))
from evaluate import WORD, overlaps  # noqa: E402

CORPUS = BASE.parents[1] / "corpus" / "defects"
KINDS = ("breath", "articulation", "rhythm", "syntax")


def family(rule):
    if rule == "AIR002":
        return "syntax"
    return {"AIR": "breath", "ART": "articulation", "RHY": "rhythm"}[rule[:3]]


def matches(a, b):
    return a["kind"] == b["kind"] and overlaps(a["start"], a["end"], b["start"], b["end"])


def kappa(xs, ys):
    n = len(xs)
    observed = sum(x == y for x, y in zip(xs, ys, strict=True)) / n
    x, y = sum(xs) / n, sum(ys) / n
    chance = x * y + (1 - x) * (1 - y)
    return (observed - chance) / (1 - chance) if chance < 1 else None


def score(predictions, labels, texts):
    counts = {k: Counter() for k in KINDS}
    hits = {}
    for tid, targets in labels.items():
        valid = []
        for finding in predictions[tid]:
            group = counts[finding["kind"]]
            group["predictions"] += 1
            start, end = finding["start"], finding["end"]
            if (
                type(start) is not int
                or type(end) is not int
                or not 0 <= start < end <= len(texts[tid])
            ):
                group["invalid_offsets"] += 1
                continue
            valid.append(finding)
            group["matched_predictions"] += int(any(matches(finding, t) for t in targets))
        hits[tid] = []
        for i, target in enumerate(targets):
            group = counts[target["kind"]]
            group["labels"] += 1
            if any(matches(finding, target) for finding in valid):
                group["matched_labels"] += 1
                hits[tid].append(i)
    counts["overall"] = sum(counts.values(), Counter())
    return counts, hits


def main():
    texts = {p.stem: p.read_text() for p in sorted(CORPUS.glob("*.txt"))}
    labels = {}
    for tid in texts:
        meta = yaml.safe_load((CORPUS / f"{tid}.yaml").read_text())
        labels[tid] = [dict(s, kind=family(s["rule"])) for s in meta.get("spans") or []]

    cli = json.loads((BASE / "airlint.json").read_text())
    outputs = {"airlint": defaultdict(list)}
    for d in cli["findings"]:
        outputs["airlint"][Path(d["path"]).stem].append(dict(d, kind=family(d["rule_id"])))

    for run in (1, 2, 3):
        folder = BASE / "runs" / str(run)
        if {p.stem for p in folder.glob("*.json")} != set(texts):
            raise SystemExit(f"Missing or unexpected passages in {folder}")
        outputs[f"run{run}"] = {
            tid: json.loads((folder / f"{tid}.json").read_text()) for tid in texts
        }
    totals, hits = {}, {}
    for name, predictions in outputs.items():
        totals[name], hits[name] = score(predictions, labels, texts)
    agreement = {}
    for a, b in itertools.combinations(outputs, 2):
        agreement[f"{a}/{b}"] = kappa(
            [bool(v) for v in hits[a].values()], [bool(v) for v in hits[b].values()]
        )
    print(
        json.dumps(
            {
                "words": sum(len(WORD.findall(t)) for t in texts.values()),
                "counts": totals,
                "kappa": agreement,
                "hit_label_indices": hits,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
