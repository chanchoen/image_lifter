from __future__ import annotations

import contextlib
import logging
from typing import Sequence

import numpy as np
import torch
from PIL import Image

from application.ports.output.i_geometry_model import IGeometryModel
from domain.aggregates.reconstruction_result import ReconstructionResult
from domain.value_objects.camera_intrinsics import CameraIntrinsics
from domain.value_objects.camera_pose import CameraPose
from domain.value_objects.depth_map import DepthMap
from domain.value_objects.point_cloud import PointCloud
from domain.value_objects.rgb_frame import RgbFrame

_logger = logging.getLogger(__name__)


def _resolve_device(device: str) -> str:
    if device != "auto":
        return device
    if torch.cuda.is_available():
        _logger.info("CUDA available — using GPU.")
        return "cuda"
    _logger.info("CUDA not available — falling back to CPU.")
    return "cpu"


class VggtAdapter(IGeometryModel):
    """Wraps the VGGT model (facebook/VGGT-1B).

    On CUDA: runs bfloat16 with autocast for speed.
    On CPU:  runs float32; suitable for small test sets on Mac.
    """

    def __init__(
        self,
        device: str = "auto",
        image_size: int = 518,
        conf_threshold: float = 0.1,
    ) -> None:
        self._device = _resolve_device(device)
        self._image_size = image_size
        self._conf_threshold = conf_threshold
        self._model: torch.nn.Module | None = None
        self._dtype: torch.dtype | None = None

    # ──────────────────────────────────────────────────────────
    # IGeometryModel
    # ──────────────────────────────────────────────────────────

    def reconstruct(self, frames: Sequence[RgbFrame]) -> ReconstructionResult:
        self._ensure_model_loaded()
        images = self._preprocess(frames)  # (S, 3, H, W) float32

        _logger.info(
            "Running VGGT on %d frames, device=%s, dtype=%s",
            len(frames), self._device, self._dtype,
        )

        ctx = (
            torch.autocast("cuda", dtype=self._dtype)
            if self._device == "cuda"
            else contextlib.nullcontext()
        )
        with torch.no_grad(), ctx:
            preds = self._model(images[None].to(self._device))  # add batch dim

        return self._build_result(frames, images, preds)

    # ──────────────────────────────────────────────────────────
    # Private helpers
    # ──────────────────────────────────────────────────────────

    def _ensure_model_loaded(self) -> None:
        if self._model is not None:
            return
        _logger.info("Loading VGGT-1B from HuggingFace (first call only)...")
        from vggt.models.vggt import VGGT

        self._dtype = torch.bfloat16 if self._device == "cuda" else torch.float32
        self._model = VGGT.from_pretrained("facebook/VGGT-1B")
        self._model = self._model.to(self._device, dtype=self._dtype)
        self._model.eval()
        _logger.info("VGGT loaded on %s.", self._device)

    def _preprocess(self, frames: Sequence[RgbFrame]) -> torch.Tensor:
        """Resize frames and convert to (S, 3, H, W) float32 in [0, 1]."""
        tensors: list[np.ndarray] = []
        for frame in frames:
            img = Image.fromarray(frame.data).resize(
                (self._image_size, self._image_size), Image.LANCZOS
            )
            arr = np.asarray(img, dtype=np.float32) / 255.0  # (H, W, 3)
            tensors.append(arr)
        stacked = np.stack(tensors)                          # (S, H, W, 3)
        return torch.from_numpy(stacked).permute(0, 3, 1, 2)  # (S, 3, H, W)

    def _build_result(
        self,
        frames: Sequence[RgbFrame],
        images: torch.Tensor,
        preds: dict,
    ) -> ReconstructionResult:
        from vggt.utils.pose_enc import pose_encoding_to_extri_intri

        # Camera poses and intrinsics — shape (1, S, 4, 4) / (1, S, 3, 3)
        extrinsics_t, intrinsics_t = pose_encoding_to_extri_intri(preds["pose_enc"])
        extrinsics = extrinsics_t[0].cpu().float().numpy()  # (S, 4, 4)
        intrinsics = intrinsics_t[0].cpu().float().numpy()  # (S, 3, 3)

        poses = [
            CameraPose(frame_index=i, extrinsic=extrinsics[i].astype(np.float64))
            for i in range(len(frames))
        ]
        cam_intrinsics = [
            CameraIntrinsics(frame_index=i, matrix=intrinsics[i].astype(np.float64))
            for i in range(len(frames))
        ]

        # Depth maps — VGGT output shape (1, S, H, W) or (1, S, H, W, 1)
        depth_raw = preds["depth"][0].cpu().float().numpy()  # (S, H, W[, 1])
        if depth_raw.ndim == 4:
            depth_raw = depth_raw[..., 0]  # (S, H, W)

        conf_raw = preds["world_points_conf"][0].cpu().float().numpy()  # (S, H, W)

        depth_maps = [
            DepthMap(
                frame_index=i,
                data=depth_raw[i],
                confidence=conf_raw[i],
            )
            for i in range(len(frames))
        ]

        # Point cloud — world_points (1, S, H, W, 3)
        world_pts = preds["world_points"][0].cpu().float().numpy()  # (S, H, W, 3)
        colors = images.permute(0, 2, 3, 1).cpu().float().numpy()  # (S, H, W, 3)

        S, H, W, _ = world_pts.shape
        xyz = world_pts.reshape(-1, 3)
        rgb = (colors.reshape(-1, 3) * 255).clip(0, 255).astype(np.uint8)
        conf_flat = conf_raw.reshape(-1)

        mask = conf_flat >= self._conf_threshold
        point_cloud = PointCloud(
            xyz=xyz[mask],
            rgb=rgb[mask],
            confidence=conf_flat[mask],
        )

        return ReconstructionResult(
            poses=poses,
            intrinsics=cam_intrinsics,
            depth_maps=depth_maps,
            point_cloud=point_cloud,
        )
