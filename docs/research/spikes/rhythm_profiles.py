"""Run from the repository root with uv run --locked --with matplotlib."""

from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml

from airlint import analyze_text
from airlint.rules.rhy import FULL_RESETS

OUT = Path("docs/research/rhythm-profiles")
SECTIONS = [
    "human/literary",
    "human/nonfiction",
    "ai/default",
    "ai/infostyle",
    "defects",
]
plt.rcParams.update({"svg.hashsalt": "airlint-37", "svg.fonttype": "none"})


def measure(path):
    meta = yaml.safe_load(path.with_suffix(".yaml").read_text())
    text = path.read_text()
    reading = analyze_text(text, lang="ru").reading
    groups = reading.breath_groups
    durations = np.array([g.duration for g in groups])
    cv = [
        w.std() / w.mean()
        for w in (durations[i : i + 5] for i in range(len(groups) - 4))
    ]
    idle = sum(g.duration < 1.5 and g.reset in FULL_RESETS for g in groups)
    return dict(
        id=path.stem,
        section=meta["section"]
        + ("/" + meta["style"] if meta["section"] == "ai" else ""),
        topic=meta.get("topic"),
        words=len(text.split()),
        durations=durations,
        cv=cv,
        idle=idle,
        pause=reading.pause_seconds,
        total=reading.pause_seconds + reading.speech_seconds,
        timeline=[(s.time, s.duration) for s in reading.timeline if s.pause],
    )


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, metadata={"Date": None})
    path = OUT / name
    path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    data = defaultdict(list)
    for path in sorted(Path("corpus").rglob("*.txt")):
        row = measure(path)
        data[row["section"]].append(row)

    fig, (hist, box) = plt.subplots(2, figsize=(10, 8))
    timelines, axes = plt.subplots(len(SECTIONS), figsize=(10, 8), sharex=True)
    all_durations = []
    upper = max(max(r["durations"]) for rows in data.values() for r in rows)
    bins = np.arange(0, np.ceil(upper) + 1)
    for section, ax in zip(SECTIONS, axes, strict=True):
        rows = data[section]
        durations = np.concatenate([r["durations"] for r in rows])
        cvs = np.concatenate([r["cv"] for r in rows])
        words = sum(r["words"] for r in rows)
        print(
            section,
            len(rows),
            words,
            len(durations),
            np.round(np.percentile(durations, [25, 50, 75]), 2),
            len(cvs),
            round(np.median(cvs), 3),
            round(
                sum(r["pause"] for r in rows) / sum(r["total"] for r in rows) * 100, 2
            ),
            round(sum(r["idle"] for r in rows) * 1000 / words, 2),
        )
        all_durations.append(durations)
        hist.hist(durations, bins=bins, density=True, histtype="step", label=section)
        row = sorted(rows, key=lambda r: (np.median(r["durations"]), r["id"]))[
            (len(rows) - 1) // 2
        ]
        ax.broken_barh([(0, row["total"])], (0, 1), facecolors="steelblue")
        ax.broken_barh(row["timeline"], (0, 1), facecolors="darkorange")
        ax.set(yticks=[], title=row["id"], ylim=(0, 1))
    hist.set(xlabel="Modelled group duration (s)", ylabel="Density per second")
    hist.legend()
    box.boxplot(all_durations, tick_labels=SECTIONS)
    box.set(ylabel="Modelled group duration (s)")
    save(fig, "durations.svg")
    axes[-1].set_xlabel("Modelled seconds from start (blue = speech, orange = pause)")
    save(timelines, "timelines.svg")

    def metrics(row):
        return [
            np.median(row["durations"]),
            np.median(row["cv"]),
            100 * row["pause"] / row["total"],
            1000 * row["idle"] / row["words"],
        ]

    reference = {r["topic"]: metrics(r) for r in data["human/nonfiction"]}
    for section in ("ai/default", "ai/infostyle"):
        by_topic = {r["topic"]: metrics(r) for r in data[section]}
        assert by_topic.keys() == reference.keys() and len(reference) == 24
        diff = np.array(
            [np.subtract(by_topic[t], reference[t]) for t in sorted(reference)]
        )
        rng = np.random.default_rng(37)
        boot = diff[rng.integers(0, len(diff), (10000, len(diff)))].mean(axis=1)
        print(
            section,
            "mean paired differences and 95% intervals",
            np.round(
                np.vstack(
                    [diff.mean(axis=0), np.percentile(boot, [2.5, 97.5], axis=0)]
                ).T,
                3,
            ),
        )


if __name__ == "__main__":
    main()
