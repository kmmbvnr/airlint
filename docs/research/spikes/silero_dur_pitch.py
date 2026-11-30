"""Spike for #2: per-symbol durations AND pitch from Silero `v5_cis_base` (MIT) without the vocoder.

The Silero v5 package is FastPitch-like. Its TorchScript model has four children:
`tacotron` (encoder + mel decoder), `vocoder`, `dur_predictor`, `pitch_predictor`.
This script calls only `dur_predictor` and `pitch_predictor`.

- duration in frames = max(0, round(exp(log_dur) - 1)), the same formula as the model's forward().
- pitch = the predictor's per-symbol value (normalized units, not Hz).
- `--verify` runs the full TTS once (vocoder included) to measure samples per frame.

Input text must carry stress marks (`к+ошка`), because `v5_cis_base` has no built-in
stresser. The script stresses the text with silero-stress (MIT) first.

Usage
    python -I silero_dur_pitch.py v5_cis_base.pt "Текст." [--speaker ru_dmitriy] [--verify] [--bench 50]

Model: https://models.silero.ai/models/tts/ru/v5_cis_base.pt (MIT, see
https://github.com/snakers4/silero-models/blob/master/LICENSE_CIS).
Requires: torch, silero-stress.
"""

import argparse
import time

import torch

torch.set_num_threads(1)
torch.set_grad_enabled(False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("package")
    ap.add_argument("text")
    ap.add_argument("--speaker", default="ru_dmitriy")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--bench", type=int, default=0)
    a = ap.parse_args()

    from silero_stress import load_accentor

    stressed = load_accentor("ru")(a.text)

    model = torch.package.PackageImporter(a.package).load_pickle("tts_models", "model")
    pk = model.packages[-1]
    pk.unpack_q_model()
    pk.q_model_unpacked = True
    speaker_ids, model_id = pk.get_speakers(a.speaker)
    jm = pk.models[model_id]

    sentences, _, break_lens, rates, pitches, _ = pk.prepare_tts_model_input(stressed, False, speaker_ids, "ru")
    sequence, _, _, _ = pk.merge_batch_model(sentences, break_lens, rates, pitches)
    spk = torch.tensor(speaker_ids, dtype=torch.long)
    mask = sequence == 0  # make_token_len_mask(sequence.T) in the model

    def predict():
        log_dur = jm.dur_predictor(sequence, spk, mask, 1.0, None)
        dur = torch.clamp(torch.round(torch.exp(log_dur) - 1), min=0)
        dur[..., 0] = torch.clamp(dur[..., 0], max=5)  # forward() caps the leading symbol at 5 frames
        pitch = jm.pitch_predictor(sequence, spk, mask, 1.0)
        return dur.reshape(-1), pitch.reshape(-1)

    dur, pitch = predict()
    ids = sequence.reshape(-1).tolist()
    syms = [pk.id_to_symbol.get(i, f"<{i}>") for i in ids]
    print(f"stressed input: {stressed}")
    print(f"speaker={a.speaker}  window={pk.window * 1000:.1f} ms per frame (wrapper constant)")
    print("symbol\tframes\tms\tpitch")
    for s, d, p in zip(syms, dur.tolist(), pitch.tolist()):
        label = {" ": "<space>", "_": "<pad>"}.get(s, s)
        print(f"{label}\t{int(d)}\t{d * pk.window * 1000:.0f}\t{p:+.2f}")
    total = int(dur.sum())
    print(f"total: {total} frames = {total * pk.window:.2f} s")

    if a.bench:
        t = time.perf_counter()
        for _ in range(a.bench):
            predict()
        dt = time.perf_counter() - t
        print(f"bench: {a.bench / dt:.1f} sentences/s (dur+pitch predictors only, 1 thread, {len(ids)} symbols)")

    if a.verify:
        audio = model.apply_tts(text=stressed, speaker=a.speaker, sample_rate=48000)
        print(f"verify: audio {len(audio)} samples @48k / {total} predicted frames = "
              f"{len(audio) / total:.1f} samples per frame ({1000 * len(audio) / total / 48000:.2f} ms)")


if __name__ == "__main__":
    main()
