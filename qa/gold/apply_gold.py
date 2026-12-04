"""Turn annotated read-aloud copies into reference breath-point offsets in corpus sidecars (#65).

    uv run python qa/gold/apply_gold.py            # check only
    uv run python qa/gold/apply_gold.py --write    # update corpus/**/<id>.yaml

Each ``qa/gold/<id>.txt`` is the corpus text ``<id>.txt`` with two markers inserted:

* ``‖`` an inhale (breath point);
* ``/`` a pause without an inhale.

The script strips the markers, checks that what remains is exactly the corpus text, and records
each marker as a character offset into the original text (the position where it was inserted).
"""

from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
GOLD = Path(__file__).resolve().parent
INHALE, PAUSE = "‖", "/"
FIELDS = ("breath_points", "pauses_no_breath", "breath_points_source")
SOURCE = "ai-annotator (claude-opus-5-5, silent reading), unverified"


def parse(annotated: str) -> tuple[str, list[int], list[int]]:
    text, inhales, pauses = [], [], []
    pos = 0
    for ch in annotated:
        if ch == INHALE:
            inhales.append(pos)
        elif ch == PAUSE:
            pauses.append(pos)
        else:
            text.append(ch)
            pos += 1
    return "".join(text), inhales, pauses


def align(annotated: str, original: str) -> str | None:
    """Re-insert the markers into ``original``, treating any two space characters as equal.

    Corpus texts keep typographic spaces (U+2009, U+202F, U+2007…) around dashes; annotated
    copies typed by hand use plain spaces. Returns the annotated text with the original's exact
    characters, or None if the texts differ in anything but spaces.
    """
    out, i = [], 0
    for ch in annotated:
        if ch in (INHALE, PAUSE):
            out.append(ch)
            continue
        if i >= len(original):
            return None if ch.strip() else "".join(out)
        o = original[i]
        if ch == o or (ch.isspace() and o.isspace()):
            out.append(o)
            i += 1
        else:
            return None
    if original[i:].strip():
        return None
    return "".join(out) + original[i:]


def sidecar_block(tid: str, inhales: list[int], pauses: list[int]) -> str:
    data = {
        "breath_points": inhales,
        "pauses_no_breath": pauses,
        "breath_points_source": SOURCE,
    }
    return yaml.safe_dump(
        data, allow_unicode=True, width=100, default_flow_style=None, sort_keys=False
    )


def strip_fields(yaml_text: str) -> str:
    """Remove previously written gold fields (top-level keys and their continuation lines)."""
    out, skipping = [], False
    for line in yaml_text.splitlines(keepends=True):
        if any(line.startswith(f"{f}:") for f in FIELDS):
            skipping = True
            continue
        if skipping and (line.startswith(" ") or line.startswith("-")):
            continue
        skipping = False
        out.append(line)
    return "".join(out)


def report_spans(text: str, inhales: list[int], limit: float) -> None:
    """Print stretches between consecutive reference inhales that the engine times above limit."""
    from airlint import analyze_text  # imported lazily: the converter itself needs only yaml

    bounds = [0, *inhales, len(text.rstrip())]
    for a, b in itertools.pairwise(bounds):
        seconds = analyze_text(text[a:b], lang="ru").summary.get("speech_seconds", 0.0)
        if seconds > limit:
            snippet = " ".join(text[a:b].split())
            print(f"    {seconds:4.1f} s without a reference inhale: «{snippet[:160]}»")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--write", action="store_true", help="update the corpus sidecars")
    p.add_argument(
        "--spans",
        type=float,
        metavar="SECONDS",
        help="list stretches between reference inhales longer than SECONDS of speech (engine)",
    )
    args = p.parse_args(argv)
    failed = 0
    for g in sorted(GOLD.glob("*.txt")):
        tid = g.stem
        hits = list((ROOT / "corpus").rglob(f"{tid}.txt"))
        if len(hits) != 1:
            print(f"{tid}: corpus text not found")
            failed += 1
            continue
        original = hits[0].read_text(encoding="utf-8")
        annotated = g.read_text(encoding="utf-8")
        fixed = align(annotated, original)
        if fixed is not None and fixed != annotated:
            g.write_text(fixed, encoding="utf-8")  # keep the corpus's exact space characters
            annotated = fixed
        stripped, inhales, pauses = parse(annotated)
        if stripped.rstrip("\n") != original.rstrip("\n"):
            i = next(
                (k for k, (a, b) in enumerate(zip(stripped, original, strict=False)) if a != b),
                min(len(stripped), len(original)),
            )
            got, want = stripped[i - 20 : i + 20], original[i - 20 : i + 20]
            print(f"{tid}: text differs at offset {i}: «{got}» vs «{want}»")
            failed += 1
            continue
        inhales = [o for o in inhales if o < len(original.rstrip())]
        print(f"{tid}: {len(inhales)} inhales, {len(pauses)} pauses without inhale")
        if args.spans:
            report_spans(original, inhales, args.spans)
        if args.write:
            side = hits[0].with_suffix(".yaml")
            body = strip_fields(side.read_text(encoding="utf-8")).rstrip("\n") + "\n"
            side.write_text(body + sidecar_block(tid, inhales, pauses), encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
