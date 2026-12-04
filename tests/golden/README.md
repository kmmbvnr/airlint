# Golden cases

Acceptance tests written from `docs/CONCEPT.md` before the code exists (#11). Each file in
`cases/` holds one short Russian text and what airlint must or must not report on it.

## Run

```sh
uv run pytest tests/golden -rxXf
# before the package has pytest/pyyaml as dev dependencies:
uv run --with pytest --with pyyaml pytest tests/golden -rxXf
```

`-rx` prints the reason for every xfail: rules that aren't implemented yet, or disputed cases.

## Case format

```yaml
id: rhy001-telegraph-concept          # must equal the file name
text: "Это не просто инструмент. Это свобода. Быстро. Точно. Без компромиссов."
lang: ru                              # optional, corpus default ru
mode: prose                           # prose | dialogue | list, default prose
expect:                               # each entry must be matched by at least one diagnostic
  - rule: RHY001
    span_contains: "Быстро. Точно."   # text[start:end] contains this substring
  - rule: ART001
    span_overlaps: "встреч с шестью"  # the diagnostic span overlaps this substring
expect_not: [AIR001]                  # these rules must not fire anywhere in the text
expect_inhale_after: ["вопроса;"]     # a breath-group boundary right after this substring
expect_no_inhale_after: ["знаю,"]     # no breath-group boundary right after this substring
requires: [AIR002]                    # skip (xfail) the whole case until these rules exist
disputed: [AIR001]                    # see below
source: "CONCEPT.md, chopped telegraph"
qa_note: "What I heard reading it aloud."
```

- **Optional TTS cases.** Set `backend: tts` to run with Silero durations and pitch. These cases skip when torch or the cached model is missing. The default backend is `rules`.
- **Implemented rules.** The runner reads `airlint.rules.REGISTRY[rule].implemented`. Expectations
  about unimplemented rules are pending. A case with pending parts is `xfail`, but its implemented
  parts are still checked, and a failure there fails the test.
- **`requires`.** Some expectations only make sense with a later feature. Example: an inhale after a
  long subject with no comma needs the syntax model from #8, so the case says `requires: [AIR002]`.
- **Breath checks.** These use `airlint.analyze_text(text, lang, mode)`, which returns breath groups
  with `start`/`end` offsets. Group ends, except the last, are inhale points. "Right after" means
  only spaces and punctuation lie between the substring and the boundary. Pending until AIR001 exists.
- **`disputed`.** The expectation is QA's reading, and it differs from the concept. `qa_note` explains
  why. A failure that involves only the disputed rules (`breath` for the inhale checks) is `xfail`
  until the PM decides. Then the case is fixed one way or the other and the flag is removed.
- **Self-checks** run without airlint: schema, unique ids, ≥ 40 cases, and an undisputed positive plus
  a negative case for every rule.

## Adding a case

Read the text aloud first. Name the file `<rule>-<slug>.yaml`. Write the expected result and, in
`qa_note`, what you actually heard. Keep the text short, and keep it focused on one rule.
