"""Finds where faces are. It doesn't recognise anyone, and nothing leaves this machine."""

import os
from pathlib import Path
from typing import Any, Literal

from reelmaker_worker.engine.framing import Look
from reelmaker_worker.media.tools import BadFile, run_in_pieces

MODEL_PATH = Path(os.environ.get("FACE_MODEL_PATH", "/models/yunet-2023mar.onnx"))
VERSION = "yunet-2023mar-1"
LOOKS_A_SECOND = 4
SIDE = 960  # Of the copy it looks at, in pixels.
SCORE, OVERLAP = 0.75, 0.3  # From SP4, where it followed 9 of 13 wide shots.
MOST = 8  # Faces in one look, the largest.
SMALLEST = 0.03  # Of the height. Smaller ones are passers-by, or no faces at all.


def find_faces(proxy: Path, kind: Literal["photo", "video"], width: int, height: int) -> list[Look]:
    import cv2  # Slow to load, and only some jobs need it.
    import numpy as np

    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"The face model is missing: {MODEL_PATH}")
    shrink = SIDE / max(width, height)
    w, h = (max(2, round(side * shrink / 2) * 2) for side in (width, height))
    rate = f"setpts=PTS-STARTPTS,fps={LOOKS_A_SECOND}," if kind == "video" else ""
    pieces = run_in_pieces(
        *("ffmpeg", "-i", proxy, "-map", "0:v:0", "-vf", f"{rate}scale={w}:{h}"),
        *("-f", "rawvideo", "-pix_fmt", "bgr24", "-"),
        size=w * h * 3,
        bad="broken",
    )
    cv2.setNumThreads(1)  # More threads only cost more. Several files are looked at at once.
    detector: Any = cv2.FaceDetectorYN.create(str(MODEL_PATH), "", (w, h), SCORE, OVERLAP, 50)
    looks: list[Look] = []
    for n, piece in enumerate(pieces):  # One at a time: a long video doesn't fit in memory.
        try:
            found = detector.detect(np.frombuffer(piece, np.uint8).reshape(h, w, 3))[1]
        except cv2.error as error:
            raise BadFile("no_look") from error
        faces = [
            [round(float(value), 4) for value in (x / w, y / h, fw / w, fh / h)]
            for x, y, fw, fh in (() if found is None else found[:, :4])
            if fh / h >= SMALLEST
        ]
        faces.sort(key=lambda face: -face[3])
        looks.append(Look(n / LOOKS_A_SECOND if kind == "video" else 0, faces[:MOST]))
    return looks
