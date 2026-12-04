"""Smoke list for end-user evaluations (#20). See qa/SMOKE.md.

    uv run python qa/smoke.py

Generates awkward inputs in a temp folder, runs ``airlint check`` on each (text and JSON
output), and checks that nothing crashes: exit code as expected, JSON parses, every span is
inside the text, and the run is fast enough. Findings are allowed (exit 1) unless a case
says otherwise. Prints one line per case and exits 1 if any case fails.
"""

from __future__ import annotations

import json
import random
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

OK = (0, 1)  # clean or findings: both fine for a smoke run


@dataclass
class Case:
    name: str
    filename: str
    data: bytes
    exits: tuple[int, ...] = OK
    stderr_contains: str = ""
    max_seconds: float = 20.0
    args: list[str] = field(default_factory=list)


def u(text: str) -> bytes:
    return text.encode("utf-8")


VOCAB = (
    "в соответствии с решением общего собрания участников общества было принято новое "
    "положение о порядке подготовки и представления документов для регистрации изменений"
)


def long_paragraph(words: int) -> str:
    vocab = VOCAB.split()
    rnd = random.Random(20)
    return " ".join(rnd.choice(vocab) for _ in range(words)) + "."


MARKDOWN = """---
title: Заголовок
tags: [тест]
---
# Как установить

Текст с `инлайн-кодом` и <!-- комментарием -->, потом ссылка [сюда](https://example.com).

```python
print("Этот код не надо проверять, даже если в нём очень длинная строка без точек")
```

- Первый пункт списка.
- Второй пункт, чуть длиннее первого.
  1. Вложенный пункт.

> — Это цитата с диалогом.
> — Да.

    отступ: тоже код или продолжение списка

| Колонка | Ещё |
|---|---|
| ячейка | текст |
"""

CASES = [
    Case("empty file", "empty.txt", b"", exits=(0,)),
    Case("whitespace only", "spaces.txt", u("   \n\n\t \n")),
    Case("punctuation only", "punct.txt", u("...!!!???,,,—;:«»()")),
    Case("single word, no full stop", "word.txt", u("Привет")),
    Case("5k-word paragraph, no line breaks", "long.txt", u(long_paragraph(5000))),
    Case("UTF-8 BOM", "bom.txt", b"\xef\xbb\xbf" + u("Текст с BOM в начале.\n")),
    Case(
        "invalid UTF-8",
        "bad.txt",
        b"\xff\xfe\x00bad",
        exits=(2,),
        stderr_contains="not valid UTF-8",
    ),
    Case("CRLF line endings", "crlf.txt", u("Первая строка.\r\nВторая строка.\r\n\r\nАбзац.\r\n")),
    Case("lone CR line endings", "cr.txt", u("Первая строка.\rВторая строка.\r")),
    Case("ё and е variants", "yo.txt", u("Всё решено. Все решено. Ёлка и елка. Её нет, ее нет.")),
    Case(
        "mixed Russian/English",
        "mixed.txt",
        u("Мы обновили API и CLI, а release notes лежат в GitHub. Run `make test` перед merge."),
    ),
    Case(
        "numbers, dates, money, abbreviations",
        "numbers.txt",
        u("Встреча 12.05.2026 в 10:30, 1 500 ₽, 3,5 %, т. е. 2-й этаж, XIX век, №7, 1990-х гг."),
    ),
    Case("emoji and symbols", "emoji.txt", u("Готово 🎉 Проверьте 👉 ссылку → тут © 2026 ™.")),
    Case("Markdown: front matter, code, lists, quotes, tables", "doc.md", u(MARKDOWN)),
    Case(
        "dialogue lines",
        "dialogue.txt",
        u("Он позвонил.\n— Ты где?\n— Дома.\n– Одна?\n  – Да.\n"),
    ),
    Case("--mode dialogue", "mode.txt", u("— Ты где?\n— Дома."), args=["--mode", "dialogue"]),
    Case("--mode list", "list.txt", u("Молоко. Хлеб. Яйца."), args=["--mode", "list"]),
    Case("reStructuredText", "notes.rst", u("Заметки\n=======\n\nРабота завершена.")),
    Case(
        "unsupported extension",
        "notes.pdf",
        u("Текст."),
        exits=(2,),
        stderr_contains="unsupported file type",
    ),
]


def run(path: Path, args: list[str], fmt: str) -> tuple[int, str, str, float]:
    cmd = [sys.executable, "-m", "airlint", "check", "--lang", "ru"]
    cmd.extend([str(path), "--format", fmt, *args])
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return proc.returncode, proc.stdout, proc.stderr, time.perf_counter() - t0


def check(case: Case, folder: Path) -> list[str]:
    path = folder / case.filename
    path.write_bytes(case.data)
    problems = []
    for fmt in ("text", "json"):
        code, out, err, seconds = run(path, case.args, fmt)
        if code not in case.exits:
            stderr = err.strip()[:300]
            problems.append(f"{fmt}: exit {code}, expected {case.exits}; stderr: {stderr}")
            continue
        if "Traceback" in err:
            problems.append(f"{fmt}: traceback on stderr: {err.strip()[-300:]}")
        if case.stderr_contains and case.stderr_contains not in err:
            problems.append(f"{fmt}: stderr lacks «{case.stderr_contains}»: {err.strip()[:300]}")
        if seconds > case.max_seconds:
            problems.append(f"{fmt}: took {seconds:.1f} s (limit {case.max_seconds:.0f} s)")
        if fmt == "json" and code in OK:
            problems += check_json(out, case.data)
    return problems


def check_json(out: str, data: bytes) -> list[str]:
    try:
        report = json.loads(out)
    except json.JSONDecodeError as exc:
        return [f"json: invalid JSON ({exc})"]
    text = data.decode("utf-8-sig")
    problems = []
    for d in report.get("diagnostics", []):
        if not (0 <= d["start"] < d["end"] <= len(text)):
            problems.append(f"json: {d['rule_id']} span [{d['start']}:{d['end']}] outside the text")
        elif not text[d["start"] : d["end"]].strip():
            problems.append(f"json: {d['rule_id']} span [{d['start']}:{d['end']}] is blank")
    return problems


def main() -> int:
    failed = 0
    t0 = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="airlint-smoke-") as tmp:
        for case in CASES:
            problems = check(case, Path(tmp))
            status = "ok  " if not problems else "FAIL"
            print(f"{status} {case.name}")
            for p in problems:
                print(f"       {p}")
            failed += bool(problems)
    print(f"\n{len(CASES) - failed}/{len(CASES)} ok in {time.perf_counter() - t0:.1f} s")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
