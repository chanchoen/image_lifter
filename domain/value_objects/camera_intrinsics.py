from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CameraIntrinsics:
    frame_index: int
    matrix: np.ndarray  # (3, 3) float64, K matrix [fx 0 cx; 0 fy cy; 0 0 1]
