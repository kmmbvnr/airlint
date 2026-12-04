# airlint

Airlint checks **Russian and US English prose** for phrases that are hard to read aloud. It flags long
stretches without a breath, awkward consonant clusters, and repetitive rhythms.

**Language support.** Russian (`ru`) is the default. US English (`en`) has experimental rules and neural backends.
The CLI displays its help and diagnostics in English.

- Concept: [docs/CONCEPT.md](https://github.com/kmmbvnr/airlint/blob/main/docs/CONCEPT.md)
- How the team works: [docs/WORKFLOW.md](https://github.com/kmmbvnr/airlint/blob/main/docs/WORKFLOW.md)

Level 1 checks breathing, syntax, rhythm, and articulation with the default rules backend
(AIR001–AIR002, RHY001–RHY004, ART001–ART003). Experimental Russian level 2 adds neural
durations and pitch analysis (PRO001) with `--backend tts`, the `neural` extra, and the
Silero model.

[![Terminal demo showing the before and after checks on an AI-written landing page](https://raw.githubusercontent.com/kmmbvnr/airlint/main/examples/demo.gif)](https://raw.githubusercontent.com/kmmbvnr/airlint/main/examples/demo.gif)

The demo shows four findings in the original landing page, the breath timeline for three
short slogans, and one finding after editing. [Regenerate the recording](https://github.com/kmmbvnr/airlint/blob/main/examples/README.md#record-the-terminal-demo).

## Install

Requires Python 3.12 or newer. Install in a virtual environment:

```sh
python -m pip install airlint
echo "The gate is open." | airlint check --lang en -
```

From a source checkout, use [uv](https://docs.astral.sh/uv/):

```sh
git clone https://github.com/kmmbvnr/airlint.git
cd airlint
uv sync                  # base install: RUAccent stress model (onnxruntime, no torch), spaCy parser
uv sync --extra neural   # optional: silero-stress (torch), more accurate and faster
uv run airlint models download silero-v5-cis-base   # optional, needs the neural extra: level 2 (92 MB)
```

Models download on first use: the stress models from Hugging Face (cached in
`~/.cache/huggingface`), and, for a pip install, the spaCy parser `ru_core_news_sm` (15 MB, into
`~/.cache/airlint`; `AIRLINT_CACHE` overrides). On a machine without network, fetch it ahead
with `airlint models download spacy-ru-core-news-sm`. If the parser is missing and cannot be
downloaded, airlint prints one warning and runs as with `--no-syntax`. `AIRLINT_OFFLINE=1`
turns the first-use download off. The level-2 model is never downloaded during `check`.

## Optional Russian parser

spaCy is the default. To use the CPU Stanza parser with SynTagRus weights, install
`airlint[stanza]` (or `uv sync --extra stanza` in a checkout) and download the models once:

```sh
python -c "import stanza; stanza.download('ru', package=None, processors=dict.fromkeys(('pos', 'lemma', 'depparse'), 'syntagrus_nocharlm'))"
airlint check --parser stanza draft.txt
```

Set `parser: stanza` in YAML for the same behavior. Stanza uses airlint's existing tokens
and sentence boundaries. Model loading during checks is offline. Set `STANZA_RESOURCES_DIR`
to use the same custom model directory for download and analysis.

## US English

Run `airlint check draft.md --lang en` or call `airlint.check_text(text, lang="en")`.
Set `lang: en` in a YAML config to use English by default. Russian remains the default for an
unconfigured invocation. US English supports TXT and Markdown in prose, list and dialogue modes.

English uses pySBD sentence spans, inflect numeral expansion and the upstream CMU pronunciation
dictionary with primary and secondary lexical stress. Source positions always refer to the
original spelling, including contractions, initials, numbers and amounts. The rules backend uses
the provisional US phone-class durations recorded in [English stack research](https://github.com/kmmbvnr/airlint/blob/main/docs/research/stack-en.md).
CMUdict is bundled under its [upstream license](https://github.com/kmmbvnr/airlint/blob/main/src/airlint/lang/en/CMUdict-LICENSE).

- AIR001 estimates breath demand. AIR002 times a comma- or dash-delimited modifier after a simple
  subject and before a recognizable finite verb. This conservative English pattern covers a
  subset of suspended predicates. `--no-syntax` disables it.
- RHY001–004 examine voiced prose timing. English RHY001 requires four short groups. RHY003
  treats clause-initial wh-questions as possible falls and leaves polar questions out.
- ART001 highlights a dense coda–onset junction across two words. ART002 checks repeated stressed
  onsets. ART003 checks adjacent primary lexical stresses. The thresholds are provisional.
  English unstressed runs and Russian-specific consonant weights lack English validation.
- The JSON summary lists variant, estimated and unknown pronunciations. A local `espeak-ng`
  executable can estimate timings for an unknown Latin spelling. Without it, the unknown word
  has no timed phones and passage duration can be underestimated. English articulation checks
  abstain on guessed/unknown words and initialisms. Dictionary variants contribute only findings
  supported by every reading. Supply a known reading under `pronunciations` in the YAML config,
  for example `pronunciations: {qelvyn: "K EH1 L V IH0 N"}`.
- English `--backend tts` uses Kokoro v1.0 with the US voice af_heart (Apache 2.0, CPU).
  Install `airlint[english-neural]` or run `uv sync --extra english-neural`, then run
  `airlint models download kokoro-en-v1` once (93 MB). The command verifies the graph,
  voice and vocabulary checksums. Checks run offline after download.
- Run `airlint check draft.md --lang en --backend tts --explain` to inspect predicted
  timings. PRO001 compares vowel pitch contours across consecutive sentences. Unknown
  pronunciations interrupt that comparison. Inputs over 510 model symbols are split at
  word boundaries. Terminal pauses use the engine defaults. The duration and pitch
  predictions describe this synthetic voice. The independent two-recording comparison
  and its limitations are in [the English acoustic report](https://github.com/kmmbvnr/airlint/blob/main/docs/research/english-acoustics.md).

## Usage

```sh
uv run airlint check PATH... [--format text|json|html|svg] [--config FILE] [--lang ru|en] [--mode prose|dialogue|list] [--explain] [--no-syntax] [--backend rules|tts] [--stdin-format text|md]
uv run airlint models download|list
```

`--explain` prints the breath-group timeline before the findings: each group with its
length and how much of the tank it uses (`!` = the reader runs out of air).

```
[3.1s ▇▇▇▇▇▁▁▁▁▁] Он вошёл в комнату, огляделся и сел у окна; | [1.3s ▇▇▁▁▁▁▁▁▁▁] за окном шёл дождь.
```

- `PATH` is a `.txt` or `.md` file, a directory (searched recursively for `.txt`/`.md`, skipping
  dot-directories such as `.git`/`.venv` and `node_modules`, `__pycache__`, `venv`),
  or `-` for stdin (read as plain text).
- In plain text and default stdin, explicit HTTP and HTTPS addresses are silent.
  Surrounding punctuation is retained, and line and column numbers refer to the original text.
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
  "version": "0.1.0",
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

## Before / after

A landing page written by Claude (claude-opus-5-5, prompt in
[`qa/user-texts/MANIFEST.yaml`](https://github.com/kmmbvnr/airlint/blob/main/qa/user-texts/MANIFEST.yaml)), checked as is and after a human
edit. The output below is real, unedited. Full texts, timelines and a second case (a
bureaucratic letter) are in [`examples/`](https://github.com/kmmbvnr/airlint/tree/main/examples/).

Before (excerpt):

```
Больше продаж. Меньше рутины. Полный контроль.
…
Напоминания о звонках. Автоматические письма. Задачи для команды. CRM берёт рутину на себя, а вы занимаетесь главным — продажами.
…
Понятные отчёты. Наглядные графики. Точные прогнозы. Принимайте решения на основе данных, а не интуиции.
```

```
before.txt:1:1: RHY003 Cadence hammering: 6 sentence-final falls within 8.7 s of speech (more than 5 per 10 s): «CRM, которая работает на вас ¶ Больше продаж. Мен…»
before.txt:3:1: RHY001 Telegraph: 3 short sentences in a row, each under 0.9 s, reset the breath every time: «Больше продаж. Меньше рутины. Полный контроль.»
before.txt:11:1: RHY003 Cadence hammering: 9 sentence-final falls within 9.7 s of speech (more than 5 per 10 s): «Автоматизация, которая экономит время ¶ Напоминан…»
before.txt:17:1: RHY001 Telegraph: 3 short sentences in a row, each under 1.3 s, reset the breath every time: «Понятные отчёты. Наглядные графики. Точные прогно…»
```

After (excerpt), the chopped fragments joined into phrases a reader says on one breath:

```
Продаж больше, рутины меньше, и всё под контролем.
…
CRM сама напомнит о звонке, отправит письмо и раздаст задачи команде, а вы занимаетесь главным — продажами.
…
Понятные отчёты, наглядные графики и точные прогнозы помогают принимать решения на основе данных, а не интуиции.
```

```
after.txt:17:45: ART002 Repeated onset /p/ ×3 in «прогнозы помогают принимать»
```

The rhythm findings are gone. One articulation finding remains: read aloud, «прогнозы
помогают принимать» is audible alliteration but not a stumble, so it was left as it is.

## Python API

```python
import airlint
from airlint.rules import REGISTRY

diags = airlint.check_text("Текст.", lang="ru", mode="prose")  # -> list[airlint.Diagnostic]
for d in diags:
    print(d.rule_id, d.severity, d.start, d.end, d.message, d.metrics)

reading = airlint.analyze_text("Он вошёл в комнату; за окном шёл дождь.")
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
| PRO001 | pitch-monotony | Same pitch melody across sentences (needs `--backend tts`) |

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
   row and fires when shape, pitch range and length are all alike. The model is never
   downloaded during `check`; it lives in `~/.cache/airlint` (`AIRLINT_CACHE` overrides).
   With the default `rules` backend, PRO001 finds nothing.

In Markdown, code and block markers (`#`, `-`, `1.`, `>`, table pipes) are not read. A heading,
paragraph or quote ends with a full breath even without a full stop; a list item or table cell
ends with a full stop. List items, table rows and headings are read in `list` mode (no
RHY001–RHY003). Use `--stdin-format md` to read stdin as Markdown.

Columns and offsets count Unicode code points; editors that count UTF-16 units may differ
after emoji.

## Development

```sh
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

## License

MIT, see [LICENSE](https://github.com/kmmbvnr/airlint/blob/main/LICENSE).
