from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class PointCloud:
    xyz: np.ndarray         # (N, 3) float32
    rgb: np.ndarray         # (N, 3) uint8
    confidence: np.ndarray  # (N,)   float32, 0–1
