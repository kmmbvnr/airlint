"""Corpus evaluation harness (#12).

    uv run python qa/evaluate.py --label baseline
    uv run python qa/evaluate.py --label tank8 --config qa/configs/tank8.yaml

Runs airlint over every text in ``corpus/`` (one pass per text through the public pipeline),
joins the results with each text's YAML sidecar and writes:

* ``qa/reports/<date>-<label>.md``: per-section aggregates, precision/recall per rule on
  ``defects/``, findings per 1000 words on ``human/literary`` (noise on good writing), AUC of
  human nonfiction vs AI per metric, and the findings on human texts for manual review;
* ``qa/reports/<date>-<label>-texts.csv``: per-text metrics.

Comments for the manual-review table come from ``--comments FILE`` (YAML list of
``{text, rule, quote, comment}``); they are matched by text id, rule and a quote that the
finding's span must contain.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
import statistics
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from airlint import load_config
from airlint.linter import lint
from airlint.rules import REGISTRY
from airlint.sources import make_source

ROOT = Path(__file__).resolve().parent.parent
WORD = re.compile(r"\w+(?:[-’']\w+)*")
SENTENCE_END = re.compile(r"[.!?…]+[»\"]?(?=\s|$)")
SECTIONS = ("human/literary", "human/nonfiction", "ai", "defects")


@dataclass
class TextResult:
    id: str
    section: str
    meta: dict[str, Any]
    text: str
    words: int
    findings: list[Any]
    groups: list[dict[str, Any]]
    duty_cycle: float
    speech_seconds: float
    by_rule: Counter = field(default_factory=Counter)
    backend: str = "rules"

    @property
    def durations(self) -> list[float]:
        return [g["duration"] for g in self.groups if g["duration"] > 0]

    def metric(self, name: str) -> float:
        d = self.durations
        if name == "findings/1000":
            return 1000 * len(self.findings) / self.words
        if name.endswith("/1000"):
            return 1000 * self.by_rule[name.split("/")[0]] / self.words
        if name == "breath mean s":
            return statistics.fmean(d) if d else 0.0
        if name == "breath CV":
            return statistics.pstdev(d) / statistics.fmean(d) if len(d) > 1 else 0.0
        if name == "breath max s":
            return max(d) if d else 0.0
        if name == "duty cycle":
            return self.duty_cycle
        if name == "words/sentence":
            n = max(1, len(SENTENCE_END.findall(self.text)))
            return self.words / n
        raise KeyError(name)


def load_corpus(corpus: Path) -> list[tuple[str, dict[str, Any], str]]:
    items = []
    for txt in sorted(corpus.rglob("*.txt")):
        side = txt.with_suffix(".yaml")
        if not side.exists():
            continue
        meta = yaml.safe_load(side.read_text(encoding="utf-8"))
        items.append((txt.stem, meta, txt.read_text(encoding="utf-8")))
    return items


def run(corpus: Path, config_path: str | None, backend: str | None = None) -> list[TextResult]:
    base = load_config(config_path, known_rules=set(REGISTRY))
    results = []
    for tid, meta, text in load_corpus(corpus):
        mode = meta.get("mode") or "prose"
        overrides = {"lang": base.settings.get("lang", meta.get("lang", "ru")), "mode": mode}
        if backend:
            overrides["duration_backend"] = backend
        cfg = base.with_overrides(overrides, known_rules=set(REGISTRY))
        res = lint(make_source(tid, text, "text"), cfg)
        s = res.summary
        r = TextResult(
            id=tid,
            section=meta["section"],
            backend=cfg.raw["duration_backend"],
            meta=meta,
            text=text,
            words=len(WORD.findall(text)) or 1,
            findings=res.diagnostics,
            groups=s.get("breath_groups", []),
            duty_cycle=s.get("duty_cycle", 0.0),
            speech_seconds=s.get("speech_seconds", 0.0),
        )
        r.by_rule = Counter(d.rule_id for d in res.diagnostics)
        results.append(r)
        print(f"  {r.section:18s} {tid:48s} {len(r.findings):3d} findings", file=sys.stderr)
    return results


# --------------------------------------------------------------------------- metrics


def implemented_rules(backend: str = "rules") -> list[str]:
    return sorted(
        k for k, r in REGISTRY.items() if r.implemented or (r.check and r.backend == backend)
    )


def overlaps(a0: int, a1: int, b0: int, b1: int) -> bool:
    return a0 < b1 and b0 < a1


def auc(pos: list[float], neg: list[float]) -> float:
    """P(pos > neg) + 0.5 P(tie): Mann-Whitney AUC. pos = AI, neg = human."""
    if not pos or not neg:
        return float("nan")
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def defects_scores(results: list[TextResult], rules: list[str]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {r: Counter() for r in rules}
    misses: dict[str, list[str]] = defaultdict(list)
    fps: dict[str, list[str]] = defaultdict(list)
    for t in results:
        if t.section != "defects":
            continue
        spans = t.meta.get("spans") or []
        acceptable = set(t.meta.get("also_acceptable") or [])
        tempts = t.meta.get("tempts_rule")
        for sp in spans:
            r = sp["rule"]
            if r not in out:
                continue
            out[r]["spans"] += 1
            if any(
                d.rule_id == r and overlaps(d.start, d.end, sp["start"], sp["end"])
                for d in t.findings
            ):
                out[r]["hit"] += 1
            else:
                misses[r].append(t.id)
        for d in t.findings:
            r = d.rule_id
            if r not in out:
                continue
            out[r]["findings"] += 1
            ok = any(
                s["rule"] == r and overlaps(d.start, d.end, s["start"], s["end"]) for s in spans
            )
            if ok:
                out[r]["correct"] += 1
            elif r in acceptable:
                out[r]["acceptable"] += 1
            else:
                out[r]["fp"] += 1
                where = "control" if t.meta.get("expected_defects") == ["none"] else "defect"
                tag = " (tempted)" if tempts == r else ""
                fps[r].append(f"{t.id} [{where}{tag}]")
    for r in rules:
        out[r]["misses"] = misses[r]
        out[r]["fps"] = fps[r]
    return out


# --------------------------------------------------------------------------- report


def pct(a: float, b: float) -> str:
    return f"{100 * a / b:.0f}%" if b else "n/a"


def fmt(x: float) -> str:
    return "n/a" if x != x else f"{x:.2f}"


def load_comments(path: str | None) -> list[dict[str, str]]:
    if not path:
        return []
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []


def comment_for(comments: list[dict[str, str]], tid: str, rule: str, span: str) -> str:
    for c in comments:
        if c["text"] == tid and c["rule"] == rule and c["quote"] in span:
            return c["comment"]
    return ""


def word_index(text: str, offset: int) -> int:
    """Number of words that start before ``offset``."""
    return sum(1 for m in WORD.finditer(text) if m.start() < offset)


def model_inhales(t: TextResult) -> list[int]:
    """Offsets where the model takes a breath: the end of every non-final group that ends in one."""
    return [g["end"] for g in t.groups[:-1] if g.get("ends_in_inhale", True)]


def breath_point_scores(t: TextResult, window: int = 2) -> dict[str, Any]:
    """One-to-one matching of model inhales to reference inhales within ±``window`` words.

    Pairs are taken greedily by word distance (closest first), and each point is used once, so
    three model inhales after «Зелёные ленты. Фиолетовые завесы. Красные всполохи.» against one
    reference inhale count as one hit and two extras.
    """
    ref = t.meta.get("breath_points") or []
    pauses = t.meta.get("pauses_no_breath") or []
    model = model_inhales(t)
    rw = [word_index(t.text, o) for o in ref]
    mw = [word_index(t.text, o) for o in model]
    pw = [word_index(t.text, o) for o in pauses]
    pairs = sorted(
        (abs(r - m), i, j)
        for i, r in enumerate(rw)
        for j, m in enumerate(mw)
        if abs(r - m) <= window
    )
    ref_used: set[int] = set()
    model_used: set[int] = set()
    for _, i, j in pairs:
        if i not in ref_used and j not in model_used:
            ref_used.add(i)
            model_used.add(j)
    extra = [j for j in range(len(model)) if j not in model_used]
    return {
        "gold": len(ref),
        "model": len(model),
        "recall_hits": len(ref_used),
        "precision_hits": len(model_used),
        "missed": [ref[i] for i in range(len(ref)) if i not in ref_used],
        "extra": [model[j] for j in extra],
        # extra model inhales that sit on a reference pause without a breath (±1 word)
        "extra_on_pause": sum(1 for j in extra if any(abs(mw[j] - p) <= 1 for p in pw)),
    }


def context(text: str, offset: int, width: int = 45) -> str:
    left = " ".join(text[max(0, offset - width) : offset].split())
    right = " ".join(text[offset : offset + width].split())
    return f"…{left} ‖ {right}…".replace("|", "\\|")


def report(
    results: list[TextResult], label: str, config_path: str | None, comments_path: str | None
) -> str:
    backend = results[0].backend if results else "rules"
    rules = implemented_rules(backend)
    by_sec: dict[str, list[TextResult]] = defaultdict(list)
    for t in results:
        by_sec[t.section].append(t)
    inactive = sorted(set(REGISTRY) - set(rules))
    comments = load_comments(comments_path)
    out = [
        f"# Corpus evaluation: {label}",
        "",
        f"Generated by `qa/evaluate.py --label {label} --backend {backend}"
        + (f" --config {config_path}`" if config_path else "`")
        + f" on {dt.date.today().isoformat()}. Rules implemented: {', '.join(rules)}. "
        + (f"Inactive rules: {', '.join(inactive)}." if inactive else ""),
        "",
        "## Per section",
        "",
        "| Section | Texts | Words | Findings / 1000 words | "
        + " | ".join(f"{r} /1000" for r in rules)
        + " | Breath mean s | Breath CV | Duty cycle |",
        "|---|---|---|---|" + "---|" * len(rules) + "---|---|---|",
    ]
    for sec in (*SECTIONS, "ai:default", "ai:infostyle"):
        if sec.startswith("ai:"):
            ts = [t for t in by_sec["ai"] if t.meta.get("style") == sec[3:]]
        else:
            ts = by_sec[sec]
        if not ts:
            continue
        words = sum(t.words for t in ts)
        rule_rates = " | ".join(
            f"{1000 * sum(t.by_rule[r] for t in ts) / words:.1f}" for r in rules
        )
        durs = [d for t in ts for d in t.durations]
        cvs = [t.metric("breath CV") for t in ts]
        out.append(
            f"| `{sec}` | {len(ts)} | {words} | "
            f"{1000 * sum(len(t.findings) for t in ts) / words:.1f} | {rule_rates} | "
            f"{fmt(statistics.fmean(durs)) if durs else 'n/a'} | {statistics.fmean(cvs):.2f} | "
            f"{statistics.fmean(t.duty_cycle for t in ts):.2f} |"
        )

    # defects
    sc = defects_scores(results, rules)
    out += [
        "",
        "## Defects: precision and recall per rule",
        "",
        "A hit is a finding of the expected rule whose span overlaps the labelled span. "
        "Precision counts "
        "findings of the rule anywhere in `defects/`. A finding of a rule listed in the text's "
        "`also_acceptable` is neither correct nor false. Controls are texts labelled `none`.",
        "",
        "| Rule | Labelled spans | Hit | Recall | Findings | Correct | Acceptable | False "
        "| Precision |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rules:
        c = sc[r]
        out.append(
            f"| {r} | {c['spans']} | {c['hit']} | {pct(c['hit'], c['spans'])} | {c['findings']} | "
            f"{c['correct']} | {c['acceptable']} | {c['fp']} | "
            f"{pct(c['correct'], c['correct'] + c['fp'])} |"
        )
    out += ["", "Misses and false positives (text ids):", ""]
    for r in rules:
        if sc[r]["misses"] or sc[r]["fps"]:
            out.append(f"- **{r}** missed: {', '.join(sc[r]['misses']) or 'none'}")
            out.append(f"  - false: {', '.join(sc[r]['fps']) or 'none'}")

    # literary noise
    lit = by_sec["human/literary"]
    lw = sum(t.words for t in lit)
    out += [
        "",
        "## Noise on good writing (`human/literary`)",
        "",
        f"{len(lit)} classic texts, {lw} words. Every finding here is a false-positive candidate.",
        "",
        "| Rule | Findings | per 1000 words |",
        "|---|---|---|",
    ]
    counts = [(r, sum(t.by_rule[r] for t in lit)) for r in rules]
    counts.append(("**all**", sum(len(t.findings) for t in lit)))
    for rule, count in counts:
        rate = fmt(1000 * count / lw) if lw else "n/a"
        out.append(f"| {rule} | {count} | {rate} |")

    # separability
    metrics = (
        ["findings/1000"]
        + [f"{r}/1000" for r in rules]
        + ["breath mean s", "breath CV", "breath max s", "duty cycle", "words/sentence"]
    )
    human = by_sec["human/nonfiction"]
    ai_all = by_sec["ai"]
    ai_def = [t for t in ai_all if t.meta.get("style") == "default"]
    ai_inf = [t for t in ai_all if t.meta.get("style") == "infostyle"]
    h_by_topic = {t.meta.get("topic"): t for t in human}
    out += [
        "",
        "## Separability: human nonfiction vs AI (Claude only)",
        "",
        "AUC = P(metric of an AI text > metric of a human text). 0.5 = no signal; > 0.5 means AI "
        "texts score higher, < 0.5 lower. *Paired* = share of the 24 topics where the AI "
        "(default) text scores higher than the Wikipedia text on the same topic (ties count ½). "
        "All AI texts come from one model (claude-opus-5-5), so this is a Claude-vs-Wikipedia "
        "result, not AI in general.",
        "",
        "| Metric | Human mean | AI default mean | AI infostyle mean | AUC default | "
        "AUC infostyle | AUC all AI | Paired (default) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for m in metrics:
        hv = [t.metric(m) for t in human]
        dv = [t.metric(m) for t in ai_def]
        iv = [t.metric(m) for t in ai_inf]
        av = [t.metric(m) for t in ai_all]
        pairs = [
            (t.metric(m), h_by_topic[t.meta["topic"]].metric(m))
            for t in ai_def
            if t.meta.get("topic") in h_by_topic
        ]
        paired = (
            sum((a > h) + 0.5 * (a == h) for a, h in pairs) / len(pairs) if pairs else float("nan")
        )
        out.append(
            f"| {m} | {fmt(statistics.fmean(hv)) if hv else 'n/a'} | "
            f"{fmt(statistics.fmean(dv)) if dv else 'n/a'} | "
            f"{fmt(statistics.fmean(iv)) if iv else 'n/a'} | "
            f"{fmt(auc(dv, hv))} | {fmt(auc(iv, hv))} | "
            f"{fmt(auc(av, hv))} | {fmt(paired)} |"
        )

    # breath points vs gold annotations
    annotated = [t for t in results if t.meta.get("breath_points")]
    if annotated:
        out += [
            "",
            "## Breath points vs reference annotation (±2 words, one-to-one)",
            "",
            "**Reference = an AI annotator's silent reading (claude-opus-5-5), unverified; not "
            "human gold.** `breath_points` in the sidecar. Model inhale = end of every "
            "non-final breath group. Each model inhale is paired with at most one reference inhale "
            "within ±2 words (closest first). Precision = paired model inhales / model inhales; "
            "recall = paired reference inhales / reference inhales. *On pause* = extra model "
            "inhales that land on a reference pause without a breath.",
            "",
            "| Text | Reference | Model | Precision | Recall | Extra on pause |",
            "|---|---|---|---|---|---|",
        ]
        tot: Counter = Counter()
        details = []
        for t in annotated:
            sc = breath_point_scores(t)
            for k in ("gold", "model", "recall_hits", "precision_hits", "extra_on_pause"):
                tot[k] += sc[k]
            out.append(
                f"| `{t.id}` | {sc['gold']} | {sc['model']} | "
                f"{pct(sc['precision_hits'], sc['model'])} | "
                f"{pct(sc['recall_hits'], sc['gold'])} | "
                f"{sc['extra_on_pause']} of {len(sc['extra'])} |"
            )
            details.append((t, sc))
        out.append(
            f"| **all** | {tot['gold']} | {tot['model']} | "
            f"{pct(tot['precision_hits'], tot['model'])} | "
            f"{pct(tot['recall_hits'], tot['gold'])} | "
            f"{tot['extra_on_pause']} of {tot['model'] - tot['precision_hits']} |"
        )
        out += ["", "Disagreements (‖ marks the position):", ""]
        for t, sc in details:
            out.append(f"- `{t.id}`")
            for o in sc["extra"]:
                out.append(f"  - model inhales, reader doesn't: {context(t.text, o)}")
            for o in sc["missed"]:
                out.append(f"  - reader inhales, model doesn't: {context(t.text, o)}")

    # findings on human texts for manual review
    rows = []
    for t in lit + human:
        for d in t.findings:
            span = " ".join(t.text[d.start : d.end].split())
            rows.append((t, d, span))
    sev = {"error": 0, "warning": 1, "info": 2}
    rows.sort(key=lambda x: (sev.get(str(x[1].severity), 3), x[0].section, x[0].id, x[1].start))
    out += [
        "",
        "## Findings on human texts (for manual review)",
        "",
        "All findings on `human/literary` and `human/nonfiction`, errors first. The comment column "
        "comes from the QA read-aloud (`--comments`).",
        "",
        "| # | Text | Rule | Severity | Span | Message | QA comment |",
        "|---|---|---|---|---|---|---|",
    ]
    for i, (t, d, span) in enumerate(rows, 1):
        short = span if len(span) <= 140 else span[:68] + " … " + span[-68:]
        msg = d.message.replace("|", "\\|")
        out.append(
            f"| {i} | `{t.id}` | {d.rule_id} | {d.severity} | «{short}» | {msg} | "
            f"{comment_for(comments, t.id, d.rule_id, span)} |"
        )
    return "\n".join(out) + "\n"


def write_csv(results: list[TextResult], path: Path) -> None:
    backend = results[0].backend if results else "rules"
    rules = implemented_rules(backend)
    cols = [
        *["id", "section", "style", "topic", "words", "findings"],
        *rules,
        *["breath_groups", "breath_mean_s", "breath_cv", "breath_max_s"],
        *["duty_cycle", "words_per_sentence"],
    ]
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for t in results:
            w.writerow(
                [
                    t.id,
                    t.section,
                    t.meta.get("style", ""),
                    t.meta.get("topic", ""),
                    t.words,
                    len(t.findings),
                ]
                + [t.by_rule[r] for r in rules]
                + [
                    len(t.groups),
                    f"{t.metric('breath mean s'):.3f}",
                    f"{t.metric('breath CV'):.3f}",
                    f"{t.metric('breath max s'):.3f}",
                    f"{t.duty_cycle:.3f}",
                    f"{t.metric('words/sentence'):.1f}",
                ]
            )


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--corpus", type=Path, default=ROOT / "corpus")
    p.add_argument("--config", help="airlint config YAML merged over the defaults")
    p.add_argument("--label", required=True, help="report name, e.g. baseline, tank8")
    p.add_argument("--backend", choices=("rules", "tts"), help="override the duration backend")
    p.add_argument("--comments", help="YAML with QA read-aloud comments for the review table")
    p.add_argument("--out", type=Path, default=ROOT / "qa" / "reports")
    args = p.parse_args(argv)

    results = run(args.corpus, args.config, args.backend)
    args.out.mkdir(parents=True, exist_ok=True)
    stem = f"{dt.date.today().isoformat()}-{args.label}"
    (args.out / f"{stem}.md").write_text(
        report(results, args.label, args.config, args.comments), encoding="utf-8"
    )
    write_csv(results, args.out / f"{stem}-texts.csv")
    print(f"{args.out / (stem + '.md')}\n{args.out / (stem + '-texts.csv')}")


if __name__ == "__main__":
    main()
