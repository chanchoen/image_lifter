from __future__ import annotations

import dataclasses
import os


@dataclasses.dataclass(frozen=True)
class GrpcConfig:
    host: str
    port: int
    max_workers: int


@dataclasses.dataclass(frozen=True)
class ModelConfig:
    device: str         # "auto" | "cuda" | "cpu"
    image_size: int
    conf_threshold: float


@dataclasses.dataclass(frozen=True)
class AppConfig:
    grpc: GrpcConfig
    model: ModelConfig
    log_level: str

    @classmethod
    def from_env(cls) -> AppConfig:
        return cls(
            grpc=GrpcConfig(
                host=os.getenv("GRPC_HOST", "0.0.0.0"),
                port=int(os.getenv("GRPC_PORT", "50052")),
                max_workers=int(os.getenv("GRPC_MAX_WORKERS", "4")),
            ),
            model=ModelConfig(
                device=os.getenv("MODEL_DEVICE", "auto"),
                image_size=int(os.getenv("IMAGE_SIZE", "518")),
                conf_threshold=float(os.getenv("CONF_THRESHOLD", "0.1")),
            ),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )
