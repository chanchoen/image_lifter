from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LiftResultDto:
    point_cloud_path: Path
    depth_map_paths: list[Path]
    camera_pose_path: Path       # .npy  shape (S, 4, 4)
    camera_intrinsics_path: Path  # .npy  shape (S, 3, 3)
