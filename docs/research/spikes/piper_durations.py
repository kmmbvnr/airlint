"""Spike for #2: per-phoneme durations from a Piper (VITS) Russian voice without the vocoder.

What it does
1. Cuts the Piper ONNX graph at the duration predictor output (`/Ceil_output_0`, VITS `w_ceil`,
   frames per input symbol), keeping only the text encoder (`enc_p`) and the duration
   predictor (`dp`). The flow and the HiFi-GAN decoder are dropped.
2. Phonemizes text the way piper-phonemize does: espeak-ng IPA, one Unicode codepoint per
   symbol, clause punctuation re-attached, BOS `^`, pad `_` after every symbol, EOS `$`.
   espeak-ng is called as a subprocess (it is GPL-3.0; we do not link it).
3. Runs the cut model and prints symbol -> frames -> ms.

Frame size: Piper "medium" voices use hop_length 256 at 22 050 Hz -> 11.61 ms per frame.
`--verify-hop` runs the full model once and checks len(audio) / sum(frames) == 256.

Usage
    python -I piper_durations.py MODEL.onnx "Текст." [--verify-hop] [--noise-w 0]

Requires: onnx, onnxruntime, numpy, espeak-ng on PATH.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time

import numpy as np
import onnx
import onnx.utils
import onnxruntime as ort

DUR_TENSOR = "/Ceil_output_0"
CLAUSE_RE = re.compile(r"([^,.;:!?…—]+)([,.;:!?…—]*)")


def cut_model(full_path: str) -> str:
    out = full_path.replace(".onnx", ".dp.onnx")
    if not os.path.exists(out):
        onnx.utils.extract_model(full_path, out, ["input", "input_lengths", "scales"], [DUR_TENSOR])
    return out


def espeak_ipa(text: str, voice: str) -> str:
    res = subprocess.run(
        ["espeak-ng", "-q", "-v", voice, "--ipa"], input=text, capture_output=True, text=True, check=True
    )
    return " ".join(res.stdout.split())


def phonemize(text: str, voice: str) -> list:
    """Return a list of symbols (codepoints), punctuation kept like piper-phonemize does."""
    symbols = []
    for words, punct in CLAUSE_RE.findall(text):
        if not words.strip():
            continue
        ipa = espeak_ipa(words, voice)
        symbols.extend(list(ipa))
        p = punct[:1].replace("…", ".").replace("—", ",")  # piper keeps , . ; : ! ? only
        if p:
            symbols.append(p)
        symbols.append(" ")
    while symbols and symbols[-1] == " ":
        symbols.pop()
    return symbols


def to_ids(symbols, id_map):
    ids, kept = list(id_map["^"]), ["^"]
    ids += id_map["_"]
    kept.append("_")
    for s in symbols:
        if s not in id_map:
            print(f"warning: symbol {s!r} not in phoneme_id_map, skipped", file=sys.stderr)
            continue
        ids += id_map[s]
        kept.append(s)
        ids += id_map["_"]
        kept.append("_")
    ids += id_map["$"]
    kept.append("$")
    return ids, kept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("text")
    ap.add_argument("--noise-w", type=float, default=0.0, help="SDP noise; 0 = deterministic")
    ap.add_argument("--length-scale", type=float, default=1.0)
    ap.add_argument("--verify-hop", action="store_true")
    ap.add_argument("--bench", type=int, default=0, help="repeat N times and report sentences/s")
    a = ap.parse_args()

    cfg = json.load(open(a.model + ".json"))
    sr = cfg["audio"]["sample_rate"]
    hop = 256
    frame_ms = 1000 * hop / sr

    symbols = phonemize(a.text, cfg["espeak"]["voice"])
    ids, kept = to_ids(symbols, cfg["phoneme_id_map"])
    feeds = {
        "input": np.array([ids], dtype=np.int64),
        "input_lengths": np.array([len(ids)], dtype=np.int64),
        "scales": np.array([cfg["inference"]["noise_scale"], a.length_scale, a.noise_w], dtype=np.float32),
    }
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    sess = ort.InferenceSession(cut_model(a.model), opts, providers=["CPUExecutionProvider"])
    frames = sess.run(None, feeds)[0].reshape(-1).astype(int)
    assert len(frames) == len(kept), (len(frames), len(kept))

    # Fold each pad's frames into the preceding real symbol for a readable table.
    rows = []
    for sym, f in zip(kept, frames):
        if sym == "_" and rows:
            rows[-1][1] += f
        else:
            rows.append([sym, int(f)])
    print(f"frame = {hop}/{sr} Hz = {frame_ms:.2f} ms; noise_w={a.noise_w}")
    print("symbol\tframes\tms")
    for sym, f in rows:
        label = {" ": "<space>", "^": "<bos>", "$": "<eos>"}.get(sym, sym)
        print(f"{label}\t{f}\t{f * frame_ms:.0f}")
    total = int(frames.sum())
    print(f"total: {total} frames = {total * frame_ms / 1000:.2f} s")

    if a.bench:
        t = time.perf_counter()
        for _ in range(a.bench):
            sess.run(None, feeds)
        dt = time.perf_counter() - t
        print(f"bench: {a.bench / dt:.1f} sentences/s (dp-only, 1 thread, {len(ids)} ids)")

    if a.verify_hop:
        full = ort.InferenceSession(a.model, providers=["CPUExecutionProvider"])
        audio = full.run(None, feeds)[0].reshape(-1)
        print(f"verify: audio {len(audio)} samples / {total} frames = {len(audio) / total:.2f} samples per frame")


if __name__ == "__main__":
    main()
