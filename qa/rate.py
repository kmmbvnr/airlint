"""Ratings sheets for end-user evaluation (#20).

Two commands:

    uv run python qa/rate.py sheet --feature air001 qa/user-texts -- --lang ru
        Runs ``airlint check --format json`` on the folder and writes
        ``qa/ratings/<date>-<feature>.csv``: one row per finding with empty ``rating`` and
        ``comment`` columns, plus ``<same name>.meta.json`` with word counts per text.

    uv run python qa/rate.py summary qa/ratings/2026-11-30-air001.csv
        Summarises a filled sheet as Markdown: precision, false positives per 1000 words,
        missed problems and the worst messages.

Rating labels are defined in ``qa/RUBRIC.md``. To record a problem airlint did not flag,
add a row with ``rule`` = ``missed``, ``rating`` = ``missed`` and the quote in ``span``.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

RATINGS = ("useful", "right-place-bad-message", "false-positive", "debatable", "missed")
COLUMNS = (
    "text_id",
    "path",
    "line",
    "column",
    "rule",
    "severity",
    "span",
    "message",
    "rating",
    "comment",
)
SUFFIXES = {".txt", ".md", ".markdown"}
WORD = re.compile(r"\w+(?:[-’']\w+)*")
MAX_SPAN = 200  # characters quoted in the sheet; longer spans are shortened in the middle


def count_words(text: str) -> int:
    return len(WORD.findall(text))


def text_id(path: Path, root: Path) -> str:
    return path.relative_to(root).with_suffix("").as_posix()


def shorten(span: str) -> str:
    span = " ".join(span.split())
    if len(span) <= MAX_SPAN:
        return span
    half = MAX_SPAN // 2 - 2
    return f"{span[:half]} … {span[-half:]}"


def run_airlint(paths: list[Path], extra: list[str]) -> dict:
    cmd = [sys.executable, "-m", "airlint", "check", "--format", "json", *extra, *map(str, paths)]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if proc.returncode not in (0, 1):
        sys.exit(f"airlint failed (exit {proc.returncode}):\n{proc.stderr}")
    return json.loads(proc.stdout)


def git_head() -> str:
    proc = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return proc.stdout.strip() if proc.returncode == 0 else ""


def cmd_sheet(args: argparse.Namespace) -> None:
    root = Path(args.folder)
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in SUFFIXES)
    if not files:
        sys.exit(f"no .txt/.md files in {root}")
    report = run_airlint(files, args.airlint_args)

    texts = {str(p): p.read_text(encoding="utf-8-sig") for p in files}
    by_path = {str(p): p for p in files}
    rows = []
    for d in report["diagnostics"]:
        path = by_path[d["path"]]
        text = texts[d["path"]]
        rows.append(
            {
                "text_id": text_id(path, root),
                "path": d["path"],
                "line": d["line"],
                "column": d["column"],
                "rule": d["rule_id"],
                "severity": d["severity"],
                "span": shorten(text[d["start"] : d["end"]]),
                "message": d["message"],
                "rating": "",
                "comment": "",
            }
        )

    out = Path(args.out) if args.out else default_sheet_path(args.feature)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    meta = {
        "feature": args.feature,
        "date": dt.date.today().isoformat(),
        "airlint_version": report.get("version"),
        "git_head": git_head(),
        "folder": str(root),
        "airlint_args": args.airlint_args,
        "texts": {text_id(p, root): count_words(texts[str(p)]) for p in files},
    }
    meta_path = out.with_suffix(".meta.json")
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total_words = sum(meta["texts"].values())
    print(f"{out}: {len(rows)} findings in {len(files)} texts ({total_words} words)")
    print(f"{meta_path}")


def default_sheet_path(feature: str) -> Path:
    base = Path(__file__).parent / "ratings" / f"{dt.date.today().isoformat()}-{feature}.csv"
    n = 2
    path = base
    while path.exists():  # never overwrite a sheet someone may have started filling in
        path = base.with_name(f"{base.stem}-{n}.csv")
        n += 1
    return path


def ratio(num: int, den: int) -> str:
    return f"{num / den:.0%}" if den else "n/a"


def per_1000(num: int, words: int) -> str:
    return f"{1000 * num / words:.2f}" if words else "n/a"


def normalise_message(message: str) -> str:
    """Group messages that differ only in numbers or quoted text."""
    message = re.sub(r"«[^»]*»", "«…»", message)
    return re.sub(r"\d+(?:[.,]\d+)?", "N", message)


def cmd_summary(args: argparse.Namespace) -> None:
    sheet = Path(args.sheet)
    with sheet.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    meta_path = sheet.with_suffix(".meta.json")
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    words = sum(meta.get("texts", {}).values())

    bad = [r for r in rows if r["rating"] and r["rating"] not in RATINGS]
    if bad:
        labels = ", ".join(sorted({r["rating"] for r in bad}))
        sys.exit(f"unknown rating label(s): {labels}. Use one of: {', '.join(RATINGS)}")

    findings = [r for r in rows if r["rating"] != "missed"]
    missed = [r for r in rows if r["rating"] == "missed"]
    unrated = [r for r in findings if not r["rating"]]
    rated = [r for r in findings if r["rating"]]
    counts = Counter(r["rating"] for r in rated)

    out = [f"# Ratings summary: {sheet.name}", ""]
    if meta:
        out.append(
            f"Feature `{meta.get('feature')}`, airlint {meta.get('airlint_version')} "
            f"at `{meta.get('git_head')}`, {len(meta.get('texts', {}))} texts, {words} words."
        )
        out.append("")
    else:
        out += [f"⚠️ `{meta_path.name}` not found: per-1000-word rates are unavailable.", ""]
    if unrated:
        out += [f"⚠️ {len(unrated)} of {len(findings)} findings are not rated yet.", ""]

    out += [
        "| Metric | Value |",
        "|---|---|",
        f"| Findings | {len(findings)} (rated {len(rated)}) |",
        f"| Precision (useful / rated) | {ratio(counts['useful'], len(rated))} |",
        "| Real problem found (useful + right-place-bad-message) / rated | "
        f"{ratio(counts['useful'] + counts['right-place-bad-message'], len(rated))} |",
        f"| False positives per 1000 words | {per_1000(counts['false-positive'], words)} |",
        f"| Findings per 1000 words | {per_1000(len(findings), words)} |",
        f"| Missed problems | {len(missed)} |",
        "",
        "## By rule",
        "",
        "| Rule | Findings | useful | bad message | false positive | debatable | unrated | "
        "Precision | FP / 1000 words |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    by_rule: dict[str, list[dict]] = defaultdict(list)
    for r in findings:
        by_rule[r["rule"]].append(r)
    for rule in sorted(by_rule):
        rs = by_rule[rule]
        c = Counter(r["rating"] for r in rs)
        n_rated = len(rs) - c[""]
        out.append(
            f"| {rule} | {len(rs)} | {c['useful']} | {c['right-place-bad-message']} | "
            f"{c['false-positive']} | {c['debatable']} | {c['']} | "
            f"{ratio(c['useful'], n_rated)} | {per_1000(c['false-positive'], words)} |"
        )
    if not by_rule:
        out.append("| (no findings) | 0 | | | | | | | |")

    bad_messages = Counter(
        (r["rule"], normalise_message(r["message"]))
        for r in findings
        if r["rating"] == "right-place-bad-message"
    )
    out += ["", "## Top bad messages", ""]
    if bad_messages:
        for (rule, message), n in bad_messages.most_common(args.top):
            out.append(f"- {n}× **{rule}** {message}")
    else:
        out.append("None.")

    out += ["", "## False positives", ""]
    fps = [r for r in findings if r["rating"] == "false-positive"]
    for r in fps[: args.top]:
        comment = r["comment"] or "no comment"
        out.append(f"- **{r['rule']}** `{r['text_id']}`: «{r['span']}» ({comment})")
    if not fps:
        out.append("None.")

    out += ["", "## Missed", ""]
    for r in missed:
        out.append(f"- `{r['text_id']}`: «{r['span']}» ({r['comment'] or 'no comment'})")
    if not missed:
        out.append("None recorded.")
    print("\n".join(out))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sheet = sub.add_parser("sheet", help="run airlint on a folder and write a ratings sheet")
    sheet.add_argument("folder", help="folder with .txt/.md texts, e.g. qa/user-texts")
    sheet.add_argument("--feature", required=True, help="short name for the file, e.g. air001")
    sheet.add_argument("--out", help="sheet path (default qa/ratings/<date>-<feature>.csv)")
    sheet.add_argument(
        "airlint_args",
        nargs="*",
        help="extra airlint options after --, e.g. -- --mode dialogue",
    )
    sheet.set_defaults(func=cmd_sheet)

    summary = sub.add_parser("summary", help="summarise a filled ratings sheet as Markdown")
    summary.add_argument("sheet")
    summary.add_argument("--top", type=int, default=10, help="how many bad messages / FPs to list")
    summary.set_defaults(func=cmd_summary)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
