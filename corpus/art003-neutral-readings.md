# ART003 scores under the frozen and revised labels

On the same 94 Russian defect texts, airlint found 9 required ART003 spans under both label sets. The [PM decision](https://github.com/kmmbvnr/airlint/issues/196) makes two previously required findings optional for a neutral reading. That changes the recall denominator. Every source text, its provenance and all 13 engine findings were held fixed.

| Label set | Required spans | Hits | Misses | Recall | Findings | False positives | Precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Frozen](https://github.com/kmmbvnr/airlint/tree/1e16750dd844134a945c6ac264c73606ebf3a58b/corpus/defects) | 12 | 9 | 3 | 75% | 13 | 4 | 69.2% |
| [Revised](https://github.com/kmmbvnr/airlint/commit/592095ae15d7daca46879bf527aea16b86b20d16) | 10 | 9 | 1 | 90% | 13 | 4 | 69.2% |

The four false positives were one finding on air001-02-prikaz, two on air001-03-otchet and one on air002-01-otchet. Neither optional control fired. The table scores overlapping spans with the repository's QA evaluator. Historical QA reports retain the scores for their own engine revisions.

| Case | Observed on the pinned rules backend | Scoring decision |
|---|---|---|
| -04, Дед Пётр в тот день ждал гостей. | Silent. The demonstrative can be weak in a neutral reading. Emphasis on тот permits a stronger clash. | Optional contrastive stress. Either silence or ART003 is acceptable. |
| -06, Всё это по переосвидетельствованию решили позже. | Silent. Six consecutive weak syllables span the last syllable of э́то, the preposition по and the beginning of переосвиде́тельствованию. | Required positive. The seven-syllable threshold misses this awkward stretch. |
| -09, Мы получили неудовлетворительную оценку. | Silent. The final ли of получи́ли plus не-у-до-вле-тво before the stressed syllable give six. The collocation permits a fluent reading. | Six-syllable measurement control. Either silence or ART003 is acceptable. |

These judgements concern a neutral reading and were reviewed by the PM. They have no independent listener ratings. On this run the four-stress control -03 fired, as did the seven- and eight-unstressed-syllable controls -12 and -08. Those hits and the -06 miss show the sensitivity cost of the current threshold.

## Reproduce

From the revision containing this report, use the installed Russian rules backend and default RUAccent. The commands reuse one set of diagnostics and compare the old sidecars by ID.

```sh
old_dir=$(mktemp -d)
git archive 1e16750dd844134a945c6ac264c73606ebf3a58b corpus/defects | tar -x -C "$old_dir"
PYTHONPATH=qa uv run --locked python - "$old_dir" <<'PY'
import sys
from dataclasses import replace
from pathlib import Path
from evaluate import defects_scores, load_corpus, run

old = {key: (meta, text) for key, meta, text in load_corpus(Path(sys.argv[1]) / "corpus/defects")}
rows = run(Path("corpus/defects"), None, "rules")
assert set(old) == {row.id for row in rows}
assert all(row.text == old[row.id][1] for row in rows)
frozen = [replace(row, meta=old[row.id][0]) for row in rows]
for label, results in [("frozen", frozen), ("revised", rows)]:
    print(label, defects_scores(results, ["ART003"])["ART003"])
PY
```
