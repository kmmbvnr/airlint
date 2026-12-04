"""Run from the repo root. Score the same reading with each RHY004 configuration."""

import re
from collections import Counter
from pathlib import Path

import yaml

from airlint import REGISTRY, load_config
from airlint.diagnostics import LineIndex
from airlint.lang import get_backend
from airlint.linter import LintContext
from airlint.sources import make_source
from airlint.rules.rhy import _prose_groups, _merge, metronome_windows

SETTINGS = [(5, [3.6, 4.8]), (4, [3.6, 4.8]), (5, [2.5, 5.0]), (4, [2.5, 5.0])]


def cases():
    for section in ["defects", "human/literary", "human/nonfiction"]:
        for path in sorted((Path("corpus") / section).glob("*.txt")):
            meta = yaml.safe_load(path.with_suffix(".yaml").read_text())
            spans = [
                (s["start"], s["end"])
                for s in meta.get("spans", [])
                if s["rule"] == "RHY004"
            ]
            yield section, path.stem, path.read_text(), spans
    holdout = Path(__file__).with_name("rhy004_holdout.yaml")
    for key, row in yaml.safe_load(holdout.read_text()).items():
        yield row["expected"], key, row["text"], []
    for path in sorted(Path("tests/golden/cases").glob("rhy004-*.yaml")):
        row = yaml.safe_load(path.read_text())
        anchor = row["expect"][0]["span_overlaps"]
        start = row["text"].index(anchor)
        yield "golden", path.stem, row["text"], [(start, start + len(anchor))]


def guarded(ctx):
    sentences = [s.tokens for s in ctx.analysis.text.sentences if s.tokens]
    bounds = {
        tokens[0].start: (i, tokens[-1].end) for i, tokens in enumerate(sentences)
    }
    out = []
    for groups in _prose_groups(ctx):
        lengths = [g.duration for g in groups]
        for i, j, _ in metronome_windows(
            lengths, lengths, window=4, min_cv=0.10, band=(2.5, 5.0)
        ):
            ids = []
            for group in groups[i:j]:
                index, last = bounds.get(group.start, (-1, -1))
                if index < 0 or group.end < last:
                    break
                if (
                    index + 1 < len(sentences)
                    and group.end > sentences[index + 1][0].start
                ):
                    break
                ids.append(index)
            start, end = groups[i].start, groups[j - 1].end
            if (
                len(ids) == 4
                and ids[-1] - ids[0] == 3
                and not re.search(r"\n[ \t]*\n", ctx.text[start:end])
            ):
                out.append((start, end))
    return _merge(out)


def main():
    configs = [
        load_config(
            known_rules=set(REGISTRY),
            overrides={"lang": "ru", "rules": {"RHY004": {"params": {"window": w, "band": b}}}},
        )
        for w, b in SETTINGS
    ]
    backend = get_backend("ru", stress_backend=configs[0].stress_backend)
    counts = Counter()
    for section, name, text, spans in cases():
        ctx = LintContext(
            make_source(name, text, "text"), configs[0], backend, LineIndex(text), {}
        )
        ctx.rule = REGISTRY["RHY004"]
        for k, cfg in enumerate(configs):
            ctx.config = cfg
            ctx.rule_config = cfg.rule("RHY004")
            findings = list(ctx.rule.check(ctx))
            overlaps = lambda d, s: d.start < s[1] and s[0] < d.end
            hits = sum(any(overlaps(d, s) for d in findings) for s in spans)
            counts[k, section, "hits"] += hits
            counts[k, section, "findings"] += len(findings)
            if k == 3 and (findings or section in ("positive", "deliberate")):
                print(
                    name,
                    "matched labels",
                    hits,
                    "spans",
                    [(d.start, d.end) for d in findings],
                )
                if section.startswith("human"):
                    for d in findings:
                        print(
                            "CONTEXT",
                            repr(text[max(0, d.start - 80) : d.start]),
                            repr(text[d.start : d.end]),
                            repr(text[d.end : d.end + 80]),
                        )
        kept = guarded(ctx)
        counts[4, section, "findings"] += len(kept)
        counts[4, section, "hits"] += sum(
            any(a < e and b > s for a, b in kept) for s, e in spans
        )
        if kept:
            print("guard", name, kept)
    for k, setting in enumerate([*SETTINGS, "guard"]):
        print(
            setting,
            {
                sec: (counts[k, sec, "hits"], counts[k, sec, "findings"])
                for sec in [
                    "defects",
                    "human/literary",
                    "human/nonfiction",
                    "positive",
                    "deliberate",
                    "golden",
                ]
            },
        )


if __name__ == "__main__":
    main()
