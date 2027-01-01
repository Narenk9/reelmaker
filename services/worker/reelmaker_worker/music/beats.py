"""Beats and downbeats from Beat This!, without its optional madmom step (ADR-0026)."""

import os
from functools import cache
from pathlib import Path
from typing import Any

import numpy as np

SAMPLE_RATE = 22050
MODEL_PATH = Path(os.environ.get("BEAT_MODEL_PATH", "/models/beat_this-final0.ckpt"))


def find_beats(audio: np.ndarray) -> tuple[list[float], list[float]]:
    beats, downbeats = _model()(audio, SAMPLE_RATE)
    return [float(b) for b in beats], [float(d) for d in downbeats]


@cache
def _model() -> Any:
    # Imported here because it brings in PyTorch, which takes seconds to load.
    from beat_this.inference import Audio2Beats

    if not MODEL_PATH.exists():  # Otherwise the library would try to download one.
        raise FileNotFoundError(f"The beat model is missing: {MODEL_PATH}")
    return Audio2Beats(checkpoint_path=str(MODEL_PATH), device="cpu", dbn=False)
