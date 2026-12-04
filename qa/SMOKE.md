# Smoke list

Re-run at the start of every evaluation, on `main`, before reading any findings:

```sh
git fetch && git switch --detach origin/main && uv sync
uv run python qa/smoke.py        # ~2 s today; must stay under 2 minutes
```

`qa/smoke.py` writes each input to a temp folder, runs `airlint check --lang ru` with `--format text` and
`--format json`, and checks:

- the exit code (0 or 1 is fine for normal inputs; specific codes for error inputs);
- no Python traceback on stderr;
- the JSON parses, and every diagnostic span lies inside the text and is not blank;
- each run takes under 20 s.

It prints `ok`/`FAIL` per case and exits 1 if any case fails. A failure is a `bug` issue
(role:dev) with the case name, the input (from `smoke.py`) and the output.

| Case | Input | Expected |
|---|---|---|
| empty file | `empty.txt`, 0 bytes | exit 0, no findings |
| whitespace only | spaces, tabs, blank lines | no crash |
| punctuation only | `...!!!???,,,—;:«»()` | no crash |
| single word, no full stop | `Привет` | no crash |
| 5k-word paragraph | one line, 5000 words, one full stop | no crash, < 20 s (expect AIR001) |
| UTF-8 BOM | BOM + text | BOM is not column 1; spans valid |
| invalid UTF-8 | `\xff\xfe\x00bad` | exit 2, `not valid UTF-8` |
| CRLF line endings | `\r\n` | spans valid |
| lone CR | `\r` | spans valid |
| ё / е variants | «Всё решено. Все решено. Ёлка и елка…» | no crash |
| mixed RU/EN | API, CLI, release notes, inline code | no crash |
| numbers, dates, money | `12.05.2026 в 10:30, 1 500 ₽, 3,5 %, т. е., XIX век, №7` | no crash |
| emoji and symbols | 🎉 👉 → © ™ | spans valid (code points) |
| Markdown | front matter, inline code, HTML comment, fenced code, nested lists, quoted dialogue, indented block, table | no crash; no finding inside code or front matter |
| dialogue lines | narration + «—» and indented «–» lines | no crash |
| `--mode dialogue` / `--mode list` | short texts | no crash |
| reStructuredText | heading and Russian paragraph | no crash, valid spans |
| unsupported extension | `notes.pdf` | exit 2, `unsupported file type` |

When a feature lands, also skim the text output of the Markdown and 5k-word cases by eye: findings
inside code blocks, or a single finding spanning 5000 words, are bugs even if the script says `ok`.
