from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from domain.aggregates.reconstruction_result import ReconstructionResult
from domain.value_objects.rgb_frame import RgbFrame


class IGeometryModel(ABC):
    @abstractmethod
    def reconstruct(self, frames: Sequence[RgbFrame]) -> ReconstructionResult:
        """Run geometry inference on a sequence of RGB frames."""
