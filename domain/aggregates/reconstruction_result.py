from __future__ import annotations

from dataclasses import dataclass

from domain.value_objects.camera_intrinsics import CameraIntrinsics
from domain.value_objects.camera_pose import CameraPose
from domain.value_objects.depth_map import DepthMap
from domain.value_objects.point_cloud import PointCloud


@dataclass(frozen=True)
class ReconstructionResult:
    poses: list[CameraPose]
    intrinsics: list[CameraIntrinsics]
    depth_maps: list[DepthMap]
    point_cloud: PointCloud
