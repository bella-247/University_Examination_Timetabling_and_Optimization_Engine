from dataclasses import dataclass
from math import isfinite
from random import Random

from scheduler.domain.policies import RoomSharingPolicy
from scheduler.domain.timetable import Timetable
from scheduler.optimization.acceptance import accept_delta
from scheduler.optimization.objective import ObjectiveConfig
from scheduler.optimization.optimizer import run_local_search
from scheduler.optimization.result import (
    OptimizationHistoryEntry,
    OptimizationResult,
    SimulatedAnnealingResult,
)
from scheduler.optimization.statistics import OptimizationStatistics
from scheduler.preparation.problem_builder import SchedulingProblem

__all__ = [
    "OptimizationHistoryEntry",
    "OptimizationResult",
    "OptimizationStatistics",
    "SAConfig",
    "SAResult",
    "SimulatedAnnealingConfig",
    "SimulatedAnnealingOptimizer",
    "SimulatedAnnealingResult",
    "optimize_with_simulated_annealing",
    "run_simulated_annealing",
    "simulated_annealing",
]


@dataclass(frozen=True)
class SimulatedAnnealingConfig:
    initial_temperature: float = 100.0
    minimum_temperature: float = 0.1
    cooling_rate: float = 0.95
    iterations_per_temperature: int = 500
    max_iterations: int = 50_000
    seed: int = 0

    def __post_init__(self) -> None:
        if (
            not isfinite(self.initial_temperature)
            or self.initial_temperature <= 0
        ):
            raise ValueError(
                "initial_temperature must be finite and greater than zero."
            )
        if not isfinite(self.minimum_temperature) or self.minimum_temperature <= 0:
            raise ValueError(
                "minimum_temperature must be finite and greater than zero."
            )
        if self.minimum_temperature > self.initial_temperature:
            raise ValueError(
                "minimum_temperature must not exceed initial_temperature."
            )
        if (
            not isfinite(self.cooling_rate)
            or self.cooling_rate <= 0
            or self.cooling_rate >= 1
        ):
            raise ValueError("cooling_rate must be between 0 and 1 exclusive.")
        if self.iterations_per_temperature <= 0:
            raise ValueError(
                "iterations_per_temperature must be greater than zero."
            )
        if self.max_iterations <= 0:
            raise ValueError("max_iterations must be greater than zero.")


class _SAPolicy:
    def __init__(self, config: SimulatedAnnealingConfig) -> None:
        self._config = config
        self._temperature = config.initial_temperature

    @property
    def algorithm_name(self) -> str:
        return "SIMULATED_ANNEALING"

    def initialize(self, initial_cost: float) -> None:
        self._temperature = self._config.initial_temperature

    def current_parameter(self) -> float:
        return self._temperature

    def should_stop(self, iteration: int) -> bool:
        return self._temperature <= self._config.minimum_temperature

    def accept(
        self,
        delta: float,
        current_cost: float,
        candidate_cost: float,
        rng: Random,
    ) -> bool:
        return accept_delta(delta, self._temperature, rng)

    def after_iteration(self, iteration: int) -> None:
        if iteration % self._config.iterations_per_temperature == 0:
            self._temperature *= self._config.cooling_rate

    def termination_reason(self, iteration: int) -> str:
        if iteration >= self._config.max_iterations:
            return "MAX_ITERATIONS_REACHED"
        return "MINIMUM_TEMPERATURE_REACHED"


class SimulatedAnnealingOptimizer:
    def __init__(
        self,
        problem: SchedulingProblem,
        initial_timetable: Timetable | None = None,
        config: SimulatedAnnealingConfig | None = None,
        sharing_policy: RoomSharingPolicy | None = None,
        objective_config: ObjectiveConfig | None = None,
        min_break_minutes: int = 120,
    ) -> None:
        self.problem = problem
        self.initial_timetable = initial_timetable
        self.config = config or SimulatedAnnealingConfig()
        self.sharing_policy = sharing_policy
        self.objective_config = objective_config or ObjectiveConfig()
        self.min_break_minutes = min_break_minutes

    def optimize(
        self,
        initial_timetable: Timetable | None = None,
    ) -> SimulatedAnnealingResult:
        timetable = initial_timetable or self.initial_timetable
        if timetable is None:
            raise ValueError("An initial feasible timetable is required.")
        return run_local_search(
            self.problem,
            timetable,
            _SAPolicy(self.config),
            max_iterations=self.config.max_iterations,
            seed=self.config.seed,
            sharing_policy=self.sharing_policy,
            objective_config=self.objective_config,
            min_break_minutes=self.min_break_minutes,
        )

    solve = optimize


def run_simulated_annealing(
    problem: SchedulingProblem,
    initial_timetable: Timetable,
    config: SimulatedAnnealingConfig | None = None,
    sharing_policy: RoomSharingPolicy | None = None,
    objective_config: ObjectiveConfig | None = None,
    min_break_minutes: int = 120,
) -> SimulatedAnnealingResult:
    return SimulatedAnnealingOptimizer(
        problem,
        initial_timetable=initial_timetable,
        config=config,
        sharing_policy=sharing_policy,
        objective_config=objective_config,
        min_break_minutes=min_break_minutes,
    ).optimize()


simulated_annealing = run_simulated_annealing
optimize_with_simulated_annealing = run_simulated_annealing
SAConfig = SimulatedAnnealingConfig
SAResult = SimulatedAnnealingResult
