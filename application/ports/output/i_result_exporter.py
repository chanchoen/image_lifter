from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from domain.aggregates.reconstruction_result import ReconstructionResult


class IResultExporter(ABC):
    @abstractmethod
    def export(
        self, result: ReconstructionResult, output_dir: Path
    ) -> dict[str, Path | list[Path]]:
        """Persist reconstruction artifacts to output_dir.

        Returns a dict with keys:
            "point_cloud"       → Path (.ply)
            "depth_maps"        → list[Path] (per-frame .npy)
            "camera_poses"      → Path (.npy, shape S×4×4)
            "camera_intrinsics" → Path (.npy, shape S×3×3)
        """
