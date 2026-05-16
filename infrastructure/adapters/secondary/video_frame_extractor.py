from __future__ import annotations

import logging
from pathlib import Path

import cv2

from domain.value_objects.rgb_frame import RgbFrame

_logger = logging.getLogger(__name__)


def extract_frames(
    video_path: Path,
    max_frames: int = 100,
    step: int = 1,
) -> list[RgbFrame]:
    """Extract up to max_frames RGB frames from a video file.

    Args:
        video_path: Path to the input video.
        max_frames: Maximum number of frames to return.
        step: Sample every Nth frame (1 = every frame).

    Returns:
        Ordered list of RgbFrame value objects.
    """
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open video: {video_path}")

    frames: list[RgbFrame] = []
    raw_index = 0
    result_index = 0

    while result_index < max_frames:
        ret, bgr = cap.read()
        if not ret:
            break
        if raw_index % step == 0:
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            frames.append(RgbFrame(index=result_index, data=rgb))
            result_index += 1
        raw_index += 1

    cap.release()
    _logger.info(
        "Extracted %d frames from %s (step=%d).", len(frames), video_path, step
    )
    return frames
