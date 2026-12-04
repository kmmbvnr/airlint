"""Downloadable models (#10): an explicit cache, never filled silently during ``check``.

``airlint models download`` fetches a model into the cache directory and checks its SHA-256.
The cache is ``$AIRLINT_CACHE`` if set, else ``$XDG_CACHE_HOME/airlint`` or
``~/.cache/airlint``.

A model shipped as a wheel (the spaCy parser, #74) is unpacked: only the directory
``unpack`` inside the wheel is kept, and that directory is the model path.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import urllib.request
import zipfile
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from tempfile import TemporaryDirectory


@dataclass(frozen=True, slots=True)
class ModelInfo:
    name: str
    url: str
    filename: str
    sha256: str
    size_mb: int
    license: str
    purpose: str
    unpack: str | None = None  # directory inside a zip/wheel to keep; None = keep the file


_KOKORO_URL = (
    "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/"
    "1939ad2a8e416c0acfeecc08a694d14ef25f2231/"
)
KOKORO = "kokoro-en-v1"
KOKORO_FILES = (KOKORO, "kokoro-af-heart", "kokoro-tokenizer")


MODELS: dict[str, ModelInfo] = {
    name: ModelInfo(
        name,
        _KOKORO_URL + remote,
        filename,
        digest,
        size,
        "Apache-2.0",
        "Kokoro US English durations and F0 (af_heart)",
    )
    for name, remote, filename, digest, size in [
        (
            KOKORO,
            "onnx/model_quantized.onnx",
            "kokoro-v1-quantized.onnx",
            "fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478",
            92,
        ),
        (
            "kokoro-af-heart",
            "voices/af_heart.bin",
            "kokoro-af-heart.bin",
            "d583ccff3cdca2f7fae535cb998ac07e9fcb90f09737b9a41fa2734ec44a8f0b",
            1,
        ),
        (
            "kokoro-tokenizer",
            "tokenizer.json",
            "kokoro-tokenizer.json",
            "77a02c8e164413299b4b4c403b14f8e0e1c1b727db4d46a09d6327b861060a34",
            1,
        ),
    ]
} | {
    "silero-v5-cis-base": ModelInfo(
        name="silero-v5-cis-base",
        url="https://models.silero.ai/models/tts/ru/v5_cis_base.pt",
        filename="v5_cis_base.pt",
        sha256="ba41b18f6a707ad93605a162998865e7c087153d2e010a26dd02229dab0e672a",
        size_mb=92,
        license="MIT (silero-models LICENSE_CIS)",
        purpose="level-2 durations and pitch for --backend tts (#10)",
    ),
    "spacy-en-core-web-sm": ModelInfo(
        name="spacy-en-core-web-sm",
        url="https://github.com/explosion/spacy-models/releases/download/"
        "en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
        filename="en_core_web_sm-3.8.0",
        sha256="1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85",
        size_mb=13,
        license="MIT (explosion/spacy-models)",
        purpose="US English subject and clause boundaries for syntax-aware breathing",
        unpack="en_core_web_sm/en_core_web_sm-3.8.0/",
    ),
    "spacy-ru-core-news-sm": ModelInfo(
        name="spacy-ru-core-news-sm",
        url="https://github.com/explosion/spacy-models/releases/download/"
        "ru_core_news_sm-3.8.0/ru_core_news_sm-3.8.0-py3-none-any.whl",
        filename="ru_core_news_sm-3.8.0",
        sha256="69978d47b43e2c4f329bebdb155e8e9d3861bba1a58ba25551419dae7d7e07fc",
        size_mb=15,
        license="MIT (explosion/spacy-models)",
        purpose="dependency parser for syntax-aware breathing and AIR002 (#8, #74)",
        unpack="ru_core_news_sm/ru_core_news_sm-3.8.0/",
    ),
}


class ModelError(Exception):
    pass


def cache_dir() -> Path:
    if os.environ.get("AIRLINT_CACHE"):
        return Path(os.environ["AIRLINT_CACHE"])
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "airlint"


def model_path(name: str) -> Path:
    if name not in MODELS:
        raise ModelError(f"unknown model {name!r} (known: {', '.join(MODELS)})")
    return cache_dir() / MODELS[name].filename


def require(name: str) -> Path:
    """Path of a downloaded model, or an error that says how to get it."""
    path = model_path(name)
    if not path.exists():
        raise ModelError(
            f"model {name} is not downloaded; run: airlint models download {name} "
            f"({MODELS[name].size_mb} MB into {cache_dir()})"
        )
    return path


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(name: str, *, force: bool = False) -> Path:
    if name == KOKORO:
        for asset in KOKORO_FILES[1:]:
            download(asset, force=force)
    info = MODELS.get(name)
    if info is None:
        raise ModelError(f"unknown model {name!r} (known: {', '.join(MODELS)})")
    path = model_path(name)
    if path.exists() and not force:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    # Concurrent CLI processes can accept the same download. Publish only a complete asset.
    with TemporaryDirectory(dir=path.parent) as directory:
        return _fetch(info, path, Path(directory))


def _fetch(info: ModelInfo, path: Path, directory: Path) -> Path:
    name = info.name
    part = directory / "download.part"
    try:
        with urllib.request.urlopen(info.url, timeout=60) as response, part.open("wb") as out:
            while chunk := response.read(1 << 20):
                out.write(chunk)
    except (OSError, HTTPException) as exc:
        raise ModelError(f"download of {name} failed: {exc}") from exc
    digest = _sha256(part)
    if digest != info.sha256:
        raise ModelError(f"{name}: SHA-256 mismatch (got {digest}, expected {info.sha256})")
    if info.unpack is None:
        part.replace(path)
        return path
    staging = directory / "unpack"
    with zipfile.ZipFile(part) as archive:
        for member in archive.namelist():
            if member.startswith(info.unpack) and not member.endswith("/"):
                target = staging / member[len(info.unpack) :]
                if not target.resolve().is_relative_to(staging.resolve()):
                    raise ModelError(f"{name}: unsafe path in archive: {member}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(member))
    if not staging.is_dir():
        raise ModelError(f"{name}: {info.unpack} not found in the archive")
    shutil.rmtree(path, ignore_errors=True)
    staging.replace(path)
    return path
