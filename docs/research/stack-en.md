# English front end for airlint

Use US English for the first backend. Read the upstream CMU dictionary directly, retain lexical stress and pronunciation variants, and pass unknown spellings to an optional local US-English eSpeak NG subprocess. The dictionary covers 27 of 30 deliberately difficult spellings in the spike. Coverage alone says little about contextual accuracy: the first entry for *record* has verb stress even in “a record.”

The Python `cmudict` 1.1.3 distribution carries GPL-3.0-or-later on its wrapper. The upstream pronunciation data carries the CMU BSD-style license. Distribute the data with its copyright and license notice and use the small reader in the spike. No trained weights are required. [Dictionary and license](https://github.com/cmusphinx/cmudict/blob/74790861f652b15e4ac49015a90074ad62a27690/LICENSE) · [Python wrapper](https://github.com/prosegrinder/python-cmudict)

## Reproduce

Run from the checkout on Python 3.12 with an optional `espeak-ng` 1.52 executable on PATH. The dictionary SHA-256 is `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`.

```sh
curl -fLsS https://raw.githubusercontent.com/cmusphinx/cmudict/74790861f652b15e4ac49015a90074ad62a27690/cmudict.dict -o /tmp/airlint-en.dict
uv run --no-project --with pysbd==0.3.4 --with inflect==7.6.0 python docs/research/spikes/en_g2p.py /tmp/airlint-en.dict --bench
```

The three original diagnostic paragraphs exercise a title, cardinals, tense, stress-changing heteronyms, initialisms and an invented place name. ARPAbet digits 0, 1 and 2 indicate absent, primary and secondary lexical stress. The fallback prints IPA with its own stress marks. Development must map both alphabets into the engine's phoneme classes, preserve source offsets through expansion and flag unknown or unresolved pronunciations. An absent executable leaves an explicit unknown.
