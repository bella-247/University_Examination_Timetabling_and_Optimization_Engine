from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

from scheduler.domain.policies import (
    AllowAllRoomSharingPolicy,
    AllowedPairsRoomSharingPolicy,
    DenyAllRoomSharingPolicy,
    EnrollmentPolicy,
    RoomSharingPolicy,
    UnconfiguredRoomSharingPolicy,
)
from scheduler.optimization.objective import ObjectiveConfig, ObjectiveWeights
from scheduler.optimization.simulated_annealing import SimulatedAnnealingConfig
from scheduler.preparation.problem_builder import (
    SchedulingProblem,
    build_scheduling_problem,
)


class RoomSharingPolicyMode(str, Enum):
    UNCONFIGURED = "UNCONFIGURED"
    DENY_ALL = "DENY_ALL"
    ALLOW_ALL = "ALLOW_ALL"
    ALLOWED_PAIRS = "ALLOWED_PAIRS"


@dataclass(frozen=True)
class RoomSharingPolicyConfiguration:
    mode: RoomSharingPolicyMode = RoomSharingPolicyMode.UNCONFIGURED
    allowed_pairs: tuple[tuple[str, str], ...] = ()
    verification_status: str = "UNCONFIGURED"
    university_approval_required: bool = True

    def __post_init__(self) -> None:
        normalized_pairs = tuple(
            sorted(
                {
                    (first, second) if first <= second else (second, first)
                    for first, second in self.allowed_pairs
                    if first and second and first != second
                }
            )
        )
        if self.mode is RoomSharingPolicyMode.ALLOWED_PAIRS and not normalized_pairs:
            raise ValueError(
                "ALLOWED_PAIRS policy mode requires at least one distinct exam pair."
            )
        object.__setattr__(self, "allowed_pairs", normalized_pairs)

    @property
    def policy_name(self) -> str:
        return self.build_policy().name

    def build_policy(self) -> RoomSharingPolicy:
        if self.mode is RoomSharingPolicyMode.UNCONFIGURED:
            return UnconfiguredRoomSharingPolicy()
        if self.mode is RoomSharingPolicyMode.DENY_ALL:
            return DenyAllRoomSharingPolicy()
        if self.mode is RoomSharingPolicyMode.ALLOW_ALL:
            return AllowAllRoomSharingPolicy()
        return AllowedPairsRoomSharingPolicy(
            allowed_pairs=frozenset(self.allowed_pairs)
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode.value,
            "policy_name": self.policy_name,
            "allowed_pairs": [list(pair) for pair in self.allowed_pairs],
            "verification_status": self.verification_status,
            "university_approval_required": self.university_approval_required,
        }


