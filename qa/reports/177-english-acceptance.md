# English prose acceptance

The rules wheel at [d442594](https://github.com/kmmbvnr/airlint/commit/d44259420f4b0022869fa9980617bfb53c499cb4) found both kinds of deliberately difficult draft. It recommended rewriting a long administrative request and flagged the repeated cadence of two six-sentence runs. The corresponding edits, the short emergency instructions and the human passage were silent. These are editorial judgments on a small, constructed sample.

## Inputs and checks

The [independent QA fixtures](../controls/english/qa-acceptance.json) cover eleven passages. The [15 research controls](https://github.com/kmmbvnr/airlint/blob/d28b9a04c588cb52860d13b3da18a7baff4eade2/docs/research/spikes/english-controls.yaml) include an attributed public-domain sentence from Frederick Douglass, AI-authored prose, and pronunciation contrasts. Each input ran as TXT and as Markdown preceded by a heading. Every checked diagnostic had a non-empty original source slice. All 26 plain-text files produced identical rule IDs, offsets and messages via the CLI and check_text. All research reference offsets were checked against the original strings.

| Rule | Findings in the 26 frozen TXT inputs | Writer reading |
|---|---:|---|
| AIR001 | 2 | The administrative draft and the genuinely long arrow item both merit restructuring. |
| AIR002 | 1 | Correctly identifies inspector … signed across the long insertion (6.1 s). |
| ART001 | 2 | Both dense consonant junctions are local and audible; sixths sprang is exactly [4,17). The smoother alternative is silent. |
| ART002 | 0 | A supplementary alliteration control, “Peter packed purple paper parcels,” produced the expected five-onset warning. |
| ART003 | 1 | Four consecutive stressed words in “sixth strict test starts” create a real difficulty. The adjacent ART001 finding gives the clearer edit. |
| RHY001 | 2 | Both repetitive drafts offer reasonable places to vary the cadence. Neither set of deliberate short commands was flagged. |
| RHY002 | 0 | No labelled positive in the frozen set. A supplementary sequence of ten mostly one-word sentences drew RHY001 and RHY003 only. |
| RHY003 | 2 | Both six-sentence repetitions were identified. The messages report sentence-final falls from the rules model. |
| RHY004 | 0 | A supplementary five-sentence “Every morning…” passage was audibly repetitive and silent. Lexical repetition alone does not establish the equal-duration criterion. A positive was not demonstrated in this reading sample. |

The frozen set produced no clear false alarms. Zero findings on a rule without a positive control do not establish its sensitivity. The Douglass excerpt is one sentence; this sample cannot support a human-prose precision estimate.

## Source boundaries and lexical uncertainty

On the baseline 243713c the CLI exited with an unsupported-language error. On 11d6013 English rules ran but the reconstructed long arrow item was still joined to surrounding text. With the shared list fix integrated, its warning shrank from [2,319) to [19,266), or [30,277) after the Markdown heading. The three short unpunctuated items and ordinary prose start at 2, 32, 60 and 89 in TXT. Inline arrows and ordinary line wraps stayed within the prose. Numbered plain-text items retained their breaks. In Markdown a line continuing a numbered item without a blank line can belong to that item under Markdown list parsing.

Doctor before a name and the contraction can't retain their original spans. The initialism FBI stayed silent. The noun and verb record received different stresses. Ambiguous read retained two pronunciations, Жанна none, and Qelvyn an estimated pronunciation. None triggered an unsupported stress-chain instruction. English timing on an unpronounced name remains incomplete.

## Wheel reproduction

Build with `uv build --wheel --out-dir /tmp/airlint-en-wheel`, create a fresh Python 3.12 environment and install the resulting wheel. Run outside the checkout. Verified imports came from site-packages. The default Russian result was byte-identical to explicit ru on the same input using the cached Russian parser. The reviewed revision passed all 641 tests, including 108 golden controls.

```sh
airlint check --lang en --format json cases.txt cases.md
airlint check --lang en --backend tts --format json cases.txt
python -c 'import airlint; print(airlint.check_text("The sixths sprang from the strings.", lang="en"))'
```

At this rules-only revision English TTS exited 2 and explicitly identified Silero as Russian. Real English acoustic acceptance is tracked in #178.
