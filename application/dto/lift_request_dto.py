from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class LiftRequestDto:
    image_paths: list[Path]
    output_dir: Path
    image_size: int = 518
    conf_threshold: float = 0.1
