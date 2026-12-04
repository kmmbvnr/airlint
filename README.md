# Airlint

[![PyPI version](https://img.shields.io/pypi/v/airlint.svg)](https://pypi.org/project/airlint/) [![CI status on main](https://github.com/kmmbvnr/airlint/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kmmbvnr/airlint/actions/workflows/ci.yml?query=branch%3Amain)

Airlint finds phrases that may be hard to read aloud. Give it a script or a Markdown draft
and it marks the words where you might stumble, run short of breath or fall into a repetitive rhythm.

**Supported languages:** US English ([experimental](https://github.com/kmmbvnr/airlint/blob/main/qa/reports/224-english-acceptance.md), select with `--lang en`) and Russian (the default).

## Try it on a sentence

Install Airlint in a virtual environment with Python 3.12 or newer.

```sh
python -m pip install airlint
echo "The sixth strict test is over." | airlint check --lang en --backend rules -
```

```text
<stdin>:1:5: ART001 Hard junction: at least 6 consecutive consonants in “sixth strict”. Try reordering or replacing one word.
```

Read the original line aloud, then try separating “sixth” and “strict”: “We finished the sixth of the strict tests.”
This edit clears the warning.

![Terminal recording of the original English line, the consonant warning and the edit that clears them](https://raw.githubusercontent.com/kmmbvnr/airlint/main/examples/english-demo.gif)

## Check your draft

To see where a narrator might pause, check a script with the breath timeline turned on.

```sh
airlint check draft.md --lang en --explain
```

Airlint uses the installed speech model when available. Otherwise it estimates timing from pronunciation rules.
For timing and pitch from a synthetic voice, follow the [English setup guide for Kokoro](https://github.com/kmmbvnr/airlint/blob/main/docs/guide.md#us-english).

## Scientific foundations

### Speech between breaths

Wang et al. (2010) measured airflow during passage reading. Across 273 breath groups, the mean duration was 4.05 seconds.
In spontaneous speech, Székely et al. (2020) found that 95 percent of single breath groups lasted at most 7.9 seconds.
Airlint uses eight seconds as a configurable warning threshold. It can flag a shorter passage if the sounds in it exhaust the simulated air supply.
The threshold is an editorial choice informed by these distributions. [Breath group analysis in healthy adults](https://pmc.ncbi.nlm.nih.gov/articles/PMC2945274/) · [Breathing and speech planning in spontaneous speech synthesis](https://www.speech.kth.se/tts-demos/szekely2020breathing.pdf)

### Punctuation and phrasing

Campione and Véronis (2002) compared readings in five languages. Readers often continued through weak punctuation without pausing.
Airlint assigns different pause durations to commas and sentence endings. [Pauses and punctuation in speech synthesis](https://aclanthology.org/2002.jeptalnrecital-long.15/)

Krivnova (2010) analyzed ten readings of the same passage. Within paragraphs, readers inhaled at 94 percent of sentence boundaries.
Within sentences, they inhaled at 65 percent of clause boundaries. [Breathing pauses in connected speech](https://narodnoe.org/downloads/states/16880)

Kachkovskaia and Skrelin (2020) found that silence at a phrase boundary depends in part on the speaker.
Airlint allows a breath at certain clause boundaries when its simulated air supply runs low.
[Prosodic phrasing in spontaneous and read speech](https://www.isca-archive.org/speechprosody_2020/kachkovskaia20_speechprosody.html)

### Articulation

Goldstein et al. (2007) tracked tongue movements as speakers repeated word pairs with alternating initial consonants.
In some errors, the movement for one consonant intruded on the other. This observation motivated a check for recurring consonant patterns.
Airlint defines the patterns for each language and sets the repetition threshold. [Dynamic action units slip in speech production errors](https://pmc.ncbi.nlm.nih.gov/articles/PMC2394196/)

### Model and validation

Airlint combines estimates of timing, breath and articulation to mark passages for an editor to read aloud.
Our English evaluation found warnings in deliberately difficult passages that cleared after revision. How often such warnings help in ordinary drafts remains an open question.
The [parameter table](https://github.com/kmmbvnr/airlint/blob/main/docs/research/parameters.yaml) records the assumptions, and the [English evaluation](https://github.com/kmmbvnr/airlint/blob/main/qa/reports/177-english-acceptance.md) describes the test passages and their limits.

## Further reading

The [user guide](https://github.com/kmmbvnr/airlint/blob/main/docs/guide.md) covers the rules, report formats, optional speech models and Python API.
The [literature review](https://github.com/kmmbvnr/airlint/blob/main/docs/research/literature.md) documents the evidence behind the model.

Airlint is available under the [MIT license](https://github.com/kmmbvnr/airlint/blob/main/LICENSE).
