from __future__ import annotations

import logging
from pathlib import Path

import numpy as np

from application.ports.output.i_result_exporter import IResultExporter
from domain.aggregates.reconstruction_result import ReconstructionResult
from domain.value_objects.point_cloud import PointCloud

_logger = logging.getLogger(__name__)


class PlyExporter(IResultExporter):
    """Exports reconstruction artifacts to disk.

    Outputs:
        point_cloud.ply         — binary little-endian PLY with xyz + rgb
        depth_NNNN.npy          — per-frame float32 depth maps
        camera_poses.npy        — (S, 4, 4) float64 extrinsics
        camera_intrinsics.npy   — (S, 3, 3) float64 K matrices
    """

    def export(
        self, result: ReconstructionResult, output_dir: Path
    ) -> dict[str, Path | list[Path]]:
        exported: dict[str, Path | list[Path]] = {}

        # Point cloud
        pcd_path = output_dir / "point_cloud.ply"
        self._write_ply(result.point_cloud, pcd_path)
        exported["point_cloud"] = pcd_path
        _logger.info("Wrote %s (%d points)", pcd_path, len(result.point_cloud.xyz))

        # Depth maps
        depth_paths: list[Path] = []
        for dm in result.depth_maps:
            p = output_dir / f"depth_{dm.frame_index:04d}.npy"
            np.save(str(p), dm.data)
            depth_paths.append(p)
        exported["depth_maps"] = depth_paths

        # Camera poses
        poses_path = output_dir / "camera_poses.npy"
        np.save(str(poses_path), np.stack([p.extrinsic for p in result.poses]))
        exported["camera_poses"] = poses_path

        # Camera intrinsics
        intrinsics_path = output_dir / "camera_intrinsics.npy"
        np.save(str(intrinsics_path), np.stack([k.matrix for k in result.intrinsics]))
        exported["camera_intrinsics"] = intrinsics_path

        return exported

    # ──────────────────────────────────────────────────────────

    @staticmethod
    def _write_ply(cloud: PointCloud, path: Path) -> None:
        """Write binary little-endian PLY without external dependencies."""
        xyz = cloud.xyz.astype(np.float32)
        rgb = cloud.rgb.astype(np.uint8)
        N = len(xyz)

        header = (
            "ply\n"
            "format binary_little_endian 1.0\n"
            f"element vertex {N}\n"
            "property float x\n"
            "property float y\n"
            "property float z\n"
            "property uchar red\n"
            "property uchar green\n"
            "property uchar blue\n"
            "end_header\n"
        )

        # Structured array: 12 bytes xyz + 3 bytes rgb = 15 bytes/vertex
        vertex = np.empty(
            N,
            dtype=[
                ("x", np.float32), ("y", np.float32), ("z", np.float32),
                ("red", np.uint8), ("green", np.uint8), ("blue", np.uint8),
            ],
        )
        vertex["x"] = xyz[:, 0]
        vertex["y"] = xyz[:, 1]
        vertex["z"] = xyz[:, 2]
        vertex["red"]   = rgb[:, 0]
        vertex["green"] = rgb[:, 1]
        vertex["blue"]  = rgb[:, 2]

        with path.open("wb") as f:
            f.write(header.encode("ascii"))
            f.write(vertex.tobytes())
