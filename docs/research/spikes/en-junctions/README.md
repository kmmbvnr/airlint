# Five-consonant English junction controls

The first three sentences reproduce the [issue report and its easier edits](https://github.com/kmmbvnr/airlint/issues/239). The remaining controls were authored for this study by GPT-6 (Codex), 2026-12-04, CC0-1.0. Prompt: write neutral US English sentences showing difficult or fluent consonant junctions and plausible borderline cases, then reserve independent checks. These are editorial expectations, without listener ratings. Score ART001 only where it overlaps the named span. The developer and researcher use the dev rows. QA owns the reserved rows and can assess them independently.

Compare (1) the existing English cutoff, (2) a five-consonant cutoff, and (3) a five-consonant exception requiring two adjacent oral stops with different primary places, plus a fricative on either side of the stop pair within the junction. For all three require support across every dictionary variant and a coda and onset. The narrower hypothesis models rapid changes of constriction in the reported S P T | SH R sequence. Test the hypothesis against independently composed difficult cases and ordinary prose. The source corpus for the ordinary-prose scan is the development-only English panel from #222. Leave the 92 held-out passages uninspected.

## Disposition

Retain the current six-phone cutoff. The reported phrase is a credible editorial miss. The two difficult five-phone examples have the identical sequence S P T | SH R. The evidence supports recording that limitation. It gives little basis for predicting which other sequences merit an interruption during editing.

| Policy | Difficult targets caught / 3 | Easy targets flagged / 9 | Borderline targets flagged / 1 |
|---|---:|---:|---:|
| Current six | 1 | 0 | 0 |
| Five across all variants | 3 | 2 | 1 |
| Six plus the place/manner exception | 3 | 0 | 1 |

On baseline `5626506`, actual rules and offline Kokoro both highlighted exactly “grasped splintered”, the six-phone positive. Both left the original and its two easier edits silent. A blanket cutoff of five additionally flags “mixed greens” and “helped bring”. Dictionary variants protect “asked friends” and “next flight” under the all-readings requirement. The narrow exception triggers on the borderline “masked shrimp”. None of the three policies found a qualifying site in the 12 human-authored #222 development paragraphs, so that sample adds no evidence about specificity at five.

After the development run, we searched for ordinary published uses predicted to trigger the narrower exception. “Risked flooding” (S K T | F L) appears in the Washington public works account of the Cedar River. “Risked frostbite” (S K T | F R) appears in an Adirondack rescue report. The same feature pattern fires on both. These are targeted counterexamples, not a prevalence estimate. Their contexts give an editor little reason to request a rewrite on phonetics alone. Publication establishes usage; neither source provides a recording or a listener difficulty score. [Washington State PublicWorks, p. 21](https://washington.apwa.org/wp-content/uploads/sites/61/2023/12/Washington_Winter2023_final.pdf#page=21) · [Adirondack Explorer, p. 4](https://www.adirondackexplorer.org/wp-content/uploads/2017/07/Rescue-P1.pdf#page=1)

Pronunciation evidence also limits the inference. Guy’s US English study shows that the following segment and the morphological status of a final /t/ or /d/ affect its realization. The Oxford word-joins project reviews variation in assimilation and reduction across English varieties. Neither source supplies a five-phone difficulty boundary or rates the reported phrase. To justify a narrower rule, collect independent reader judgments on different phonetic sequences and compare the target with context-matched fluent controls. [Guy, *Variation in the group and the individual*](https://gregoryrguy.com/wp-content/uploads/Guy-1980-Variation-in-the-Group-and-Individual-Case-of-Final-Stop-Deletion.pdf) · [Oxford Phonetics Laboratory](https://www.phon.ox.ac.uk/wordjoins)

Replay with the pinned parser and Kokoro cached. The script skips QA rows and uses only the development split.

```sh
AIRLINT_OFFLINE=1 uv run --locked --extra english-neural python docs/research/spikes/en-junctions/compare.py
```
