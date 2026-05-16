from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CameraPose:
    frame_index: int
    extrinsic: np.ndarray  # (4, 4) float64, camera-to-world transform
