# Level 2 retest after the four continuity and breath-cue fixes

The breath reference is an unverified AI reading. The editorial ratings below are a silent reading of Russian prose.

On [5dbd241](https://github.com/kmmbvnr/airlint/commit/5dbd241b52f01a324128d5691059bc466389b749), the default TTS voice emits 21 pitch warnings on the writer sample. Ten are useful, eight debatable and three false positives. All nine originally useful highlights keep their exact offsets. The tenth is a shorter, actionable highlight in the tea article. Keep TTS optional. It still misses two long, unpunctuated passages that the rules backend catches.

## Writer findings

Used 187 corpus inputs with their original mode and sidecars, plus the 16 original user documents, frozen at [3e5b794](https://github.com/kmmbvnr/airlint/tree/3e5b79410b2a7176df976ccd4f81d8050df417d7). The [comparison sheet](../ratings/131-level2.csv) lists all 44 original PRO001 ratings and the two newly bounded findings by passage, rule and half-open source offsets. It also records the 20 originally rated backend-specific AIR/RHY findings. All 20 still match their original spans on their rated backend.

The [pre-fix engine](https://github.com/kmmbvnr/airlint/commit/789393eb22e581dd3d6311edb3cdb8dd90d50375) reproduces 43 of the 44 historical PRO001 spans. The coffee article at [1015,1670) was already silent. Across the four fixes, 19 spans survived exactly (nine useful, eight debatable, two false positives), and 24 old spans disappeared (22 false positives, one debatable and one with a poor message). Two of those passages acquired narrower spans.

| Changed passage | Before → after | Editorial reading |
|---|---|---|
| Default AI aurora | [452,764) → [534,764) | False positive. The paragraph boundary is fixed. The three statements move from collision to light emission and then to colour. The emphasis already changes naturally. |
| Infostyle AI tea | [330,538) → [330,440) | Useful. The warning now ends before the historical digression. The matched green and black tea sentences could be combined as «Зелёный чай почти не окисляют, чёрный — полностью». |

## Voice and boundary controls

Used the installed Silero v5_cis_base model, time scale 0.86, default syntax, and explicit speaker settings. In the quarterly report both voices retain four consecutive sentences at [0,249), with correlations of 0.695 (ru_dmitriy) and 0.826 (ru_ekaterina). The punchline loses the spurious ru_ekaterina [0,243) warning (previously 0.759). The default voice remains silent. The default voice also drops the README [740,974) span across fenced code and the Bunin [135,311) span across the narrator and direct speech. Both voices are silent on those two documents after the fix.

For ru_dmitriy the vaccine file goes from 30 to 29 groups. The optional breath at 293, between «форм микроба» and the next long alternative, survives. The breaks after «естественным» (768) and «предотвращения» (1390) disappear. The new end at 790 follows the complete phrase «или „диким“ патогеном» before the next alternative. All 27 rules-backend end offsets remain fixed.

## AIR001 and the breath reference

Precision below excludes explicitly acceptable secondary findings. The revised corpus replaces an optional-inhale positive with a pump-repair positive. Its results are reported separately.

| Engine and labels | Rules recall | Rules precision | TTS recall | TTS precision |
|---|---:|---:|---:|---:|
| 789393e, frozen #79 | 9/10 | 9/9 | 7/10 | 7/8 |
| 5dbd241, frozen #79 | 9/10 | 9/9 | 7/10 | 7/8 |
| 5dbd241, revised corpus | 10/10 | 10/10 | 8/10 | 8/9 |

On both revisions, rules matches 99 of 126 reference inhales out of 151 predictions (66% precision, 79% recall). TTS matches 100 of 126 out of 156 (64%, 79%). The five passages and two-word matching tolerance are identical. The two vaccine improvements occur outside this reference sample.

The legal and safety instructions still miss AIR001 with TTS. In the safety instruction «и приспособлений» occupies a one-second group. The morning-walk negative still gets AIR001 for a group of 8.28 seconds, including pauses, with 7.37 seconds of speech and no air exhaustion. [Missed instructions #155](https://github.com/kmmbvnr/airlint/issues/155) · [Morning-walk false alarm #156](https://github.com/kmmbvnr/airlint/issues/156)

## Verification

Run from the checkout containing the #159 evaluator fix, with the neural extra and Silero model installed. The frozen runs use the historical evaluator and all 187 frozen texts on both engines. The revised runs use the fixed evaluator, the four-fix engine, and the defect labels archived at 5dbd241. The four-fix checkout passed all 554 tests, including both neural golden controls. Running the golden suite separately passed all 108.

```sh
run=$(mktemp -d)
mkdir "$run/input" "$run/harness" "$run/revised-input"
git archive 3e5b794 corpus qa/user-texts | tar -x -C "$run/input"
git archive 26f9414 qa/evaluate.py | tar -x -C "$run/harness"
git archive 5dbd241 corpus/defects | tar -x -C "$run/revised-input"
for rev in 789393e 5dbd241; do
  mkdir "$run/$rev"
  git archive "$rev" src | tar -x -C "$run/$rev"
  export PYTHONPATH="$run/$rev/src"
  for b in rules tts; do
    .venv/bin/python "$run/harness/qa/evaluate.py" --corpus "$run/input/corpus" --backend "$b" --label frozen --out "$run/$rev/frozen-$b"
  done
done
export PYTHONPATH="$run/5dbd241/src"
for b in rules tts; do
  .venv/bin/python qa/evaluate.py --corpus "$run/revised-input/corpus/defects" --backend "$b" --label revised --out "$run/5dbd241/revised-$b"
done
.venv/bin/python -m airlint check --backend tts --format json "$run/input/qa/user-texts"
for speaker in ru_dmitriy ru_ekaterina; do
  printf 'tts:\n  speaker: %s\n' "$speaker" > "$run/$speaker.yaml"
  .venv/bin/python -m airlint check --backend tts --format json --config "$run/$speaker.yaml" "$run/input/corpus/defects/none-01-punchline.txt" "$run/input/corpus/defects/rhy004-03-report.txt" "$run/input/qa/user-texts/ai-readme-cli-tool.md" "$run/input/corpus/human/literary/lit-bunin-antonovskie.txt" "$run/input/corpus/human/nonfiction/nf-vaccine.txt" > "$run/$speaker.json"
done
.venv/bin/python -m pytest -q tests/golden
```

For the per-finding sheet, use the pinned evaluator's run(corpus, None, backend) findings and the user-text CLI JSON. Match each (passage ID, rule, start, end) against [the original ratings](https://github.com/kmmbvnr/airlint/blob/26f9414ab9086fd5955fa15f8049867b333e61a8/qa/ratings/2026-12-03-level2.csv).
