# US English acceptance controls and optional acoustic model

The [frozen cases](spikes/english-controls.yaml) give source text, half-open Unicode spans, pronunciation or editorial expectations and provenance. The Douglass excerpt is human-authored. All judgements, including those on the human passage, were generated for this research task. Use the cases alongside the [stack](stack-en.md) and the [PM pronunciation decision](https://github.com/kmmbvnr/airlint/issues/87). QA owns independent human read-aloud ratings.

## Acoustic protocol fixed before inference

Use the first two distinct prompt IDs in the pinned US English FLEURS validation TSV, 1590 and 1544. Read the first recording for each. Run the full written prompts through one US English voice at normal speed. Compare total predicted time against the untrimmed duration of each recorded waveform and report signed differences. The recording includes leading and trailing silence. Report the time unit and whether each pitch quantity is a predictor output or measured from a waveform. Two utterances are an integration check only. Do not select a voice, speed or threshold based on agreement.

## Candidate and result

Kokoro v1.0 with the American voice af_heart is a viable optional CPU predictor. Both runs returned one duration per **input symbol**, including stress marks, spaces, punctuation and both boundary IDs, plus a time-varying predicted F0 contour. Word-level use requires a mapping from spoken symbols back to source spans. Reading the ONNX file through its public output alone gives only a waveform. The [spike](spikes/english_acoustics.py) adds two graph outputs in memory and checks that every input symbol received a duration. Pin the export or verify those tensor names when upgrading. [Pinned model card and usage](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/blob/1939ad2a8e416c0acfeecc08a694d14ef25f2231/README.md) · [Upstream duration and F0 calls](https://github.com/hexgrad/kokoro/blob/dfb907a02bba8152ca444717ca5d78747ccb4bec/kokoro/model.py)

| US FLEURS prompt | Input symbols excluding padding | Duration frames | Predicted F0 samples | Predicted audio | Recorded audio | Difference |
|---|---:|---:|---:|---:|---:|---:|
| 1590 | 135 | 345 | 690 | 8.625 s | 11.460 s | −2.835 s |
| 1544 | 151 | 398 | 796 | 9.950 s | 12.840 s | −2.890 s |

In both runs one duration frame corresponded to 600 waveform samples at 24 kHz (25 ms). The F0 projection produced one sample per 12.5 ms. Its 10th/50th/90th percentiles across **all** frames were 8.6/170.9/228.9 Hz and 8.3/172.7/237.8 Hz. The generator consumes F0 as cycles per second. Very low outputs include unvoiced regions, so these percentiles cannot serve as a speaker's voiced pitch range. [Upstream F0 oscillator](https://github.com/hexgrad/kokoro/blob/dfb907a02bba8152ca444717ca5d78747ccb4bec/kokoro/istftnet.py)

The mean absolute utterance discrepancy was 2.863 s. Both recordings are tagged male and the model voice is female. The comparison includes silence in the files, and the authors provide no word, F0 or inhalation labels here. Speaker count and overlap with Kokoro's training material are unverified. These checks establish access to time and pitch predictions, while accuracy for word durations, pause placement and monotony warnings remains open. [FLEURS dataset card and CC BY 4.0 license](https://huggingface.co/datasets/google/fleurs/blob/70bb2e84b976b7e960aa89f1c648e09c59f894dd/README.md)

**Availability and licenses.** The export and upstream weights declare Apache 2.0. The quantized graph occupies 92,361,116 bytes, and the voice table occupies 522,240 bytes. The research frontend uses Misaki's US eSpeak fallback on the full prompt to retain punctuation. One pair of quotation marks around a beer name is normalized before phonemization. This frontend loads the GPL eSpeak engine in process. For the product, retain the #70 separately installed subprocess boundary or validate a compatible permissive symbol mapping. Generated pitch and timing can change with phonemization. [Upstream weights](https://huggingface.co/hexgrad/Kokoro-82M) · [Misaki fallback](https://github.com/hexgrad/misaki/blob/main/misaki/espeak.py) · [eSpeak NG license](https://github.com/espeak-ng/espeak-ng/blob/master/COPYING)

## Replay

From the repository checkout, download these files to a local directory. The TSV and archive are from Google FLEURS, English (US), validation split. The script reads the WAV headers for the first recording of each prompt. It requires no hosted inference, GPU or author credentials.

```sh
data_dir=$(mktemp -d)
model=https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/1939ad2a8e416c0acfeecc08a694d14ef25f2231
fleurs=https://huggingface.co/datasets/google/fleurs/resolve/70bb2e84b976b7e960aa89f1c648e09c59f894dd/data/en_us
curl -fLsS "$model/onnx/model_quantized.onnx" -o "$data_dir/model.onnx"
curl -fLsS "$model/voices/af_heart.bin" -o "$data_dir/af_heart.bin"
curl -fLsS "$model/tokenizer.json" -o "$data_dir/tokenizer.json"
curl -fLsS "$fleurs/dev.tsv" -o "$data_dir/dev.tsv"
curl -fLsS "$fleurs/audio/dev.tar.gz" -o "$data_dir/dev.tar.gz"
uv run --no-project --with onnx==1.23.2 --with onnxruntime==1.32.0 --with numpy==2.5.5 \
  --with misaki==0.9.4 --with phonemizer-fork==3.3.2 --with espeakng-loader==0.2.4 \
  --with soundfile==0.13.1 python docs/research/spikes/english_acoustics.py "$data_dir"
```

SHA-256 for verifying downloads:

```text
fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478  model.onnx
d583ccff3cdca2f7fae535cb998ac07e9fcb90f09737b9a41fa2734ec44a8f0b  af_heart.bin
77a02c8e164413299b4b4c403b14f8e0e1c1b727db4d46a09d6327b861060a34  tokenizer.json
9d57ee7e91e9d4c92edb39f6bbea668ef8dc2a3ff96eb510d5580b2ad05d17ec  dev.tsv
2658fda72f199e12676ecac9415094667a4e14e149b146e568ea00b2a2f0954c  dev.tar.gz
```
