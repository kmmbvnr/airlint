"""Downloadable models (#10): an explicit cache, never filled silently during ``check``.

``airlint models download`` fetches a model into the cache directory and checks its SHA-256.
The cache is ``$AIRLINT_CACHE`` if set, else ``$XDG_CACHE_HOME/airlint`` or
``~/.cache/airlint``.
"""

from __future__ import annotations

import hashlib
import os
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ModelInfo:
    name: str
    url: str
    filename: str
    sha256: str
    size_mb: int
    license: str
    purpose: str


MODELS: dict[str, ModelInfo] = {
    "silero-v5-cis-base": ModelInfo(
        name="silero-v5-cis-base",
        url="https://models.silero.ai/models/tts/ru/v5_cis_base.pt",
        filename="v5_cis_base.pt",
        sha256="ba41b18f6a707ad93605a162998865e7c087153d2e010a26dd02229dab0e672a",
        size_mb=92,
        license="MIT (silero-models LICENSE_CIS)",
        purpose="level-2 durations and pitch for --backend tts (#10)",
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
    if not path.is_file():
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
    info = MODELS.get(name)
    if info is None:
        raise ModelError(f"unknown model {name!r} (known: {', '.join(MODELS)})")
    path = model_path(name)
    if path.is_file() and not force:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(path.suffix + ".part")
    try:
        with urllib.request.urlopen(info.url, timeout=60) as response, part.open("wb") as out:
            while chunk := response.read(1 << 20):
                out.write(chunk)
    except OSError as exc:
        part.unlink(missing_ok=True)
        raise ModelError(f"download of {name} failed: {exc}") from exc
    digest = _sha256(part)
    if digest != info.sha256:
        part.unlink(missing_ok=True)
        raise ModelError(f"{name}: SHA-256 mismatch (got {digest}, expected {info.sha256})")
    part.replace(path)
    return path
