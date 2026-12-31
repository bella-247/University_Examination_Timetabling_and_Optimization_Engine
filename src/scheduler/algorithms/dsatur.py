from enum import Enum
from time import perf_counter

from scheduler.algorithms.base import AlgorithmResult, SearchStatistics
from scheduler.allocation.room_allocator import RoomAllocator
from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.policies import RoomSharingPolicy
from scheduler.domain.timetable import Timetable
from scheduler.graph.conflict_graph import build_conflict_graph
from scheduler.optimization.objective import ObjectiveConfig
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.scheduling.candidate_generator import CandidateGenerator
from scheduler.scheduling.schedule_state import ScheduleState


class _SearchOutcome(str, Enum):
    SCHEDULED = "SCHEDULED"
    DEAD_END = "DEAD_END"
    SEARCH_LIMIT_REACHED = "SEARCH_LIMIT_REACHED"
    POLICY_UNVERIFIED = "POLICY_UNVERIFIED"


class DSaturScheduler:
    def __init__(
        self,
        problem: SchedulingProblem,
        sharing_policy: RoomSharingPolicy | None = None,
        max_search_nodes: int = 10_000,
        min_break_minutes: int = 120,
        objective_config: ObjectiveConfig | None = None,
        max_room_alternatives: int = 8,
    ) -> None:
        if max_search_nodes <= 0:
            raise ValueError("max_search_nodes must be greater than zero.")
        if min_break_minutes < 0:
            raise ValueError("min_break_minutes must be non-negative.")
        if max_room_alternatives <= 0:
            raise ValueError("max_room_alternatives must be greater than zero.")
        self.problem = problem
        self.sharing_policy = sharing_policy
        self.max_search_nodes = max_search_nodes
        self.min_break_minutes = min_break_minutes
        self.objective_config = objective_config or ObjectiveConfig()
        self.max_room_alternatives = max_room_alternatives
        self._graph = problem.conflict_graph or build_conflict_graph(
            problem.dataset,
            problem.enrollment_index,
        )

    def _select_unassigned(self, state: ScheduleState) -> str:
        best_exam_id = ""
        best_key: tuple[int, int, str] | None = None
        for examination in self.problem.dataset.examinations:
            exam_id = examination.id
            if exam_id in state.assignments:
                continue
            neighbor_slots = {
                state.assignments[neighbor_id]
                for neighbor_id in self._graph.neighbors(exam_id)
                if neighbor_id in state.assignments
            }
            key = (
                -len(neighbor_slots),
                -self._graph.degree(exam_id),
                exam_id,
            )
            if best_key is None or key < best_key:
                best_key = key
                best_exam_id = exam_id
        return best_exam_id

    def _backtrack(
        self,
        stack: list[list[object]],
        state: ScheduleState,
    ) -> bool:
        """Undo parent assignment after a dead end. Return False if stack is empty."""
        if not stack:
            return False
        parent_exam_id = str(stack[-1][0])
        if parent_exam_id in state.assignments:
            state.undo_assignment(parent_exam_id)
        return True

    def _build_failure_result(
        self,
        *,
        limit_reached: bool,
        allocation_truncated_seen: bool,
        policy_unverified_seen: bool,
        policy_reason: str,
        statistics: SearchStatistics,
        expected_exam_ids: tuple[str, ...],
    ) -> AlgorithmResult:
        if limit_reached or allocation_truncated_seen:
            status = SchedulingStatus.SEARCH_LIMIT_REACHED
            reason_code = "SEARCH_LIMIT_REACHED"
            reason = (
                f"DSatur reached the search-node limit of "
                f"{self.max_search_nodes} before proving feasibility or "
                "infeasibility."
                if limit_reached
                else (
                    "DSatur reached the per-slot room-allocation alternative "
                    f"limit ({self.max_room_alternatives}) before proving "
                    "infeasibility."
                )
            )
        elif policy_unverified_seen:
            status = SchedulingStatus.POLICY_UNVERIFIED
            reason_code = "POLICY_UNVERIFIED"
            reason = (
                "DSatur search was blocked by missing or unverifiable "
                f"room-sharing policy configuration: {policy_reason}"
            )
        else:
            status = SchedulingStatus.INFEASIBLE
            reason_code = "INFEASIBLE"
            reason = (
                "DSatur exhausted its complete defined candidate search space "
                "without finding a feasible timetable or encountering a search "
                "limit or missing-policy block."
            )
        return AlgorithmResult(
            status=status,
            timetable=Timetable(status=status),
            reason=reason,
            reason_code=reason_code,
            statistics=statistics,
            expected_exam_ids=expected_exam_ids,
        )

    def _build_scheduled_result(
        self,
        state: ScheduleState,
        checker: FeasibilityChecker,
        statistics: SearchStatistics,
        expected_exam_ids: tuple[str, ...],
    ) -> AlgorithmResult:
        violations = checker.check_schedule(
            state.assignments,
            state.allocations,
        )
        if violations:
            status = SchedulingStatus.ERROR
            reason = (
                "DSatur produced a complete assignment but internal "
                f"feasibility checking found {len(violations)} violation(s): "
                f"{violations[0].message}"
            )
            reason_code = "INTERNAL_FEASIBILITY_FAILURE"
        else:
            status = SchedulingStatus.SCHEDULED
            reason = ""
            reason_code = ""
        return AlgorithmResult(
            status=status,
            timetable=state.to_timetable(status=status),
            reason=reason,
            reason_code=reason_code,
            statistics=statistics,
            expected_exam_ids=expected_exam_ids,
        )

    def solve(self) -> AlgorithmResult:
        started = perf_counter()
        expected_exam_ids = tuple(
            sorted(exam.id for exam in self.problem.dataset.examinations)
        )
        state = ScheduleState(self.problem, self.sharing_policy)
        checker = FeasibilityChecker(
            self.problem,
            self.sharing_policy,
            self.min_break_minutes,
        )
        allocator = RoomAllocator(
            self.problem,
            self.sharing_policy,
            min_break_minutes=self.min_break_minutes,
        )
        generator = CandidateGenerator(
            self.problem,
            checker,
            allocator,
            objective_config=self.objective_config,
            min_break_minutes=self.min_break_minutes,
        )
        search_nodes = 0
        backtracks = 0
        limit_reached = False
        allocation_truncated_seen = False
        policy_unverified_seen = False
        policy_reason = ""
        outcome = _SearchOutcome.DEAD_END

        # Explicit stack of [exam_id, candidates, next_candidate_index] frames
        # for iterative backtracking (avoids Python recursion-depth limits).
        stack: list[list[object]] = []
        need_expand = True

        while not state.is_complete():
            if need_expand:
                if search_nodes >= self.max_search_nodes:
                    limit_reached = True
                    outcome = _SearchOutcome.SEARCH_LIMIT_REACHED
                    break
                search_nodes += 1
                exam_id = self._select_unassigned(state)
                candidates = generator.generate_candidates(
                    exam_id,
                    state,
                    order_by_objective=True,
                    max_alternatives_per_slot=self.max_room_alternatives,
                )
                if generator.last_policy_unverified:
                    policy_unverified_seen = True
                    policy_reason = generator.last_policy_reason
                if generator.last_search_truncated:
                    allocation_truncated_seen = True
                if not candidates:
                    if not self._backtrack(stack, state):
                        outcome = (
                            _SearchOutcome.POLICY_UNVERIFIED
                            if policy_unverified_seen
                            else _SearchOutcome.DEAD_END
                        )
                        break
                    backtracks += 1
                    need_expand = False
                    continue
                stack.append([exam_id, candidates, 0])
                need_expand = False

            frame = stack[-1]
            exam_id = str(frame[0])
            candidates = frame[1]  # type: ignore[assignment]
            idx = int(frame[2])  # type: ignore[arg-type]

            if idx >= len(candidates):  # type: ignore[arg-type]
                stack.pop()
                if not self._backtrack(stack, state):
                    outcome = (
                        _SearchOutcome.POLICY_UNVERIFIED
                        if policy_unverified_seen
                        else _SearchOutcome.DEAD_END
                    )
                    break
                backtracks += 1
                continue

            candidate = candidates[idx]  # type: ignore[index]
            frame[2] = idx + 1
            state.apply_assignment(
                exam_id,
                candidate.timeslot_id,
                candidate.allocations,
            )
            need_expand = True
        else:
            outcome = _SearchOutcome.SCHEDULED

        statistics = SearchStatistics(
            algorithm="DSATUR",
            allocation_calls=generator.allocation_calls,
            candidate_evaluations=generator.evaluated_timeslots,
            search_nodes=search_nodes,
            backtracks=backtracks,
            elapsed_seconds=perf_counter() - started,
        )
        if outcome is _SearchOutcome.SCHEDULED:
            return self._build_scheduled_result(
                state,
                checker,
                statistics,
                expected_exam_ids,
            )
        return self._build_failure_result(
            limit_reached=limit_reached,
            allocation_truncated_seen=allocation_truncated_seen,
            policy_unverified_seen=policy_unverified_seen,
            policy_reason=policy_reason,
            statistics=statistics,
            expected_exam_ids=expected_exam_ids,
        )


def run_dsatur(
    problem: SchedulingProblem,
    sharing_policy: RoomSharingPolicy | None = None,
    max_search_nodes: int = 10_000,
    min_break_minutes: int = 120,
    objective_config: ObjectiveConfig | None = None,
) -> AlgorithmResult:
    return DSaturScheduler(
        problem,
        sharing_policy=sharing_policy,
        max_search_nodes=max_search_nodes,
        min_break_minutes=min_break_minutes,
        objective_config=objective_config,
    ).solve()


solve_dsatur = run_dsatur
