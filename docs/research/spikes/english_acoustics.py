"""Replay two frozen US FLEURS prompts with a pinned Kokoro ONNX export."""

import csv
import io
import json
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import onnx
import onnxruntime as ort
import soundfile as sf
from misaki.espeak import EspeakFallback


def predictor(path):
    model = onnx.load(path)
    # Expose the post-rounding/clipping durations and F0 projection before decoding.
    for name in ("/encoder/Clip_output_0", "/encoder/F0_proj/Conv_output_0"):
        model.graph.output.append(
            onnx.helper.make_tensor_value_info(name, onnx.TensorProto.FLOAT, None)
        )
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.log_severity_level = 3
    return ort.InferenceSession(
        model.SerializeToString(), options, providers=["CPUExecutionProvider"]
    )


def run(root):
    session = predictor(root / "model.onnx")
    vocab = json.loads((root / "tokenizer.json").read_text())["model"]["vocab"]
    voices = np.fromfile(root / "af_heart.bin", dtype=np.float32).reshape(-1, 1, 256)
    frontend = EspeakFallback(british=False)
    prompts = {}
    with (root / "dev.tsv").open() as src:
        for uid, fname, text, *_ in csv.reader(src, delimiter="\t", quoting=csv.QUOTE_NONE):
            prompts.setdefault(uid, (fname, text))
            if len(prompts) == 2:
                break
    assert list(prompts) == ["1590", "1544"]
    with tarfile.open(root / "dev.tar.gz") as archive:
        for uid, (fname, text) in prompts.items():
            # The first prompt uses straight single quotation marks around a beer name.
            phones, _ = frontend(SimpleNamespace(text=text.replace("'Number One'", '"Number One"')))
            ids = [vocab[ch] for ch in phones]
            assert 0 < len(ids) <= 510
            audio, frames, f0 = session.run(
                None,
                {
                    "input_ids": np.array([[0, *ids, 0]], dtype=np.int64),
                    "style": voices[len(ids)],
                    "speed": np.ones(1, dtype=np.float32),
                },
            )
            assert np.isfinite(f0).all() and np.all(frames >= 1) and frames.size == len(ids) + 2
            measured = sf.info(io.BytesIO(archive.extractfile("dev/" + fname).read())).duration
            predicted = audio.size / 24000
            print(
                uid,
                fname,
                f"symbols={len(ids)} frames={frames.sum():.0f} f0_samples={f0.size}",
                f"f0_p10_p50_p90={np.round(np.percentile(f0, [10, 50, 90]), 1)}",
                f"predicted={predicted:.3f} recorded={measured:.3f}",
                f"diff={predicted - measured:+.3f}",
            )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
