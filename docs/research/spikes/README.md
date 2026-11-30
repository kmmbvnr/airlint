# Research spikes

Small throwaway scripts that back the decisions in [`../stack.md`](../stack.md).
Run each one in its own virtualenv with `python -I` (isolated mode). Downloaded models live
outside the repository.

## piper_durations.py — per-phoneme durations from Piper without the vocoder (#2, for #10)

```sh
uv venv -p 3.11 .venv && . .venv/bin/activate
uv pip install -r docs/research/spikes/requirements-piper.txt huggingface_hub
brew install espeak-ng            # or apt install espeak-ng
python - <<'EOF'
from huggingface_hub import hf_hub_download
for f in ["ru/ru_RU/denis/medium/ru_RU-denis-medium.onnx",
          "ru/ru_RU/denis/medium/ru_RU-denis-medium.onnx.json"]:
    print(hf_hub_download("rhasspy/piper-voices", f, local_dir="models"))
EOF
python -I docs/research/spikes/piper_durations.py models/ru/ru_RU/denis/medium/ru_RU-denis-medium.onnx \
    "Замок на двери был сломан, и мы вошли в дом." --verify-hop --bench 50
```

On the first run the script writes `<model>.dp.onnx` next to the model. That file is the
graph cut at `/Ceil_output_0`, and it contains only the text encoder (`enc_p`) and the
duration predictor (`dp`).

Sample outputs: [`output/`](output/) (irina, denis, dmitri voices, 2026-11-30, macOS arm64, 1 CPU thread).

## silero_dur_pitch.py: durations and pitch from Silero `v5_cis_base` (MIT) without the vocoder (#2, for #10)

```sh
uv venv -p 3.11 .venv && . .venv/bin/activate
uv pip install -r docs/research/spikes/requirements-silero.txt
curl -LO https://models.silero.ai/models/tts/ru/v5_cis_base.pt
python -I docs/research/spikes/silero_dur_pitch.py v5_cis_base.pt \
    "Замок на двери был сломан, и мы вошли в дом." --speaker ru_dmitriy --verify --bench 50
```

The script stresses the text with silero-stress. It then calls only `dur_predictor` and
`pitch_predictor` and prints symbol → frames → ms → pitch. `--verify` runs the full TTS
once to check the 12.5 ms frame.

## Other spikes

| Script | What | Data |
|---|---|---|
| `stress_compare.py` | silero-stress vs RUAccent, accuracy and speed | `checkset.tsv` |
| `segment_compare.py` | razdel vs stanza vs spaCy sentence splitting | built-in cases |
| `g2p_spike.py` | silero-stress → russian_g2p per word, offsets, phoneme classes, inventory | `checkset.tsv` + UD Taiga test |
| `syntax_notes.py` | spaCy parses of tight commas and suspended predicates (notes for #8) | built-in sentences |
| `parser_compare.py` | stanza / spaCy sm, lg / slovnet: UAS, LAS, nsubj→head, speed | UD test `.conllu`, downloaded separately |
