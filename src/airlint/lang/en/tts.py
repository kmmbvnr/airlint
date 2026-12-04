"""CPU duration and F0 predictions from the pinned Kokoro v1 US English graph."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from statistics import median

from airlint import models
from airlint.lang.en.boundaries import apply_quiet_intervals, word_pauses
from airlint.phonetics import Pause, PauseKind, Text, Token

# The export uses single symbols for US diphthongs and affricates.
_SYMBOL = {"aʊ": "W", "aɪ": "I", "eɪ": "A", "oʊ": "O", "ɔɪ": "Y", "tʃ": "ʧ", "dʒ": "ʤ", "ɝ": "ɜɹ"}
_PUNCT = {
    PauseKind.COMMA: ",",
    PauseKind.COLON: ":",
    PauseKind.SEMICOLON: ";",
    PauseKind.DASH: "—",
    PauseKind.ELLIPSIS: "…",
    PauseKind.FULL_STOP: ".",
    PauseKind.QUESTION: "?",
    PauseKind.EXCLAMATION: "!",
}
_OUTPUTS = (
    "/encoder/Clip_output_0",
    "/encoder/F0_proj/Conv_output_0",
    "/encoder/N_proj/Conv_output_0",
)


class Kokoro:
    def __init__(self, graph: Path, voice: Path, tokenizer: Path):
        try:
            import numpy as np
            import onnx
            import onnxruntime as ort
        except ImportError as exc:
            raise models.ModelError(
                "English TTS needs pip install 'airlint[english-neural]'"
            ) from exc
        model = onnx.load(graph)
        for name in _OUTPUTS:
            model.graph.value_info.append(
                onnx.helper.make_tensor_value_info(name, onnx.TensorProto.FLOAT, None)
            )
        # Extract only the predictor dependency graph. The waveform decoder is never run.
        model = onnx.utils.Extractor(model).extract_model(
            ["input_ids", "style", "speed"], list(_OUTPUTS)
        )
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.log_severity_level = 3
        self.session = ort.InferenceSession(
            model.SerializeToString(), options, providers=["CPUExecutionProvider"]
        )
        self.voices = np.fromfile(voice, dtype=np.float32).reshape(-1, 1, 256)
        self.vocab = json.loads(tokenizer.read_text())["model"]["vocab"]

    def predict(self, symbols: str):
        import numpy as np

        ids = [self.vocab[c] for c in symbols]
        durations, pitch, energy = self.session.run(
            list(_OUTPUTS),
            {
                "input_ids": np.array([[0, *ids, 0]], dtype=np.int64),
                "speed": np.ones(1, dtype=np.float32),
                # The pinned ONNX recipe indexes by length. Its 510-row voice
                # table ends at row 509 even though the encoder accepts 510 symbols.
                "style": self.voices[min(len(ids), len(self.voices) - 1)],
            },
        )
        frames = durations.reshape(-1).astype(int)
        pitch = pitch.reshape(-1)
        energy = energy.reshape(-1)
        if len(energy) != len(pitch):
            raise models.ModelError("Kokoro returned a misaligned noise envelope")
        if len(frames) != len(ids) + 2 or (frames < 1).any() or len(pitch) != 2 * frames.sum():
            raise models.ModelError("Kokoro returned misaligned duration and pitch predictions")
        # Two F0 samples per 25 ms duration frame. Exclude both boundary IDs.
        offsets = np.cumsum(frames) * 2
        return [
            (
                frames[i] * 0.025,
                pitch[offsets[i - 1] : offsets[i]],
                energy[offsets[i - 1] : offsets[i]],
            )
            for i in range(1, len(frames) - 1)
        ]


@lru_cache(maxsize=1)
def _predictor(graph: Path, voice: Path, tokenizer: Path):
    return Kokoro(graph, voice, tokenizer)


def _word_symbols(token):
    result = []
    for code, phone in zip(token.pronunciations[0], token.phonemes, strict=True):
        if phone.is_vowel and code[-1] in "12":
            result.append(("ˈ" if code[-1] == "1" else "ˌ", False))
        symbol = _SYMBOL.get(phone.symbol, phone.symbol)
        result.extend((c, phone.is_vowel and j == 0) for j, c in enumerate(symbol))
    return result


def _annotate_chunk(predictor, chunk, pauses):
    if not chunk:
        return
    predictions = predictor.predict("".join(c for c, _, _ in chunk))
    for (_, owner, vowel), (seconds, pitch, _) in zip(chunk, predictions, strict=True):
        if isinstance(owner, Token):
            owner.tts_seconds = (owner.tts_seconds or 0.0) + float(seconds)
            if vowel:
                voiced = [float(hz) for hz in pitch if hz >= 50]
                if voiced:
                    owner.pitch.append(median(voiced))
        elif isinstance(owner, Pause) and owner.kind in {
            PauseKind.COMMA,
            PauseKind.COLON,
            PauseKind.SEMICOLON,
            PauseKind.DASH,
        }:
            owner.tts_seconds = float(seconds)
    if pauses:
        apply_quiet_intervals(chunk, predictions, pauses)


def predictor():
    return _predictor(*(models.require(name) for name in models.KOKORO_FILES))


def annotate(doc: Text):
    voice = predictor()
    for sentence in doc.sentences:
        chunk = []
        pauses = word_pauses(sentence.items)
        for item in sentence.items:
            if isinstance(item, Pause):
                symbol = _PUNCT.get(item.kind)
                unit = [(symbol, item, False)] if symbol else []
            else:
                unit = [(c, item, v) for c, v in _word_symbols(item)] if item.pronunciations else []
                if not unit or len(unit) > 510:
                    _annotate_chunk(voice, chunk, pauses)
                    chunk = []
                    continue
                if chunk:
                    unit.insert(
                        0, (" ", chunk[-1][1] if isinstance(chunk[-1][1], Token) else None, False)
                    )
            if len(chunk) + len(unit) > 510:
                _annotate_chunk(voice, chunk, pauses)
                chunk = []
                if unit and unit[0][0] == " ":
                    unit.pop(0)
            chunk.extend(unit)
        _annotate_chunk(voice, chunk, pauses)
