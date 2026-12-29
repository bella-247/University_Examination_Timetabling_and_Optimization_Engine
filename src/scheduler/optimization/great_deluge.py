from dataclasses import dataclass
from math import isfinite
from random import Random

from scheduler.domain.policies import RoomSharingPolicy
from scheduler.domain.timetable import Timetable
from scheduler.optimization.objective import ObjectiveConfig
from scheduler.optimization.optimizer import run_local_search
from scheduler.optimization.result import OptimizationResult
from scheduler.preparation.problem_builder import SchedulingProblem


@dataclass(frozen=True)
class GreatDelugeConfig:
    """Configuration for the Great Deluge (Dueck, 1993) metaheuristic."""

    max_iterations: int = 50_000
    initial_level_offset: float = 0.05
    decay_rate: float | None = None
    target_cost: float = 0.0
    seed: int = 0

    def __post_init__(self) -> None:
        if self.max_iterations <= 0:
            raise ValueError("max_iterations must be greater than zero.")
        if (
            not isfinite(self.initial_level_offset)
            or self.initial_level_offset < 0
        ):
            raise ValueError(
                "initial_level_offset must be finite and non-negative."
            )
        if self.decay_rate is not None and (
            not isfinite(self.decay_rate) or self.decay_rate <= 0
        ):
            raise ValueError(
                "decay_rate must be finite and greater than zero."
            )
        if not isfinite(self.target_cost) or self.target_cost < 0:
            raise ValueError("target_cost must be finite and non-negative.")


class _GreatDelugePolicy:
    def __init__(self, config: GreatDelugeConfig) -> None:
        self._config = config
        self._level = 0.0
        self._decay = 0.0

    @property
    def algorithm_name(self) -> str:
        return "GREAT_DELUGE"

    def initialize(self, initial_cost: float) -> None:
        self._level = max(
            initial_cost * (1.0 + self._config.initial_level_offset),
            self._config.target_cost,
        )
        if self._config.decay_rate is not None:
            self._decay = self._config.decay_rate
        else:
            span = max(0.0, self._level - self._config.target_cost)
            self._decay = (
                span / self._config.max_iterations
                if self._config.max_iterations > 0
                else 0.0
            )

    def current_parameter(self) -> float:
        return self._level

    def should_stop(self, iteration: int) -> bool:
        return False

    def accept(
        self,
        delta: float,
        current_cost: float,
        candidate_cost: float,
        rng: Random,
    ) -> bool:
        return candidate_cost <= current_cost or candidate_cost <= self._level

    def after_iteration(self, iteration: int) -> None:
        self._level = max(self._config.target_cost, self._level - self._decay)

    def termination_reason(self, iteration: int) -> str:
        return "MAX_ITERATIONS_REACHED"


class GreatDelugeOptimizer:
    def __init__(
        self,
        problem: SchedulingProblem,
        initial_timetable: Timetable | None = None,
        config: GreatDelugeConfig | None = None,
        sharing_policy: RoomSharingPolicy | None = None,
        objective_config: ObjectiveConfig | None = None,
        min_break_minutes: int = 120,
    ) -> None:
        self.problem = problem
        self.initial_timetable = initial_timetable
        self.config = config or GreatDelugeConfig()
        self.sharing_policy = sharing_policy
        self.objective_config = objective_config or ObjectiveConfig()
        self.min_break_minutes = min_break_minutes

    def optimize(
        self,
        initial_timetable: Timetable | None = None,
    ) -> OptimizationResult:
        timetable = initial_timetable or self.initial_timetable
        if timetable is None:
            raise ValueError("An initial feasible timetable is required.")
        return run_local_search(
            self.problem,
            timetable,
            _GreatDelugePolicy(self.config),
            max_iterations=self.config.max_iterations,
            seed=self.config.seed,
            sharing_policy=self.sharing_policy,
            objective_config=self.objective_config,
            min_break_minutes=self.min_break_minutes,
        )

    solve = optimize


def run_great_deluge(
    problem: SchedulingProblem,
    initial_timetable: Timetable,
    config: GreatDelugeConfig | None = None,
    sharing_policy: RoomSharingPolicy | None = None,
    objective_config: ObjectiveConfig | None = None,
    min_break_minutes: int = 120,
) -> OptimizationResult:
    return GreatDelugeOptimizer(
        problem,
        initial_timetable=initial_timetable,
        config=config,
        sharing_policy=sharing_policy,
        objective_config=objective_config,
        min_break_minutes=min_break_minutes,
    ).optimize()


GDConfig = GreatDelugeConfig

