from dataclasses import dataclass

from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.timetable import Timetable


@dataclass(frozen=True)
class SearchStatistics:
    algorithm: str
    allocation_calls: int = 0
    candidate_evaluations: int = 0
    search_nodes: int = 0
    backtracks: int = 0
    elapsed_seconds: float = 0.0


@dataclass(frozen=True)
class AlgorithmResult:
    status: SchedulingStatus
    timetable: Timetable
    reason: str = ""
    reason_code: str = ""
    statistics: SearchStatistics | None = None
    expected_exam_ids: tuple[str, ...] = ()

    @property
    def message(self) -> str:
        return self.reason

    @property
    def ok(self) -> bool:
        return self.status is SchedulingStatus.SCHEDULED

    @property
    def scheduled_exam_count(self) -> int:
        return len(self.timetable.assignments)

    @property
    def unscheduled_exam_ids(self) -> tuple[str, ...]:
        return tuple(
            sorted(
                set(self.expected_exam_ids) - set(self.timetable.assignments)
            )
        )
