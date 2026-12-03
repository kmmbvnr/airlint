# Optional Silero pauses inside Russian phrases

## Protocol fixed before engine inspection

The [contrast set](spikes/phrase_boundaries.tsv) fixes one whitespace boundary per row. Labels are the researcher's judgement of a neutral reading: plausible means a reader could put a break there, implausible means the break interrupts a closely bound expression, and uncertain permits more than one natural phrasing. No claim about an individual reader's breathing follows from a label. The two vaccine boundaries are QA's discovery examples. Count them separately from the new examples.

The 11 original Russian sentences are CC0 1.0, written for airlint #151 by GPT-6 (Codex), 2026-12-03. Generation brief: write short Russian controls for a noun with a genitive complement, coordinated modifiers with a shared head, coordinate clauses with a shared temporal adjunct, and uncertain larger constituents. Eight further boundaries were labelled from the written text of the first 14 distinct #111 FLEURS prompts before inspecting their individual acoustic timestamps or airlint outputs. The TSV gives the FLEURS prompt ID and the two boundary words; use the first recording per ID as in #111. These prompts overlap #111; the original test sentences and boundary labels are new. The two QA seeds come from the existing vaccine sidecar and licensed text.

Match each adjacent pair uniquely in its source ignoring case. For FLEURS retain the raw source punctuation and use the #111 Vosk match and ≥150 ms interword-gap definition. Record ambiguous or missing pairs and missing acoustic matches. Compare the real Silero cue at its production threshold, the emitted syntax pause after model gates, and the developer guard if available. Otherwise emulate a local veto on a noun–genitive attachment or coordinated prenominal modifiers, using parser relations without consulting the labels. Keep clause opportunities and uncertain cases visible even when the voice supplies no cue. No parameter search.

## Results and decision

Keep the guard in [PR #152](https://github.com/kmmbvnr/airlint/pull/152) for optional Silero cues inside parser-identified noun groups. It removed both reported vaccine splits. On the 19 other word pairs it removed one implausible cue, but that cue was already silent after the air gate. Leave coordination between clauses and coordination of whole noun groups eligible. This sample gives no estimate of how often the guard preserves a real reader's clause pause.

All 21 pairs matched unique adjacent written and engine words with whitespace between them on both revisions. A cue is a space stretched beyond 150 ms by Silero and admitted as optional by the backend. An emitted pause has positive simulated syntax duration after the air gate. Counts refer only to the frozen target in each row.

| Frozen judgement | Sites | Shipped cues → guarded cues | Shipped emitted → guarded emitted |
|---|---:|---:|---:|
| Implausible, independent | 12 | 1 → 0 | 0 → 0 |
| Plausible clause, independent | 4 | 1 → 1 | 0 → 0 |
| Uncertain, independent | 3 | 1 → 1 | 1 → 1 |
| Implausible, discovery examples | 2 | 2 → 0 | 2 → 0 |

The independent modifier cue at m1 (183 ms) disappeared. The clause cue at c2 (183 ms) survived. No plausible emitted pause was available to retain or lose. The uncertain coordination of two whole noun groups at u1 kept its 151 ms pause. The two vaccine pauses at v1 and v2 fell from 194 and 172 ms respectively to zero. All other targets had zero cues and zero emitted pauses on both revisions. In particular the new noun–genitive examples provided no active cue with which to test suppression. Keep these results separate from the developer's seed regression tests.

**Recorded speech.** The first recording per frozen FLEURS ID supplied seven exact adjacent Vosk matches. The six implausible sites gave gaps of 0 ms (f1, f3, f4, f6, f7) and 10 ms (f5). The uncertain f8 gave 2 ms. The plausible f2 lacked an exact adjacent match and was excluded from the acoustic denominator. Neither revision emitted a pause at any of the eight targets. Zero of seven matched gaps reached the #111 criterion of 150 ms. These are recognizer word timings for one reading per prompt. Detecting inhalation would require separate breath annotation or respiratory measurement. Source, CC BY 4.0 release, hashes and alignment limitations are in the [timing report](russian-read-timing.md). The two vaccine excerpts are attributed to Wikipedia contributors under CC BY-SA 4.0 in the [source record](../../corpus/human/nonfiction/nf-vaccine.yaml).

**Published evidence.** In one reading of a 2,712-word Russian prose extract, 217 of 263 internal finite-clause boundaries had a nonzero pause. In coordination with a conjunction the counts were 25/30 for clauses and 9/15 for determiner phrases. Those latter sites separate coordinated phrases. They cannot establish a rate inside a shared noun group at an adjective or a genitive complement. This distinction supports keeping clause and whole-phrase coordination eligible. The evidence for the local veto comes from the paired replay and the limited recording checks above. [Grashchenkov, Kirillova and Smirnova, §§2.2–2.3, Tables 2 and 5](https://dialogue-conf.org/media/4298/grashchenkovpvplusetalshort.pdf)

Kachkovskaia and Skrelin separately analysed expert-labelled intonational phrases and silent intervals in 30 hours of Russian read speech. They describe cases in which the melodic contour continues across an interruption and use a 200 ms silence threshold in their comparison. A reader can signal a phrase ending through pitch and lengthening. Our 150 ms recognizer-gap criterion answers a narrower timing question. [Kachkovskaia and Skrelin, §2](https://www.isca-archive.org/speechprosody_2020/kachkovskaia20_speechprosody.pdf)

## Reproduction

Use the pinned data, models and FFmpeg from [#111](russian-read-timing.md#reproduction). From the research branch, run the same script against each archived source tree. The script prints the imported package path to stderr and one TSV row per frozen boundary to stdout. A zero cue denotes no admitted Silero candidate. A dash denotes a text-only example.

```sh
data_dir=/tmp/airlint-ru-timing
for rev in 4cf8ac287d0314c32b2baa049655e93f33c473df 117e7efc8cb7147d8108bf98161c3e42a8340405
do
    tree=$(mktemp -d)
    git archive "$rev" src | tar -x -C "$tree"
    PYTHONPATH="$tree/src" uv run --locked --with torch==2.15.0 --with vosk==0.3.44 \
        python docs/research/spikes/phrase_boundaries.py "$data_dir"
done
```
