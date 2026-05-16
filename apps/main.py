"""main.py — image-lifter gRPC server entry point.

Usage:
    python -m apps.main

Environment variables:
    GRPC_PORT       — gRPC port (default 50052)
    GRPC_MAX_WORKERS — thread pool size (default 4)
    MODEL_DEVICE    — "auto" | "cuda" | "cpu" (default "auto")
    IMAGE_SIZE      — resize target in pixels (default 518)
    CONF_THRESHOLD  — point confidence cutoff 0–1 (default 0.1)
    LOG_LEVEL       — logging level (default INFO)
"""

from __future__ import annotations

import logging
import signal
import sys
import time
from types import FrameType
from typing import Optional

from apps.config import AppConfig
from apps.di_container import DiContainer


def _configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)-8s] %(name)s:%(lineno)d — %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
        stream=sys.stdout,
    )


def main() -> None:
    config = AppConfig.from_env()
    _configure_logging(config.log_level)
    logger = logging.getLogger(__name__)

    logger.info("Starting image-lifter gRPC server...")
    logger.info(
        "  device=%-6s  image_size=%d  conf_threshold=%.2f",
        config.model.device,
        config.model.image_size,
        config.model.conf_threshold,
    )
    logger.info("  gRPC → %s:%d", config.grpc.host, config.grpc.port)

    container = DiContainer(config)

    try:
        controller = container.grpc_controller
    except Exception:
        logger.exception("Failed to initialize gRPC controller.")
        sys.exit(1)

    controller.start()

    _shutdown = False

    def _signal_handler(sig: int, frame: Optional[FrameType]) -> None:
        nonlocal _shutdown
        logger.info("Signal %s — initiating graceful shutdown.", signal.Signals(sig).name)
        _shutdown = True

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, _signal_handler)

    logger.info("image-lifter ready. Waiting for requests...")
    try:
        while not _shutdown:
            time.sleep(1)
    finally:
        logger.info("Stopping gRPC server (grace=5s)...")
        controller.stop(grace_seconds=5.0)
        logger.info("Shutdown complete.")


if __name__ == "__main__":
    main()
