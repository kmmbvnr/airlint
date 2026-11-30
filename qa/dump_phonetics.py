"""Dump the Russian phonetic pipeline for human review (#27).

    uv run python qa/dump_phonetics.py qa/user-texts            # → qa/reports/phonetics/<id>.txt
    uv run python qa/dump_phonetics.py some.txt --stdout

Reads each file the way the linter does (Markdown code and front matter masked), runs the
public backend (``get_backend("ru")``: segment → stress → phonemize) and prints, per sentence:

    ¶2 S3 [412:497] Сначала было весело.
      Сначала        → сначала        → снач+ала        → sna.ˈʨa.lə
      было           → было           → б+ыло           → ˈbɨ.lə
      весело         → весело         → в+есело         → ˈvʲe.sʲɪ.lə
      ‖ full_stop

Columns: surface (the original text slice) → normalised → stressed (``+`` before the stressed
vowel) → phonemes (syllables split by ``.``, ``ˈ`` before a stressed syllable). Markers after
the phonemes: ``[fn]`` function word, ``[exp]`` produced by number/abbreviation/Latin expansion.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from airlint.lang import get_backend
from airlint.phonetics import Pause, Text, Token
from airlint.sources import SUPPORTED_SUFFIXES, read_source

OUT_DIR = Path(__file__).parent / "reports" / "phonetics"


def syllables(token: Token) -> str:
    parts = []
    for syl in token.syllables:
        mark = "ˈ" if syl.stressed else ""
        parts.append(mark + "".join(p.symbol for p in syl.phonemes))
    return ".".join(parts)


def one_line(s: str) -> str:
    return " ".join(s.split())


def dump(text: Text, original: str) -> str:
    out = []
    for pi, para in enumerate(text.paragraphs, 1):
        for si, sent in enumerate(para.sentences, 1):
            src = one_line(original[sent.start : sent.end])
            out.append(f"¶{pi} S{si} [{sent.start}:{sent.end}] {src}")
            for item in sent.items:
                if isinstance(item, Pause):
                    out.append(f"  ‖ {item.kind}")
                    continue
                flags = ("[fn]" if item.is_function_word else "") + (
                    "[exp]" if item.expanded else ""
                )
                surface = one_line(original[item.start : item.end])
                out.append(
                    f"  {surface:<14} → {item.norm:<14} → {item.stressed_form:<15} → "
                    f"{syllables(item)} {flags}".rstrip()
                )
        out.append("")
    return "\n".join(out)


def run(path: Path, backend) -> tuple[str, int]:
    source = read_source(str(path))
    text = backend.analyze(source.lint_text)
    n_tokens = sum(1 for _ in text.tokens)
    header = f"# {path.name}: {sum(1 for _ in text.sentences)} sentences, {n_tokens} tokens\n\n"
    return header + dump(text, source.text), n_tokens


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("paths", nargs="+", help=".txt/.md files or folders")
    parser.add_argument("--out", type=Path, default=OUT_DIR, help="output folder")
    parser.add_argument("--stdout", action="store_true", help="print instead of writing files")
    args = parser.parse_args(argv)

    files: list[Path] = []
    for p in map(Path, args.paths):
        if p.is_dir():
            files += sorted(f for f in p.rglob("*") if f.suffix.lower() in SUPPORTED_SUFFIXES)
        else:
            files.append(p)

    backend = get_backend("ru")
    if not args.stdout:
        args.out.mkdir(parents=True, exist_ok=True)
    for f in files:
        result, n_tokens = run(f, backend)
        if args.stdout:
            sys.stdout.write(result)
        else:
            target = args.out / f"{f.stem}.txt"
            target.write_text(result, encoding="utf-8")
            print(f"{target}: {n_tokens} tokens")


if __name__ == "__main__":
    main()
