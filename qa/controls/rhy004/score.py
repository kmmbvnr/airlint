"""Print the three RHY004 variants on the frozen QA sample (CSV)."""

import csv
import sys
from pathlib import Path

import yaml

from airlint import REGISTRY, load_config
from airlint.diagnostics import LineIndex
from airlint.lang import get_backend
from airlint.linter import LintContext
from airlint.rules.rhy import _merge, _prose_groups
from airlint.sources import make_source

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "docs/research/spikes"))
from rhy004_calibration import guarded  # noqa: E402


def evaluate():
    cases = yaml.safe_load((HERE / "validation.yaml").read_text())["cases"]
    default = load_config(known_rules=set(REGISTRY), overrides={"lang": "ru"})
    wide = load_config(
        known_rules=set(REGISTRY),
        overrides={
            "lang": "ru",
            "rules": {"RHY004": {"params": {"window": 4, "band": [2.5, 5.0]}}},
        },
    )
    backend = get_backend("ru", stress_backend=default.stress_backend)
    rule = REGISTRY["RHY004"]
    for case in cases:
        text = case["text"]
        ctx = LintContext(
            make_source(case["id"], text, "text"), default, backend, LineIndex(text), {}
        )
        ctx.rule = rule
        predictions = []
        for cfg in (default, wide):
            ctx.config = cfg
            ctx.rule_config = cfg.rule(rule.id)
            predictions.append([(f.start, f.end) for f in rule.check(ctx)])
        predictions.append(_merge(sorted(predictions[0] + guarded(ctx))))
        # Every fixture is one paragraph. A whole-sentence group contains its first
        # and last spoken tokens and cannot include the start of the next sentence.
        sentences = [s.tokens for s in ctx.analysis.text.sentences if s.tokens]
        spans = [(s[0].start, s[-1].end) for s in sentences]
        aligned = 0
        group_windows = {4: 0, 5: 0}
        for groups in _prose_groups(ctx):
            for size in group_windows:
                group_windows[size] += max(0, len(groups) - size + 1)
            for i in range(len(groups) - 3):
                window = groups[i : i + 4]
                for j in range(len(spans) - 3):
                    if all(
                        group.start == spans[k][0]
                        and group.end >= spans[k][1]
                        and (k + 1 == len(spans) or group.end <= spans[k + 1][0])
                        for k, group in enumerate(window, j)
                    ):
                        aligned += 1
        yield [
            case["id"],
            case["label"],
            group_windows[5],
            group_windows[4],
            aligned,
            *[" ".join(f"{a}:{b}" for a, b in spans) for spans in predictions],
        ]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "id",
            "label",
            "five_windows",
            "four_windows",
            "aligned_windows",
            "shipped",
            "wide",
            "extension",
        ]
    )
    writer.writerows(evaluate())
