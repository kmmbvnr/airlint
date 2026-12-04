"""Score research JSONL targets or QA's exhaustive family labels with the installed wheel."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from airlint import check_text, load_config
from airlint.rules import REGISTRY


def family(rule):
    if rule == "AIR002":
        return "syntax"
    return {"AIR": "breath", "ART": "articulation", "RHY": "rhythm", "PRO": "pitch"}[rule[:3]]


def overlap(left, right):
    return left["start"] < right["end"] and right["start"] < left["end"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.cases.read_text().splitlines()]
    results = {}
    for backend in ("rules", "tts"):
        cfg = load_config(known_rules=set(REGISTRY), overrides={"duration_backend": backend})
        tallies = defaultdict(Counter)
        audit = []
        for row in rows:
            text = row["text"]
            findings = [
                dict(rule=d.rule_id, start=d.start, end=d.end, message=d.message)
                for d in check_text(text, lang="en", config=cfg)
            ]
            for f in findings:
                assert 0 <= f["start"] < f["end"] <= len(text)
            if "spans" in row:
                for label in row["spans"]:
                    assert text[label["start"] : label["end"]] == label["quote"]
                    tally = tallies[label["family"]]
                    tally["labels"] += 1
                    tally["matched_labels"] += any(
                        family(f["rule"]) == label["family"] and overlap(f, label) for f in findings
                    )
                for f in findings:
                    group = family(f["rule"])
                    if group == "pitch":
                        continue
                    tallies[group]["predictions"] += 1
                    tallies[group]["matched_predictions"] += any(
                        group == label["family"] and overlap(f, label) for label in row["spans"]
                    )
            elif row["rule"] != "PRO001" or backend == "tts":
                assert text[row["start"] : row["end"]] == row["quote"]
                hit = any(f["rule"] == row["rule"] and overlap(f, row) for f in findings)
                label = row["judgment"]
                key = {
                    "positive": ("FN", "TP"),
                    "negative": ("TN", "FP"),
                    "optional": ("optional_silent", "optional_fired"),
                }[label][hit]
                tallies[row["rule"]][key] += 1
            audit.append(dict(id=row["id"], findings=findings))
        results[backend] = dict(counts=tallies, audit=audit)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
