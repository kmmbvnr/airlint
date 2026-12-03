# English prose acceptance

**Final verdict: pass on [8bccba6](https://github.com/kmmbvnr/airlint/commit/8bccba68f6e2c899aa593d1ba8ba051b4a6ed3b7).** A fresh wheel passed rules and real offline Kokoro checks in TXT and Markdown. The cross-item warning is gone in both arrow fixtures. The continuous pitch positive and the positive inside a single item survive. The integrated suite passed 653 tests, including 108 golden controls.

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

At this rules-only revision English TTS exited 2 and explicitly identified Silero as Russian. The integrated acoustic results follow.

## Integrated real-model results

Built the wheel from dee66e35686997a5a10970165c7be4f82037a255, installed its english-neural extra in a new Python 3.12.13 environment on macOS arm64, and ran outside the checkout. Installed versions were airlint 0.1.0, ONNX 1.23.2, ONNX Runtime 1.32.0, NumPy 2.5.5 and pySBD 0.3.4. Acquisition through the wheel CLI populated a fresh cache with the quantized graph, vocabulary and af_heart voice. Inference used those checked files offline. An empty offline cache exited 2 and named the acquisition command. English configuration via YAML matched explicit --lang en. Default Russian and explicit ru produced byte-identical JSON with the installed Russian parser available.

| Passage | Rules speech | Kokoro speech | Editorial result |
|---|---:|---:|---|
| Repeated review draft | 7.565 s | 9.250 s | Kokoro gave PRO001 [0,139), six sentences, correlation 0.981. All 24 tokens received predicted durations and the API returned 45 pitch estimates. Both modes warned about the repeated cadence. |
| Edited counterpart | 6.468 s | 7.275 s | No warning from either backend. |
| Human Douglass excerpt | 5.915 s | 6.150 s | No warning from either backend. |
| Three short arrows and following prose | 6.806 s | 6.975 s | Four separate sentences; neither backend flagged the list. |
| Markdown with a genuinely long arrow item | 17.684 s | 20.500 s | AIR001 stayed at [30,277) in both modes. It includes only the long item. |

Each backend processed all 52 frozen TXT/Markdown files. On each of the 26 TXT inputs, its CLI and Python API agreed exactly on rule IDs, offsets and messages. Relative to rules, Kokoro added one PRO001 and removed one RHY001, both on the repeated review draft. Every other TXT finding retained its rule and offsets. No unsuitable English warning appeared on either set of deliberate commands. The frozen PRO001 negatives cover differing rhythms and a change of topic. The original plain-text arrow control was silent. The full per-format comparison below corrects the initial Markdown assessment. These results describe a single synthetic US voice and a small test set; they do not measure agreement with human listeners.

To reproduce, install the wheel with its english-neural extra and run the following commands. Use an empty AIRLINT_CACHE with AIRLINT_OFFLINE=1 to check the missing-model error before acquisition. The fixture text and the historical rules results are linked above.

```sh
airlint models download kokoro-en-v1
AIRLINT_OFFLINE=1 airlint check --lang en --backend tts --format json cases.txt cases.md
airlint check --lang en --backend rules --format json cases.txt cases.md
```


## Supplemental Markdown list regression

The PM supplied a second arrow passage after the initial 52-file run. Prepend ten blank lines and save the following text as both TXT and Markdown. Run each format under rules and TTS. For the continuous positive, save the frozen QA review draft as one paragraph in each format.

```text
→ Compare the first set of results
→ Review the second set with the team
→ Write down the remaining differences
When the problems recur, notify the editor.
```

At dee66e3, four distinct breath groups and no AIR001 were correct in both formats. Kokoro nevertheless raised PRO001 [12,164), correlation 0.928, across the three Markdown items and the following prose. The identical TXT was silent. The continuous review paragraph retained PRO001 [0,139), correlation 0.981, in both formats. The initial verdict also missed a distinct PRO001 on the original Markdown arrow control, [13,99). Its TXT counterpart was silent. The earlier aggregate rule table counts TXT, so it did not reveal the Markdown-only difference.

## Final clean wheel after the Markdown repair

Built and installed the wheel from 8bccba68f6e2c899aa593d1ba8ba051b4a6ed3b7 into another fresh Python 3.12 environment. Replayed the 52 frozen files under each backend, compared both public APIs, checked the empty-cache error, and verified default Russian against explicit ru. Replayed six supplemental files under each backend using the same cached real af_heart model offline.

| Supplemental control | Final TXT | Final Markdown |
|---|---|---|
| Exact four lines after ten blank lines | Four groups; no AIR001 or PRO001 | Four groups; no AIR001 or PRO001 |
| Continuous six-sentence review paragraph | PRO001 [0,139), correlation 0.981 | PRO001 [0,139), correlation 0.981 |
| Same paragraph inside one arrow item | PRO001 [2,141), correlation 0.981 | PRO001 [2,141), correlation 0.981 |

On the original 52 files the only change to the neural findings was removal of the false cross-item PRO001 [13,99) on the original Markdown arrow fixture. The original rules findings were unchanged. All 26 TXT comparisons matched their respective CLI/API outputs under both backends. The full suite passed all 653 tests, and the golden suite passed all 108 separately.