@dataclass(frozen=True)
class EngineConfiguration:
    capacity_factor: float = 0.5
    min_break_minutes: int = 120
    algorithm: str = "DSATUR"
    dsatur_max_search_nodes: int = 10_000
    enable_simulated_annealing: bool = False
    sa_config: SimulatedAnnealingConfig = field(
        default_factory=SimulatedAnnealingConfig
    )
    objective_config: ObjectiveConfig = field(default_factory=ObjectiveConfig)
    room_sharing: RoomSharingPolicyConfiguration = field(
        default_factory=RoomSharingPolicyConfiguration
    )
    enrollment_policy: EnrollmentPolicy = field(
        default_factory=EnrollmentPolicy
    )

    def __post_init__(self) -> None:
        if self.capacity_factor <= 0 or self.capacity_factor > 1:
            raise ValueError(
                "capacity_factor must be greater than 0 and at most 1."
            )
        if self.min_break_minutes < 0:
            raise ValueError("min_break_minutes must be non-negative.")
        if self.algorithm not in {"FIRST_FIT", "DSATUR"}:
            raise ValueError("algorithm must be 'FIRST_FIT' or 'DSATUR'.")
        if self.dsatur_max_search_nodes <= 0:
            raise ValueError(
                "dsatur_max_search_nodes must be greater than zero."
            )

    def build_problem(self, dataset) -> SchedulingProblem:
        return build_scheduling_problem(
            dataset,
            capacity_factor=self.capacity_factor,
            enrollment_policy=self.enrollment_policy,
        )

    def build_sharing_policy(self) -> RoomSharingPolicy:
        return self.room_sharing.build_policy()

    def to_dict(self) -> dict[str, Any]:
        config = self.sa_config
        objective = self.objective_config
        weights = objective.weights
        return {
            "capacity_factor": self.capacity_factor,
            "min_break_minutes": self.min_break_minutes,
            "algorithm": self.algorithm,
            "dsatur_max_search_nodes": self.dsatur_max_search_nodes,
            "enable_simulated_annealing": self.enable_simulated_annealing,
            "simulated_annealing": {
                "initial_temperature": config.initial_temperature,
                "minimum_temperature": config.minimum_temperature,
                "cooling_rate": config.cooling_rate,
                "iterations_per_temperature": config.iterations_per_temperature,
                "max_iterations": config.max_iterations,
                "seed": config.seed,
            },
            "objective": {
                "weights": {
                    "fairness": weights.fairness,
                    "utilization": weights.utilization,
                    "fragmentation": weights.fragmentation,
                    "convenience": weights.convenience,
                    "compactness": weights.compactness,
                },
                "fairness_round_unit": objective.fairness_round_unit,
                "max_exams_per_student_per_day": objective.max_exams_per_student_per_day,
                "same_day_gap_threshold_minutes": objective.same_day_gap_threshold_minutes,
                "convenience_load_weight": objective.convenience_load_weight,
                "convenience_gap_weight": objective.convenience_gap_weight,
                "compactness_day_weight": objective.compactness_day_weight,
                "compactness_span_weight": objective.compactness_span_weight,
            },
            "room_sharing": self.room_sharing.to_dict(),
            "enrollment_policy": {
                "mode": "REJECT_CROSS_COHORT",
                "status": self.enrollment_policy.status,
            },
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "EngineConfiguration":
        sa_data = data.get("simulated_annealing", {})
        objective_data = data.get("objective", {})
        weights_data = objective_data.get("weights", {})
        default_weights = ObjectiveWeights()
        weights = ObjectiveWeights(
            fairness=weights_data.get("fairness", default_weights.fairness),
            utilization=weights_data.get("utilization", default_weights.utilization),
            fragmentation=weights_data.get(
                "fragmentation", default_weights.fragmentation
            ),
            convenience=weights_data.get("convenience", default_weights.convenience),
            compactness=weights_data.get("compactness", default_weights.compactness),
        )
        default_objective = ObjectiveConfig()
        objective_config = ObjectiveConfig(
            weights=weights,
            fairness_round_unit=objective_data.get(
                "fairness_round_unit", default_objective.fairness_round_unit
            ),
            max_exams_per_student_per_day=objective_data.get(
                "max_exams_per_student_per_day",
                default_objective.max_exams_per_student_per_day,
            ),
            same_day_gap_threshold_minutes=objective_data.get(
                "same_day_gap_threshold_minutes",
                default_objective.same_day_gap_threshold_minutes,
            ),
            convenience_load_weight=objective_data.get(
                "convenience_load_weight",
                default_objective.convenience_load_weight,
            ),
            convenience_gap_weight=objective_data.get(
                "convenience_gap_weight",
                default_objective.convenience_gap_weight,
            ),
            compactness_day_weight=objective_data.get(
                "compactness_day_weight",
                default_objective.compactness_day_weight,
            ),
            compactness_span_weight=objective_data.get(
                "compactness_span_weight",
                default_objective.compactness_span_weight,
            ),
        )
        default_sa = SimulatedAnnealingConfig()
        sa_config = SimulatedAnnealingConfig(
            initial_temperature=sa_data.get(
                "initial_temperature", default_sa.initial_temperature
            ),
            minimum_temperature=sa_data.get(
                "minimum_temperature", default_sa.minimum_temperature
            ),
            cooling_rate=sa_data.get("cooling_rate", default_sa.cooling_rate),
            iterations_per_temperature=sa_data.get(
                "iterations_per_temperature",
                default_sa.iterations_per_temperature,
            ),
            max_iterations=sa_data.get(
                "max_iterations", default_sa.max_iterations
            ),
            seed=sa_data.get("seed", default_sa.seed),
        )
        sharing_data = data.get("room_sharing", {})
        mode_value = sharing_data.get(
            "mode", RoomSharingPolicyMode.UNCONFIGURED.value
        )
        sharing_config = RoomSharingPolicyConfiguration(
            mode=RoomSharingPolicyMode(mode_value),
            allowed_pairs=tuple(
                tuple(pair[:2])
                for pair in sharing_data.get("allowed_pairs", ())
            ),
            verification_status=sharing_data.get(
                "verification_status", "UNCONFIGURED"
            ),
            university_approval_required=sharing_data.get(
                "university_approval_required", True
            ),
        )
        enrollment_policy = EnrollmentPolicy()
        return cls(
            capacity_factor=data.get("capacity_factor", 0.5),
            min_break_minutes=data.get("min_break_minutes", 120),
            algorithm=data.get("algorithm", "DSATUR"),
            dsatur_max_search_nodes=data.get(
                "dsatur_max_search_nodes", 10_000
            ),
            enable_simulated_annealing=data.get(
                "enable_simulated_annealing", False
            ),
            sa_config=sa_config,
            objective_config=objective_config,
            room_sharing=sharing_config,
            enrollment_policy=enrollment_policy,
        )
