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
