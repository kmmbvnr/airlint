# Reference breath points (#65)

**These are not human gold.** The five annotated texts here are a *reference* annotation by an AI
annotator: claude-opus-5-5 in the QA session, reading silently and judging where a natural reader
breathes. No audio, no human verification yet. The sidecars say so in `breath_points_source:
"ai-annotator (claude-opus-5-5, silent reading), unverified"`.

| File | Corpus text |
|---|---|
| `lit-bunin-dykhanie.txt` | Бунин, «Лёгкое дыхание», opening (long periods) |
| `lit-chekhov-toska.txt` | Чехов, «Тоска», opening (narration + dialogue) |
| `nf-aurora.txt` | Wikipedia, «Полярное сияние» |
| `nf-antibiotics.txt` | Wikipedia, «Антибиотики» |
| `ai-claude-opus-5-5-infostyle-aurora.txt` | Claude, infostyle prompt, same topic as `nf-aurora` |

## Format

Each file is the corpus text with two markers inserted:

- `‖` an inhale, wherever the reader takes a breath;
- `/` a pause without an inhale (a comma read through, a dash, a full stop between two short
  sentences said on one breath).

Put a marker right after the punctuation, before the space: `давно.‖ Выехали`, `облепленные снегом,/ видит`.
Spaces don't need to match exactly: the converter restores the corpus's own space characters (thin
spaces around dashes etc.).

## Verifying by reading aloud (owner)

1. Read the text aloud at a natural pace, ideally recording yourself and listening back.
2. Move, add or remove `‖` and `/` in the `.txt` file here. Change nothing else.
3. Convert and check:

   ```sh
   uv run python qa/gold/apply_gold.py              # check that the text still matches the corpus
   uv run python qa/gold/apply_gold.py --spans 8    # list stretches > 8 s of speech without an inhale
   uv run python qa/gold/apply_gold.py --write      # write breath_points / pauses_no_breath to the sidecars
   ```

4. After a human verification, change `SOURCE` in `apply_gold.py` (e.g. `"human (owner), read aloud,
   recorded 2026-…"`) and re-run `--write`. Then regenerate the manifest:
   `uv run python corpus/tools/build_manifest.py`.
5. Re-run the comparison: `uv run python qa/evaluate.py --label breath-ref`. The section is "Breath points
   vs reference annotation".

Offsets are character positions in the corpus `.txt` (Python string indices) where the marker was
inserted.
