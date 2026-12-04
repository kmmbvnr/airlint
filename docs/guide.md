# Airlint user guide

See the [project concept](CONCEPT.md) for the design and the [team workflow](WORKFLOW.md) for contributor roles.

## Install

Requires Python 3.12 or newer. Install in a virtual environment:

```sh
python -m pip install airlint
echo "The gate is open." | airlint check -
```

From a source checkout, use [uv](https://docs.astral.sh/uv/):

```sh
git clone https://github.com/kmmbvnr/airlint.git
cd airlint
uv sync                  # base install, includes English pronunciation and rule timing
uv sync --extra english-neural   # optional Kokoro timing and pitch
uv run airlint models download kokoro-en-v1
```

For Russian checks with `--lang ru`, models can download on first use: the stress models from Hugging Face (cached in
`~/.cache/huggingface`), and, for a pip install, the spaCy parser `ru_core_news_sm` (15 MB, into
`~/.cache/airlint`; `AIRLINT_CACHE` overrides). On a machine without network, fetch it ahead
with `airlint models download spacy-ru-core-news-sm`. If the parser is missing and cannot be
downloaded, airlint prints one warning and runs as with `--no-syntax`. `AIRLINT_OFFLINE=1`
turns the first-use download off.

### Choosing a timing backend

The default `--backend auto` uses Kokoro for US English or Silero for Russian when the
matching runtime and cached model are available. Otherwise it prints setup instructions
to stderr and uses rules. To prepare an installation:

```sh
python -m pip install 'airlint[english-neural]'
airlint models download kokoro-en-v1
# Russian:
python -m pip install 'airlint[neural]'
airlint models download silero-v5-cis-base
```

When checking files at an interactive terminal, Airlint can offer to download the missing
model if the runtime is installed. Press Enter to continue with rules or type `y` to
download. Piped input, stdin documents (`-`), redirected output, CI, library calls and
offline runs skip the prompt. A failed automatic download or model load falls back to rules.

Choose `--backend rules` to force rule timing. Choose `--backend tts` to require a working
speech model and receive an error when it is unavailable. The same values work under
`duration_backend` in a YAML config. CLI flags override the file. JSON reports the effective
backend in each text's `summary.duration_backend`; the Python analysis summary and the
`--explain` timeline also identify it.

## Optional Russian parser

spaCy is the default. To use the CPU Stanza parser with SynTagRus weights, install
`airlint[stanza]` (or `uv sync --extra stanza` in a checkout) and download the models once:

```sh
python -c "import stanza; stanza.download('ru', package=None, processors=dict.fromkeys(('pos', 'lemma', 'depparse'), 'syntagrus_nocharlm'))"
airlint check --lang ru --parser stanza draft.txt
```

Set `lang: ru` and `parser: stanza` in YAML for the same behavior. Stanza uses airlint's existing tokens
and sentence boundaries. Model loading during checks is offline. Set `STANZA_RESOURCES_DIR`
to use the same custom model directory for download and analysis.

## US English

US English is the default for `airlint check draft.md`, `airlint.check_text(text)` and
`airlint.analyze_text(text)`. For Russian, pass `--lang ru` on the command line, set
`lang="ru"` in Python or put `lang: ru` in the YAML file passed to `--config`. A language
argument overrides the file. Existing Russian projects can keep their previous behavior
by setting `lang: ru` once in that file. US English supports TXT, Markdown and reStructuredText in prose, list and dialogue modes.

English uses pySBD sentence spans, inflect numeral expansion and the upstream CMU pronunciation
dictionary with primary and secondary lexical stress. Source positions always refer to the
original spelling, including contractions, initials, amounts and clock times such as `9:05`. The rules backend uses
the provisional US phone-class durations recorded in [English stack research](https://github.com/kmmbvnr/airlint/blob/main/docs/research/stack-en.md).
CMUdict is bundled under its [upstream license](https://github.com/kmmbvnr/airlint/blob/main/src/airlint/lang/en/CMUdict-LICENSE).

- AIR001 estimates breath demand. AIR002 measures speech inserted between the subject and its
  predicate. The base install recognizes delimited modifiers. For dependency-based checks,
  run `airlint models download spacy-en-core-web-sm` once (13 MB). The parser recognizes
  relative clauses and appositives, and allows a breath at complete subject and clause
  boundaries. Both syntax modes run offline. Use `--explain` or the JSON summary field
  `syntax_backend` to see which ran. `--no-syntax` disables both.
- RHY001–004 examine voiced prose timing. English RHY001 requires four short groups. RHY003
  treats clause-initial wh-questions as possible falls and leaves polar questions out. RHY004
  looks for five breath groups with a mean duration of 2.8–4.8 seconds and under 10% variation.
  The English band is provisional. Two marked passages in the 52-passage development set
  averaged about three seconds per group with both rules and Kokoro.
- ART001 highlights a dense coda–onset junction across two words. ART002 checks repeated initial consonants
  when a majority begin stressed syllables, and dense sequences that switch between sibilants, as in “she sells seashells.”
  ART003 checks adjacent primary stresses and long runs of lexically unstressed syllables
  across words. Secondary stress interrupts a weak run. The thresholds are provisional.
- The JSON summary lists variant, estimated and unknown pronunciations. A local `espeak-ng`
  executable can estimate a reading for an unknown Latin spelling. When a pronunciation is
  unavailable, a spelling-based time estimate keeps the word in the breath budget. The JSON
  entry reports this estimate. It supplies no phoneme or pitch evidence. For unresolved
  dictionary variants the entry lists the timed reading and possible syllable counts. English articulation checks
  abstain on guessed/unknown words and initialisms. Dictionary variants contribute only findings
  supported by every reading. Supply a known reading under `pronunciations` in the YAML config,
  for example `pronunciations: {qelvyn: "K EH1 L V IH0 N"}`.
- English `--backend tts` uses Kokoro v1.0 with the US voice af_heart (Apache 2.0, CPU).
  Install `airlint[english-neural]` or run `uv sync --extra english-neural`, then run
  `airlint models download kokoro-en-v1` once (93 MB). The command verifies the graph,
  voice and vocabulary checksums. Checks run offline after download.
- Run `airlint check draft.md --backend tts --explain` to inspect predicted
  timings. PRO001 compares vowel pitch contours across consecutive sentences. Unknown
  pronunciations interrupt that comparison. Inputs over 510 model symbols are split at
  word boundaries. Terminal pauses use the engine defaults. The duration and pitch
  predictions describe this synthetic voice. The independent two-recording comparison
  and its limitations are in [the English acoustic report](https://github.com/kmmbvnr/airlint/blob/main/docs/research/english-acoustics.md).

- With English TTS, JSON lists synthetic quiet intervals of at least 150 ms in
  `texts[].summary.model_quiet_intervals`. Each entry spans the original text
  between two words and gives the estimated silence in seconds. At a comma, colon,
  semicolon or dash, at least 250 ms of continuous model quiet contributes to the
  existing punctuation pause. At ordinary spaces the estimate is descriptive.
  It cannot establish whether a reader will stop or inhale.
- On 120 independent recordings, Kokoro found 31 of 45 punctuation gaps of at
  least 150 ms and predicted 31 others that readers did not take. The previous
  forecast found seven with one false positive. Both found four of 53 gaps at
  ordinary spaces. Mean absolute word-duration error was 89 ms with Kokoro and
  71 ms with rules. See the [independent evaluation](https://github.com/kmmbvnr/airlint/issues/237#issuecomment-7403186732).

## Usage

```sh
uv run airlint check PATH... [--format text|json|html|svg] [--config FILE] [--lang ru|en] [--mode prose|dialogue|list] [--explain] [--no-syntax] [--backend auto|rules|tts] [--stdin-format text|md|rst]
uv run airlint models download|list
```

`--explain` prints the breath-group timeline before the findings: each group with its
length and how much of the tank it uses (`!` = the reader runs out of air).

```
[3.1s ▇▇▇▇▇▁▁▁▁▁] Он вошёл в комнату, огляделся и сел у окна; | [1.3s ▇▇▁▁▁▁▁▁▁▁] за окном шёл дождь.
```

- `PATH` is a `.txt`, `.md` or `.rst` file, a directory (searched recursively for those extensions, skipping
  dot-directories such as `.git`/`.venv` and `node_modules`, `__pycache__`, `venv`),
  or `-` for stdin (read as plain text).
- In plain text and default stdin, explicit HTTP and HTTPS addresses are silent.
  Surrounding punctuation is retained, and line and column numbers refer to the original text.
- In TXT and Markdown, a DOI such as `10.1159/000316976` is silent. Linked paper titles
  remain readable. Software versions count toward speech time. For example, English reads
  `Python 3.12.2` as “Python three point twelve point two.”
- In Markdown, code blocks, inline code spans, HTML comments and YAML front matter are
  skipped. Bare HTTP(S) addresses and link captions that repeat the destination hostname are silent. A numbered
  bibliography entry such as `[1] Author, Title, 2024. https://example.org/paper` and
  its `[1]` markers are silent too. Other link captions and numbered instructions are read.
  Offsets, lines and columns still refer to the original file.
- `--mode dialogue` / `--mode list` relaxes the rhythm rules for dialogue and short lists.

Exit codes: `0` no findings, `1` findings, `2` error (bad config, unreadable file, usage).

Text output, one finding per line:

```
story.md:12:5: AIR001 Breath group lasts 7.4 s; air runs out at «…»
```

JSON output (`--format json`):

```json
{
  "version": "0.2.0",
  "diagnostics": [
    {"rule_id": "AIR001", "severity": "warning", "message": "…", "path": "story.md",
     "start": 210, "end": 388, "line": 12, "column": 5, "end_line": 13, "end_column": 40,
     "metrics": {}}
  ],
  "texts": [{"path": "story.md", "summary": {}}]
}
```

`start`/`end` are character offsets (Unicode code points) into the file as read, with a
UTF-8 BOM removed. Lines and columns are 1-based.

Use `airlint check story.txt --format html > story.html` to inspect the original text,
breath groups and underlined findings. Hover to read timing, tank levels and messages.
For the timeline alone, use `--format svg`. Bar width shows duration, height shows air use,
and the orange bars mark groups where the reader ran out of air.

![Breath timeline of the sample landing-page paragraph](https://raw.githubusercontent.com/kmmbvnr/airlint/main/examples/breath-map.svg)

## Python API

```python
import airlint
from airlint.rules import REGISTRY

diags = airlint.check_text("The gate is open.", mode="prose")  # -> list[airlint.Diagnostic]
for d in diags:
    print(d.rule_id, d.severity, d.start, d.end, d.message, d.metrics)

reading = airlint.analyze_text("She entered the room. Rain fell outside.")
for g in reading.breath_groups:  # start/end offsets, duration (s), air_used (share of tank)
    print(g.start, g.end, g.duration, g.air_used, g.reset, g.ends_in_inhale)
reading.summary  # breath_groups, speech_seconds, pause_seconds, duty_cycle

REGISTRY["AIR001"].implemented  # True; reserved rules are False until implemented
```

`check_text` also takes `config=airlint.load_config("airlint.yaml", known_rules=set(REGISTRY))`;
`lang` and `mode` are applied over it.

## Rules

| Id | Name | What it flags |
|---|---|---|
| AIR001 | breath-overflow | Speech unit too long for one breath |
| AIR002 | suspended-predicate | Long distance from subject to its verb |
| RHY001 | telegraph | Run of under-used breaths (chopped text) |
| RHY002 | pause-heavy | Pauses take too large a share of the time |
| RHY003 | cadence-hammering | Too many terminal pitch falls per 10 s |
| RHY004 | metronome | Breath groups of near-equal length |
| ART001 | consonant-cluster | Hard consonant cluster at a word junction |
| ART002 | consonant-repeat | Repeated same-place consonants |
| ART003 | stress-rhythm | Long unstressed run or stress clash |
| PRO001 | pitch-monotony | Same pitch melody across sentences (requires an active TTS model) |

## Scientific basis

- **Breath duration (AIR001).** Wang et al. measured a mean of 4.05 seconds across 273 breath
  groups during passage reading. In spontaneous speech, Székely et al. found a 95th percentile
  of 7.9 seconds for single breath groups. These results informed two configurable defaults:
  the tank holds eight seconds of neutral speech, and a group lasting over eight seconds
  triggers a warning. A group can exhaust the simulated air earlier, depending on its sounds
  and the preceding refill. [Breath Group Analysis for Reading and Spontaneous Speech in Healthy Adults](https://pmc.ncbi.nlm.nih.gov/articles/PMC2945274/?report=classic)
  (DOI 10.1159/000316976) · [Breathing and Speech Planning in Spontaneous Speech Synthesis](https://www.speech.kth.se/tts-demos/szekely2020breathing.pdf)
  (DOI 10.1109/ICASSP40776.2020.9054107).
- **Pauses and punctuation.** Campione and Véronis measured longer silences at strong punctuation
  than at weak punctuation in read speech. Airlint uses different pause durations at commas and
  sentence endings when it builds the rhythm timeline.
  [Étude des relations entre pauses et ponctuations pour la synthèse de la parole à partir de texte](https://aclanthology.org/2002.jeptalnrecital-long.15/).
- **Russian breath placement.** Krivnova observed inhalations more often at sentence boundaries
  than at clause boundaries in ten readers. Kachkovskaia and Skrelin found that speakers varied
  in how often a phrase boundary coincided with silence. Airlint allows a breath at eligible
  clause boundaries and uses the simulated air level to decide whether to take it.
  [Дыхательные паузы в слитной речи: локализация и акустико-физиологические характеристики](https://narodnoe.org/downloads/states/16880) ·
  [Prosodic phrasing in Russian spontaneous and read speech: evidence from large speech corpora](https://www.isca-archive.org/speechprosody_2020/kachkovskaia20_speechprosody.html).
- Goldstein et al. measured articulator movements during repeated word sequences and observed
  competing gestures in speech errors. This motivated the Russian ART002 check for alternating
  **р** and **л** around a recurring consonant. Airlint sets the repetition threshold.
  [Dynamic action units slip in speech production errors](https://doi.org/10.1016/j.cognition.2006.05.010).

The [literature review](https://github.com/kmmbvnr/airlint/blob/main/docs/research/literature.md) and [parameter table](https://github.com/kmmbvnr/airlint/blob/main/docs/research/parameters.yaml) document the measurements and editorial assumptions behind the defaults.

## Configuration

Defaults ship in [`src/airlint/defaults.yaml`](https://github.com/kmmbvnr/airlint/blob/main/src/airlint/defaults.yaml); every numeric
threshold is there. Pass `--config FILE` with only the keys you want to change:

```yaml
mode: dialogue
rules:
  AIR001:
    severity: error
    params: {max_breath_seconds: 7.0}
  RHY004:
    enabled: false
```

Command-line flags override the file. Unknown keys and rule ids are errors.

`stress_backend: auto | ruaccent | silero` picks the Russian stress model; `auto` uses
silero when the `neural` extra is installed, otherwise RUAccent.

## How a text is read (Russian)

1. **Segmentation** ([razdel](https://github.com/natasha/razdel)): paragraphs, sentences,
   tokens; punctuation becomes pause tokens (comma, dash, full stop, paragraph, …).
2. **Normalisation**: numbers, times, symbols, abbreviations, acronyms and Latin words become
   spoken Russian words («18:30» → «восемнадцать тридцать», «CI» → «сиай»).
3. **Stress and ё** (RUAccent or silero-stress), with clitics («в», «на», «не») unstressed.
4. **G2P**: rule-based Russian phonemes in espeak-ng IPA with classes (vowel, voiceless
   fricative, affricate, …), syllables, and offsets back into the original text.
5. **Air tank** (`engine:` in the config): each phoneme takes time (by class; stressed vowels
   and the last word before a pause are longer) and spends air (voiceless fricatives and
   affricates spend most). The tank holds `tank_seconds` (8 s) of neutral speech. Pauses refill
   it: a comma refills nothing, a semicolon, colon, dash or ellipsis half of it, a full stop
   or paragraph break all of it. A **breath group** is the speech between two refills.
   AIR001 fires when a group empties the tank or lasts over 8 s (an error from 16 s without a
   full breath). When a group starts on partial air, the message says where the last full
   breath was.
6. **Syntax** (spaCy `ru_core_news_sm`): a comma between two clauses with their own predicates,
   or before a repeated «где…, где…», allows a partial breath; a comma before a single
   subordinate clause («знаю, что…») does not. After a long subject group the reader may breathe
   before the verb even without a comma. These optional breaths are taken only when the tank is
   low enough. AIR002 flags a long insertion between the subject and its verb («Закон,
   разработанный …, вступает»). `--no-syntax` switches all of this off.
7. **Rhythm** (RHY001–RHY004), on the breath-group timeline:
   - RHY001 telegraph: four or more short sentences in a row that reset the breath with most of
     the tank unused (three when they are not framed by long sentences);
   - RHY002 pause-heavy: pauses take over 45% of a 10-second stretch;
   - RHY003 cadence hammering: more than five sentence-final falls per 10 s of speech («?» counts
     only with a question word);
   - RHY004 metronome: five breath groups in a row of nearly equal length in the 60–80% band.
   `--mode dialogue|list` turns off RHY001–RHY003; lines starting with «—» count as dialogue.
8. **Articulation** (ART001–ART003), on phonemes after assimilation across word boundaries
   («с шестью» → /ʂ ʂ/); a vowelless preposition (в, с, к) is part of the next word:
   - ART001: a weighted score of the consonant run at a word junction (sibilants and place
     changes between them weigh more), e.g. «Hard junction /tɕʂʂ/ in «встреч с шестью»»;
   - ART002: three or more content words in a row with the same onset («процесс производства
     продуктов»), or a run of alternating sibilants («Шла Саша по шоссе»);
   - ART003: a chain of stressed syllables («снег шёл всю ночь») or a long unstressed stretch.
9. **Level 2, `--backend tts`** (needs `uv sync --extra neural` and `airlint models download`):
   the duration and pitch predictors of Silero `v5_cis_base` (MIT) read each sentence with our
   stress marks; no audio is made. Each word takes its predicted time (spread over its phonemes
   by the rule proportions, scaled by `tts.time_scale` to the tempo the tank is calibrated
   on), commas take their predicted length, and a long silence the model puts between two
   words becomes an optional breath. PRO001 then compares the pitch melody of 3 sentences in a
   row and fires when shape, pitch range and length are all alike. The cached model lives in `~/.cache/airlint` (`AIRLINT_CACHE` overrides).
   With the `rules` backend, PRO001 finds nothing.

In Markdown, code and block markers (`#`, `-`, `1.`, `>`, table pipes) are not read. A heading,
paragraph or quote ends with a full breath even without a full stop; a list item or table cell
ends with a full stop. List items, table rows and headings are read in `list` mode (no
RHY001–RHY003). Use `--stdin-format md` to read stdin as Markdown.

For Sphinx documentation, run `airlint check docs/`. Airlint discovers
`.rst` files recursively and skips Sphinx’s generated `_build` and `_sources` directories. To check a pipe, use `airlint check --stdin-format rst -`.
Headings, paragraphs, bullets, admonitions and list-table cells keep their reading
boundaries. Explicit link and role captions are read at their original source positions.
Code, directive options, reference targets and generated API names are silent.
Airlint does not load Sphinx extensions, execute directives or follow includes.
Unrecognised directives and their bodies are skipped.

Columns and offsets count Unicode code points; editors that count UTF-16 units may differ
after emoji.

## Development

```sh
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## License

MIT, see [LICENSE](https://github.com/kmmbvnr/airlint/blob/main/LICENSE).
