from time import perf_counter

from scheduler.algorithms.base import AlgorithmResult, SearchStatistics
from scheduler.allocation.room_allocator import RoomAllocator
from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.policies import RoomSharingPolicy
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.scheduling.candidate_generator import CandidateGenerator
from scheduler.scheduling.schedule_state import ScheduleState


class FirstFitScheduler:
    def __init__(
        self,
        problem: SchedulingProblem,
        sharing_policy: RoomSharingPolicy | None = None,
        min_break_minutes: int = 120,
    ) -> None:
        if min_break_minutes < 0:
            raise ValueError("min_break_minutes must be non-negative.")
        self.problem = problem
        self.sharing_policy = sharing_policy
        self.min_break_minutes = min_break_minutes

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
            min_break_minutes=self.min_break_minutes,
        )
        for examination in self.problem.dataset.examinations:
            candidates = generator.generate_candidates(
                examination.id,
                state,
                order_by_objective=False,
            )
            if not candidates:
                status = SchedulingStatus.SEARCH_LIMIT_REACHED
                if generator.last_policy_unverified:
                    reason_code = "POLICY_UNVERIFIED"
                    reason = (
                        f"First-Fit could not assign examination "
                        f"'{examination.id}' in timeslot order without "
                        "violating constraints; room-sharing policy is "
                        f"missing or unverifiable: {generator.last_policy_reason}"
                    )
                else:
                    reason_code = "GREEDY_FAILURE"
                    reason = (
                        f"First-Fit found no feasible assignment for "
                        f"examination '{examination.id}'. This is a "
                        "non-exhaustive greedy failure, not proof of "
                        "infeasibility."
                    )
                statistics = SearchStatistics(
                    algorithm="FIRST_FIT",
                    allocation_calls=generator.allocation_calls,
                    candidate_evaluations=generator.evaluated_timeslots,
                    search_nodes=len(state.assignments) + 1,
                    backtracks=0,
                    elapsed_seconds=perf_counter() - started,
                )
                return AlgorithmResult(
                    status=status,
                    timetable=state.to_timetable(status=status),
                    reason=reason,
                    reason_code=reason_code,
                    statistics=statistics,
                    expected_exam_ids=expected_exam_ids,
                )
            chosen = candidates[0]
            state.apply_assignment(
                chosen.exam_id,
                chosen.timeslot_id,
                chosen.allocations,
            )

        status = SchedulingStatus.SCHEDULED
        violations = checker.check_schedule(
            state.assignments,
            state.allocations,
        )
        if violations:
            status = SchedulingStatus.ERROR
            reason = (
                "First-Fit produced a complete assignment but internal "
                f"feasibility checking found {len(violations)} violation(s): "
                f"{violations[0].message}"
            )
            reason_code = "INTERNAL_FEASIBILITY_FAILURE"
        else:
            reason = ""
            reason_code = ""
        statistics = SearchStatistics(
            algorithm="FIRST_FIT",
            allocation_calls=generator.allocation_calls,
            candidate_evaluations=generator.evaluated_timeslots,
            search_nodes=len(state.assignments),
            backtracks=0,
            elapsed_seconds=perf_counter() - started,
        )
        return AlgorithmResult(
            status=status,
            timetable=state.to_timetable(status=status),
            reason=reason,
            reason_code=reason_code,
            statistics=statistics,
            expected_exam_ids=expected_exam_ids,
        )


def run_first_fit(
    problem: SchedulingProblem,
    sharing_policy: RoomSharingPolicy | None = None,
    min_break_minutes: int = 120,
) -> AlgorithmResult:
    return FirstFitScheduler(
        problem,
        sharing_policy=sharing_policy,
        min_break_minutes=min_break_minutes,
    ).solve()


solve_first_fit = run_first_fit
