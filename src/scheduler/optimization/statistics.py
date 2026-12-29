from dataclasses import dataclass


@dataclass(frozen=True)
class OptimizationStatistics:
    algorithm: str = "SIMULATED_ANNEALING"
    iterations: int = 0
    accepted_moves: int = 0
    rejected_cost_moves: int = 0
    rejected_infeasible_candidates: int = 0
    allocation_calls: int = 0
    move_counts: tuple[tuple[str, int], ...] = ()
    elapsed_seconds: float = 0.0

