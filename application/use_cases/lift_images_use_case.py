from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np

from application.dto.lift_request_dto import LiftRequestDto
from application.dto.lift_result_dto import LiftResultDto
from application.ports.input.i_lift_images_input_port import ILiftImagesInputPort
from application.ports.output.i_geometry_model import IGeometryModel
from application.ports.output.i_result_exporter import IResultExporter
from domain.value_objects.rgb_frame import RgbFrame

_logger = logging.getLogger(__name__)


class LiftImagesUseCase(ILiftImagesInputPort):
    def __init__(
        self,
        geometry_model: IGeometryModel,
        result_exporter: IResultExporter,
    ) -> None:
        self._model = geometry_model
        self._exporter = result_exporter
        self._last_result: LiftResultDto | None = None

    def lift(self, request: LiftRequestDto) -> Iterator[tuple[float, str]]:
        self._last_result = None

        yield 0.05, f"Loading {len(request.image_paths)} frames..."
        frames = self._load_frames(request.image_paths)
        _logger.info("Loaded %d frames.", len(frames))

        yield 0.15, f"Running VGGT reconstruction on {len(frames)} frames..."
        result = self._model.reconstruct(frames)
        _logger.info("Reconstruction complete. Points: %d", len(result.point_cloud.xyz))

        yield 0.85, "Exporting results..."
        request.output_dir.mkdir(parents=True, exist_ok=True)
        exported = self._exporter.export(result, request.output_dir)

        self._last_result = LiftResultDto(
            point_cloud_path=exported["point_cloud"],
            depth_map_paths=exported["depth_maps"],
            camera_pose_path=exported["camera_poses"],
            camera_intrinsics_path=exported["camera_intrinsics"],
        )
        _logger.info("Results written to %s", request.output_dir)
        yield 1.0, "Done."

    def get_result(self) -> LiftResultDto:
        if self._last_result is None:
            raise RuntimeError("No result available — call lift() first.")
        return self._last_result

    def _load_frames(self, paths: list[Path]) -> list[RgbFrame]:
        frames: list[RgbFrame] = []
        for i, path in enumerate(paths):
            bgr = cv2.imread(str(path))
            if bgr is None:
                raise FileNotFoundError(f"Cannot read image: {path}")
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            frames.append(RgbFrame(index=i, data=rgb))
        return frames
