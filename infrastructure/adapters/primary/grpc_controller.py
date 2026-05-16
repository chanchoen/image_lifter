from __future__ import annotations

import logging
from concurrent import futures
from pathlib import Path

import grpc

from application.dto.lift_request_dto import LiftRequestDto
from application.ports.input.i_lift_images_input_port import ILiftImagesInputPort
from infrastructure.grpc import image_lifter_pb2, image_lifter_pb2_grpc

_logger = logging.getLogger(__name__)


class _ImageLifterServicer(image_lifter_pb2_grpc.ImageLifterServiceServicer):
    def __init__(self, lift_use_case: ILiftImagesInputPort) -> None:
        self._lift = lift_use_case

    def LiftImages(self, request, context):
        lift_request = LiftRequestDto(
            image_paths=[Path(p) for p in request.image_paths],
            output_dir=Path(request.output_dir),
            image_size=request.image_size or 518,
            conf_threshold=request.conf_threshold or 0.1,
        )
        try:
            for progress, message in self._lift.lift(lift_request):
                yield image_lifter_pb2.LiftProgress(
                    progress=image_lifter_pb2.ProgressUpdate(
                        progress=progress,
                        message=message,
                    )
                )
            result = self._lift.get_result()
            yield image_lifter_pb2.LiftProgress(
                result=image_lifter_pb2.LiftResult(
                    point_cloud_path=str(result.point_cloud_path),
                    depth_map_paths=[str(p) for p in result.depth_map_paths],
                    camera_poses_path=str(result.camera_pose_path),
                    camera_intrinsics_path=str(result.camera_intrinsics_path),
                )
            )
        except Exception as exc:
            _logger.exception("LiftImages failed.")
            yield image_lifter_pb2.LiftProgress(
                error=image_lifter_pb2.ErrorInfo(
                    code="RECONSTRUCTION_FAILED",
                    message=str(exc),
                )
            )


class GrpcController:
    def __init__(
        self,
        lift_use_case: ILiftImagesInputPort,
        port: int,
        max_workers: int,
    ) -> None:
        self._port = port
        self._server = grpc.server(futures.ThreadPoolExecutor(max_workers=max_workers))
        image_lifter_pb2_grpc.add_ImageLifterServiceServicer_to_server(
            _ImageLifterServicer(lift_use_case), self._server
        )
        self._server.add_insecure_port(f"[::]:{port}")

    def start(self) -> None:
        self._server.start()
        _logger.info("gRPC server listening on port %d.", self._port)

    def stop(self, grace_seconds: float = 5.0) -> None:
        self._server.stop(grace_seconds)
        _logger.info("gRPC server stopped.")
