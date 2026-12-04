# QA: end-user evaluation kit

QA judges how well airlint works for a writer on real texts (see `docs/WORKFLOW.md`,
"QA = the end user"). One evaluation, start to finish:

```sh
git fetch && git switch --detach origin/main && uv sync
uv run python qa/smoke.py                                      # 1. edge inputs, < 2 min
uv run python qa/rate.py sheet --feature air001 qa/user-texts -- --lang ru  # 2. findings → ratings sheet
# 3. read every finding aloud, fill `rating` + `comment` (qa/RUBRIC.md); add `missed` rows
uv run python qa/rate.py summary qa/ratings/<date>-air001.csv  # 4. Markdown summary
# 5. write qa/reports/<date>-<feature>.md; file bug (role:dev) / tuning (role:research) issues
```

| Path | What |
|---|---|
| `RUBRIC.md` | Labels for one finding, with worked Russian examples |
| `SMOKE.md`, `smoke.py` | Edge inputs re-run on every evaluation |
| `rate.py` | `sheet`: airlint → CSV with one row per finding; `summary`: precision, FP/1000 words, missed, worst messages |
| `user-texts/` | 16 texts a writer would check, provenance in `MANIFEST.yaml` |
| `ratings/` | Filled sheets (`<date>-<feature>.csv` + `.meta.json` with word counts) |
| `reports/` | Evaluation reports |

`user-texts/` is for judging, not tuning: don't adjust thresholds until these texts come out clean.
Use the research corpus (`corpus/`, #3) for that.
