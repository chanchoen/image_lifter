"""DiContainer — composition root for image-lifter.

Instantiation order (respects dependency graph):
    Infrastructure secondary adapters (leaf nodes)
        → Application use cases
            → Infrastructure primary adapter (gRPC controller)

Each property is a lazy singleton via functools.cached_property.
"""

from __future__ import annotations

import functools
import logging

from apps.config import AppConfig

_logger = logging.getLogger(__name__)


class DiContainer:
    def __init__(self, config: AppConfig) -> None:
        self._config = config

    # ──────────────────────────────────────────────────────────
    # Infrastructure — Secondary Adapters
    # ──────────────────────────────────────────────────────────

    @functools.cached_property
    def vggt_adapter(self):
        from infrastructure.adapters.secondary.vggt_adapter import VggtAdapter
        _logger.debug(
            "Creating VggtAdapter (device=%s, image_size=%d).",
            self._config.model.device,
            self._config.model.image_size,
        )
        return VggtAdapter(
            device=self._config.model.device,
            image_size=self._config.model.image_size,
            conf_threshold=self._config.model.conf_threshold,
        )

    @functools.cached_property
    def ply_exporter(self):
        from infrastructure.adapters.secondary.ply_exporter import PlyExporter
        _logger.debug("Creating PlyExporter.")
        return PlyExporter()

    # ──────────────────────────────────────────────────────────
    # Application — Use Cases
    # ──────────────────────────────────────────────────────────

    @functools.cached_property
    def lift_use_case(self):
        from application.use_cases.lift_images_use_case import LiftImagesUseCase
        _logger.debug("Creating LiftImagesUseCase.")
        return LiftImagesUseCase(
            geometry_model=self.vggt_adapter,
            result_exporter=self.ply_exporter,
        )

    # ──────────────────────────────────────────────────────────
    # Infrastructure — Primary Adapter
    # ──────────────────────────────────────────────────────────

    @functools.cached_property
    def grpc_controller(self):
        from infrastructure.adapters.primary.grpc_controller import GrpcController
        _logger.debug("Creating GrpcController (port=%d).", self._config.grpc.port)
        return GrpcController(
            lift_use_case=self.lift_use_case,
            port=self._config.grpc.port,
            max_workers=self._config.grpc.max_workers,
        )
