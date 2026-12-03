# What PRO001 can infer from predicted Russian pitch

**Decision draft for #80.** Retain the sentence as the operational unit for now. The linguistic target is the intonational phrase (IP). Replacing the sentence with every simulated inhale would introduce another unvalidated boundary estimate. Interpret a finding as repetition in the selected synthetic voice. Whether a human finds a passage monotonous requires listener evidence.

## Evidence

- Kachkovskaia and Skrelin annotated the nucleus and its pitch movement within each IP in 30 hours of professionally read Russian and compared the material with spontaneous speech. Physical pauses varied across speakers. A sentence can contain multiple IPs, and a pause gives incomplete evidence for their boundaries. [Russian phrasing study](https://www.isca-archive.org/speechprosody_2020/kachkovskaia20_speechprosody.pdf)
- Volskaya and Kachkovskaia extended Bryzgunova's seven intonation constructions for expert annotation. The annotators listened and inspected F0, marking a nuclear word and a contour type per phrase. Four equal bins of vowel indices have no established mapping to those categories. [CoRuSS annotation study](https://www.isca-archive.org/speechprosody_2016/volskaya16_speechprosody.pdf)
- Patterson and Ladd compared pitch-range measurements against listener judgements of British English speakers. Measurements at linguistically defined peaks, valleys and endings better captured those judgements than the global distribution measures they examined. This supports considering accent placement and pitch movement. Their task supplies no threshold for Russian text monotony. [Perceptual study](https://www.internationalphoneticassociation.org/icphs-proceedings/ICPhS1999/papers/p14_1169.pdf)
- Ren et al. trained FastSpeech 2 with pitch, energy and duration derived from recordings and predicted those quantities at inference. Multiple renditions can share the same text. The result supports text-conditioned pitch prediction while leaving the intended reading underdetermined. Silero's adapter also passes an explicit speaker ID. The FastSpeech paper supplies no Silero-specific calibration or decomposition of speaker and text effects. [FastSpeech 2](https://arxiv.org/abs/2006.04558)

## Implementation and comparison design

[The shipped rule](../../src/airlint/rules/pro.py) takes three eligible sentences, computes four means by vowel order, averages the three pairwise Pearson correlations, compares smallest and largest within-sentence raw pitch spans, and checks token-duration CV. Elapsed time and nuclear-accent location do not define the four bins. Duration excludes separate pauses. Identical constant contours have undefined correlation and receive zero. Three similarly shaped, wide-ranging contours may pass. The rule therefore measures repeated shape, with timing constraints. It cannot measure absolute flatness.

The [adapter](../../src/airlint/lang/ru/tts.py) takes one predictor output for each vowel character. Values can be negative and no conversion to Hz is specified. The range ratio survives a common linear scale change and offset. It can describe relative excursions within one predictor setting. A ratio of 1 is possible for three equally wide spans of any magnitude. No verified source establishes 0.6 as a perceptual cutoff or maps these values to human semitones.

For the research comparison, keep the three-sentence and duration gates. Try four median bins, center each shape on its median, and require the largest pairwise mean absolute bin difference to be at most 0.25 of the largest within-window interdecile span. This cheap distance preserves relative excursion after centering, rejects a single disagreeing pair and reduces the influence of extreme individual vowels. It still ignores nucleus location. The cutoff is a pre-run assumption. Compare both metrics with the same speaker and count eligible windows. Also repeat with a second voice as a sensitivity check.

## Counts

The [read-only spike](spikes/pro001_contours.py) uses airlint `cd3b206`, fixed RUAccent stress, the packaged TTS settings, torch 2.15.0 with one CPU thread, and the SHA-verified `v5_cis_base` model (`ba41b18f6a707ad93605a162998865e7c087153d2e010a26dd02229dab0e672a`). Only the voice ID changes between runs. Selection precedes scoring: all nine even-rhythm fixtures, the tenth mixed/contrast fixture separately, all 20 none-* controls, and the first excerpt by filename from each of the first five author slugs (Bunin, Chekhov, Dostoevsky, Garshin and Kuprin).

| Cohort | Texts | Eligible triples after filtering | Genuinely adjacent triples |
|---|---:|---:|---:|
| Even rhythm | 9 | 20 | 20 |
| Contrast | 1 | 2 | 2 |
| None | 20 | 2 | 0 |
| Literary | 5 | 73 | 67 |

Each row below counts triples first, then distinct texts. A text can have several overlapping triples. “Distance” uses exactly the shipped eligibility filter to isolate the metric change. “Adjacent distance” also requires three consecutive original sentence indices. The shipped rule's per-text presence was independently checked through `check_text` on every file and voice.

| Voice | Cohort | Shipped hits | Shipped hits across gaps | Distance hits | Adjacent distance hits | Texts flagged, shipped | Texts flagged, adjacent distance |
|---|---|---:|---:|---:|---:|---:|---:|
| Dmitriy | Even rhythm | 9 | 0 | 11 | 11 | 5 | 7 |
| Dmitriy | Contrast | 0 | 0 | 1 | 1 | 0 | 1 |
| Dmitriy | None | 0 | 0 | 1 | 0 | 0 | 0 |
| Dmitriy | Literary | 2 | 0 | 7 | 7 | 2 | 3 |
| Ekaterina | Even rhythm | 15 | 0 | 13 | 13 | 7 | 7 |
| Ekaterina | Contrast | 1 | 0 | 0 | 0 | 1 | 0 |
| Ekaterina | None | 1 | 1 | 1 | 0 | 1 | 0 |
| Ekaterina | Literary | 3 | 0 | 6 | 6 | 2 | 3 |

Switching voice changed the shipped decision on 10 of the 20 even-rhythm triples; adjacent distance changed on eight. These changes include the effect of predicted durations through the CV gate. Pitch and duration are both conditioned on voice, so the experiment cannot partition their contributions. The default voice flagged five even-rhythm texts here; PR #78 reported six. This run pins RUAccent and the model hash. The earlier report does not identify the active stress provider; the cause of the difference remains unverified. [PR #78](https://github.com/kmmbvnr/airlint/pull/78)

Even-rhythm fixtures target RHY004 and list PRO001 as acceptable. The contrast fixture describes an even run at its beginning. The none-* controls provide zero genuinely adjacent eligible triples. Thus a silent adjacency-aware detector on those controls supplies no specificity estimate. The literary excerpts have no listener gold for monotonous delivery. Additional literary hits indicate changed selectivity, not demonstrated mistakes. Collect blinded Russian listener ratings on eligible triples, with separate labels for flat pitch and repeated melody, before selecting another cutoff.

## Decision for the PM

| Parameter | Value or decision | Source | Confidence |
|---|---|---|---|
| Operational unit | Sentence; require original adjacency. Break the run at an ineligible sentence. | PR #78; control counts above; [question #89](https://github.com/kmmbvnr/airlint/issues/89) | Derived engineering recommendation |
| Target annotation unit | Intonational phrase with marked nucleus and boundary | Russian read-speech corpus above | Source for annotation; predictor boundaries unverified |
| Window and minimum length | Keep 3 sentences and 6 vowel values per sentence | PR #78 | Assumption |
| Contour points and mean Pearson cutoff | Keep 4 and ≥ 0.6 provisionally | PR #78; no listener-calibrated threshold found | Assumption |
| Range ratio and duration CV | Keep ≥ 0.6 and < 0.15 provisionally | PR #78; current spike | Assumption |
| Alternative distance cutoff | ≤ 0.25, research comparison only | Prespecified spike | Assumption |

**Change the adjacency policy now. Keep the sentence proxy and current numeric thresholds for the informational rule.** Pearson correlation captures coarse shape but has no verified perceptual cutoff here. Range ratio measures similarity of predicted excursions within a voice; it cannot establish narrow human F0 range. Text and voice both enter the model, and these counts do not identify which dominates human delivery. The distance alternative offers a direct measure of contour discrepancy, but its additional literary and mixed-fixture hits lack listener validation. State the selected voice when reporting repeated predicted melody.

From the branch root, with RUAccent, the Russian parser and the Silero model available:

```sh
uv run --locked --with torch==2.15.0 python docs/research/spikes/pro001_contours.py
```
