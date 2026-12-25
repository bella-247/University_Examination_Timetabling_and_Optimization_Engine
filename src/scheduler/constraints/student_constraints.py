from typing import Iterable, Sequence

from scheduler.domain.timetable import RoomAllocation
from scheduler.domain.violations import ConstraintViolation
from scheduler.preparation.problem_builder import SchedulingProblem


def check_candidate_student_allocation(
    problem: SchedulingProblem,
    exam_id: str,
    allocations: Sequence[RoomAllocation],
) -> tuple[ConstraintViolation, ...]:
    violations: list[ConstraintViolation] = []
    enrolled = problem.enrollment_index.students_for_exam(exam_id)
    seen: set[str] = set()
    for allocation in allocations:
        local_seen: set[str] = set()
        for student_id in allocation.student_ids:
            if student_id in local_seen:
                violations.append(
                    ConstraintViolation(
                        code="H11",
                        message=(
                            f"Student '{student_id}' appears more than once in "
                            f"room allocation '{allocation.room_id}' for "
                            f"examination '{exam_id}'."
                        ),
                        entities=(student_id, exam_id, allocation.room_id),
                    )
                )
            local_seen.add(student_id)
            if student_id not in enrolled:
                violations.append(
                    ConstraintViolation(
                        code="H14",
                        message=(
                            f"Student '{student_id}' is not enrolled in "
                            f"examination '{exam_id}'."
                        ),
                        entities=(student_id, exam_id, allocation.room_id),
                    )
                )
            if student_id in seen:
                violations.append(
                    ConstraintViolation(
                        code="H11",
                        message=(
                            f"Student '{student_id}' is allocated to multiple "
                            f"rooms for examination '{exam_id}'."
                        ),
                        entities=(student_id, exam_id),
                    )
                )
            seen.add(student_id)
    for student_id in sorted(enrolled - seen):
        violations.append(
            ConstraintViolation(
                code="H5",
                message=(
                    f"Enrolled student '{student_id}' is not allocated to a room "
                    f"for examination '{exam_id}'."
                ),
                entities=(student_id, exam_id),
            )
        )
    return tuple(violations)


def check_schedule_student_allocations(
    problem: SchedulingProblem,
    assignments: dict[str, str],
    allocations: dict[str, Sequence[RoomAllocation]],
) -> tuple[ConstraintViolation, ...]:
    violations: list[ConstraintViolation] = []
    exam_ids = {exam.id for exam in problem.dataset.examinations}
    for exam_id in sorted(allocations):
        if exam_id not in exam_ids:
            violations.append(
                ConstraintViolation(
                    code="H13",
                    message=f"Allocations reference unknown examination '{exam_id}'.",
                    entities=(exam_id,),
                )
            )
        elif exam_id not in assignments:
            violations.append(
                ConstraintViolation(
                    code="H14",
                    message=(
                        f"Room allocations exist for unscheduled examination "
                        f"'{exam_id}'."
                    ),
                    entities=(exam_id,),
                )
            )
    for exam_id in sorted(assignments):
        if exam_id not in exam_ids:
            continue
        violations.extend(
            check_candidate_student_allocation(
                problem,
                exam_id,
                allocations.get(exam_id, ()),
            )
        )
    return tuple(violations)
