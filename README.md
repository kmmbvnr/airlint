# Airlint

[![PyPI version](https://img.shields.io/pypi/v/airlint.svg)](https://pypi.org/project/airlint/) [![CI status on main](https://github.com/kmmbvnr/airlint/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kmmbvnr/airlint/actions/workflows/ci.yml?query=branch%3Amain)

Airlint finds phrases that may be hard to read aloud. Give it a script or a Markdown draft
and it marks the words where you might stumble, run short of breath or fall into a repetitive rhythm.

**Supported languages:** US English (experimental, select with `--lang en`) and Russian (the default).

## Try it on a sentence

Install Airlint in a virtual environment with Python 3.12 or newer.

```sh
python -m pip install airlint
echo "The sixth strict test starts at six." | airlint check --lang en -
```

```text
<stdin>:1:5: ART001 Hard junction: at least 6 consecutive consonants in “sixth strict”. Try reordering or replacing one word.
<stdin>:1:5: ART003 Stress clash: 4 adjacent primary lexical stresses in “sixth strict test starts”. Read the sequence aloud.
```

Read the original line aloud, then try moving the time to the front: “At six we begin the sixth of the strict tests.”
This edit clears both warnings.

![Terminal recording of the original English line, its two warnings and the edit that clears them](https://raw.githubusercontent.com/kmmbvnr/airlint/main/examples/english-demo.gif)

## Check your draft

To see where a narrator might pause, check a script with the breath timeline turned on.

```sh
airlint check draft.md --lang en --explain
```

The default check estimates timing from pronunciation rules. For timing and pitch from a synthetic voice,
follow the [English setup guide for Kokoro](https://github.com/kmmbvnr/airlint/blob/main/docs/guide.md#us-english).

## What the estimates are based on

Wang and colleagues found that readers spoke for about four seconds between breaths on average.
In spontaneous speech, Székely and colleagues measured a 95th percentile of 7.9 seconds. Airlint gives a warning
when a stretch exceeds eight seconds, or sooner if the model predicts that the reader has run out of air.
[Reading study](https://pmc.ncbi.nlm.nih.gov/articles/PMC2945274/?report=classic) · [Spontaneous speech study](https://www.speech.kth.se/tts-demos/szekely2020breathing.pdf)

Campione and Véronis found that pause length varies with punctuation. Krivnova observed that
the ten readers in her study were more likely to breathe between sentences than between clauses.
Kachkovskaia and Skrelin also found variation among speakers. Airlint allows a breath at some
clause boundaries when the reader may need one.
[Pauses and punctuation](https://aclanthology.org/2002.jeptalnrecital-long.15/) · [Breath placement](https://narodnoe.org/downloads/states/16880) · [Phrasing across speakers](https://www.isca-archive.org/speechprosody_2020/kachkovskaia20_speechprosody.html)

Goldstein and colleagues observed competing movements of the mouth when speakers stumbled over repeated words.
Their work informed a check for repeated consonant patterns. The patterns depend on the language,
and Airlint sets the repetition threshold. [Speech production study](https://doi.org/10.1016/j.cognition.2006.05.010)

## Further reading

The [user guide](https://github.com/kmmbvnr/airlint/blob/main/docs/guide.md) covers the rules, report formats, optional speech models and Python API.
The [research notes](https://github.com/kmmbvnr/airlint/blob/main/docs/research/literature.md) and [parameter table](https://github.com/kmmbvnr/airlint/blob/main/docs/research/parameters.yaml) explain how the defaults were chosen.

Airlint is available under the [MIT license](https://github.com/kmmbvnr/airlint/blob/main/LICENSE).
