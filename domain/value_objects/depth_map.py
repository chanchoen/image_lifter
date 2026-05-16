from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class DepthMap:
    frame_index: int
    data: np.ndarray        # (H, W) float32, metric depth in scene units
    confidence: np.ndarray  # (H, W) float32, 0–1
