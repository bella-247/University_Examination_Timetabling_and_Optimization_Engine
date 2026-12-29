from dataclasses import dataclass

from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.timetable import Timetable
from scheduler.optimization.objective import ObjectiveResult
from scheduler.optimization.statistics import OptimizationStatistics
from scheduler.validation.schedule_validator import ValidationReport


@dataclass(frozen=True)
class OptimizationHistoryEntry:
    iteration: int
    current_cost: float
    best_cost: float
    temperature: float
    accepted: bool
    rejected_infeasible: bool
    event: str
    move_type: str | None = None
    candidate_cost: float | None = None
    delta: float | None = None
    accepted_moves: int = 0
    rejected_infeasible_candidates: int = 0
    reason: str = ""


@dataclass(frozen=True)
class OptimizationResult:
    status: SchedulingStatus
    initial_timetable: Timetable
    timetable: Timetable
    current_timetable: Timetable
    initial_objective: ObjectiveResult
    best_objective: ObjectiveResult
    current_objective: ObjectiveResult
    history: tuple[OptimizationHistoryEntry, ...] = ()
    statistics: OptimizationStatistics = OptimizationStatistics()
    reason: str = ""
    reason_code: str = ""
    termination_reason: str = ""
    validation_report: ValidationReport | None = None

    @property
    def ok(self) -> bool:
        return self.status is SchedulingStatus.SCHEDULED

    @property
    def initial_cost(self) -> float:
        return self.initial_objective.total

    @property
    def best_cost(self) -> float:
        return self.best_objective.total

    @property
    def final_cost(self) -> float:
        return self.current_objective.total

    @property
    def current_cost(self) -> float:
        return self.current_objective.total

    @property
    def improved(self) -> bool:
        return self.best_objective.total < self.initial_objective.total

    @property
    def best_timetable(self) -> Timetable:
        return self.timetable

    @property
    def final_timetable(self) -> Timetable:
        return self.current_timetable

    @property
    def optimized_timetable(self) -> Timetable:
        return self.timetable

    @property
    def iterations(self) -> int:
        return self.statistics.iterations

    @property
    def accepted_moves(self) -> int:
        return self.statistics.accepted_moves

    @property
    def rejected_infeasible_candidates(self) -> int:
        return self.statistics.rejected_infeasible_candidates


SimulatedAnnealingResult = OptimizationResult

