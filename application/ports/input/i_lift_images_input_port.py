from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterator

from application.dto.lift_request_dto import LiftRequestDto
from application.dto.lift_result_dto import LiftResultDto


class ILiftImagesInputPort(ABC):
    @abstractmethod
    def lift(self, request: LiftRequestDto) -> Iterator[tuple[float, str]]:
        """Yield (progress 0–1, status message) until reconstruction is complete.

        Call get_result() after the iterator is exhausted.
        """

    @abstractmethod
    def get_result(self) -> LiftResultDto:
        """Return the last reconstruction result. Raises RuntimeError if not ready."""
