from datetime import datetime, timedelta

from scheduler.domain.violations import ConstraintViolation
from scheduler.preparation.problem_builder import SchedulingProblem


def intervals_overlap(
    first_start: datetime,
    first_end: datetime,
    second_start: datetime,
    second_end: datetime,
) -> bool:
    return first_start < second_end and second_start < first_end


def minimum_gap_minutes(
    first_start: datetime,
    first_end: datetime,
    second_start: datetime,
    second_end: datetime,
) -> float:
    if first_end <= second_start:
        return (second_start - first_end).total_seconds() / 60
    if second_end <= first_start:
        return (first_start - second_end).total_seconds() / 60
    return -1.0


def temporal_compatibility_violation(
    exam_id: str,
    timeslot_id: str,
    other_exam_id: str,
    other_timeslot_id: str,
    problem: SchedulingProblem,
    min_break_minutes: int = 120,
    shared_student_ids: tuple[str, ...] = (),
) -> ConstraintViolation | None:
    index = problem.time_index
    if index is None:
        return None
    timeslots = {timeslot.id: timeslot for timeslot in problem.dataset.timeslots}
    exams = {exam.id: exam for exam in problem.dataset.examinations}
    exam = exams.get(exam_id)
    other_exam = exams.get(other_exam_id)
    if exam is None or other_exam is None:
        return None
    first_interval = index.examination_interval(
        timeslot_id,
        exam.duration_minutes,
    )
    second_interval = index.examination_interval(
        other_timeslot_id,
        other_exam.duration_minutes,
    )
    if first_interval is None or second_interval is None:
        return None
    if intervals_overlap(
        first_interval.start_at,
        first_interval.end_at,
        second_interval.start_at,
        second_interval.end_at,
    ):
        return ConstraintViolation(
            code="H3",
            message=(
                f"Examinations '{exam_id}' and '{other_exam_id}' overlap in "
                "actual time for shared students."
            ),
            entities=(exam_id, other_exam_id, *shared_student_ids),
        )
    gap = minimum_gap_minutes(
        first_interval.start_at,
        first_interval.end_at,
        second_interval.start_at,
        second_interval.end_at,
    )
    if gap < min_break_minutes:
        return ConstraintViolation(
            code="H4",
            message=(
                f"Examinations '{exam_id}' and '{other_exam_id}' have only "
                f"{gap:g} minutes between them; {min_break_minutes} required "
                "for shared students."
            ),
            entities=(exam_id, other_exam_id, *shared_student_ids),
        )
    return None


def find_candidate_temporal_violations(
    problem: SchedulingProblem,
    exam_id: str,
    timeslot_id: str,
    assignments: dict[str, str],
    min_break_minutes: int = 120,
) -> tuple[ConstraintViolation, ...]:
    violations: list[ConstraintViolation] = []
    for other_exam_id, other_timeslot_id in sorted(assignments.items()):
        if other_exam_id == exam_id:
            continue
        shared = tuple(
            sorted(
                problem.enrollment_index.shared_students(
                    exam_id,
                    other_exam_id,
                )
            )
        )
        if not shared:
            continue
        violation = temporal_compatibility_violation(
            exam_id,
            timeslot_id,
            other_exam_id,
            other_timeslot_id,
            problem,
            min_break_minutes,
            shared,
        )
        if violation is not None:
            violations.append(violation)
    return tuple(violations)


def find_schedule_temporal_violations(
    problem: SchedulingProblem,
    assignments: dict[str, str],
    min_break_minutes: int = 120,
) -> tuple[ConstraintViolation, ...]:
    index = problem.time_index
    if index is None:
        return ()
    exams = {exam.id: exam for exam in problem.dataset.examinations}
    intervals = {}
    for exam_id, timeslot_id in assignments.items():
        exam = exams.get(exam_id)
        if exam is None:
            continue
        interval = index.examination_interval(
            timeslot_id,
            exam.duration_minutes,
        )
        if interval is not None:
            intervals[exam_id] = interval
    violations: list[ConstraintViolation] = []
    threshold = timedelta(minutes=min_break_minutes)
    pattern_has_conflict = False
    for exam_pattern in problem.enrollment_index.enrollment_patterns:
        scheduled_pattern = sorted(
            (
                (intervals[exam_id], exam_id)
                for exam_id in exam_pattern
                if exam_id in intervals
            ),
            key=lambda item: (
                item[0].start_at,
                item[0].end_at,
                item[1],
            ),
        )
        for position, (first_interval, _) in enumerate(scheduled_pattern):
            for second_interval, _ in scheduled_pattern[position + 1:]:
                if intervals_overlap(
                    first_interval.start_at,
                    first_interval.end_at,
                    second_interval.start_at,
                    second_interval.end_at,
                ):
                    pattern_has_conflict = True
                    break
            if pattern_has_conflict:
                break
            if position + 1 < len(scheduled_pattern):
                next_interval, _ = scheduled_pattern[position + 1]
                if (
                    not intervals_overlap(
                        first_interval.start_at,
                        first_interval.end_at,
                        next_interval.start_at,
                        next_interval.end_at,
                    )
                    and next_interval.start_at - first_interval.end_at < threshold
                ):
                    pattern_has_conflict = True
                    break
        if pattern_has_conflict:
            break
    if not pattern_has_conflict:
        return ()
    for student in sorted(problem.dataset.students, key=lambda item: item.id):
        scheduled = [
            (intervals[exam_id], exam_id)
            for exam_id in student.exam_ids
            if exam_id in intervals
        ]
        scheduled.sort(key=lambda item: (item[0].start_at, item[0].end_at, item[1]))
        for position, (first_interval, first_exam_id) in enumerate(scheduled):
            for second_interval, second_exam_id in scheduled[position + 1:]:
                if intervals_overlap(
                    first_interval.start_at,
                    first_interval.end_at,
                    second_interval.start_at,
                    second_interval.end_at,
                ):
                    violations.append(
                        ConstraintViolation(
                            code="H3",
                            message=(
                                f"Student '{student.id}' has overlapping "
                                f"examinations '{first_exam_id}' and "
                                f"'{second_exam_id}'."
                            ),
                            entities=(student.id, first_exam_id, second_exam_id),
                        )
                    )
            if position + 1 < len(scheduled):
                next_interval, next_exam_id = scheduled[position + 1]
                if (
                    not intervals_overlap(
                        first_interval.start_at,
                        first_interval.end_at,
                        next_interval.start_at,
                        next_interval.end_at,
                    )
                    and next_interval.start_at - first_interval.end_at < threshold
                ):
                    violations.append(
                        ConstraintViolation(
                            code="H4",
                            message=(
                                f"Student '{student.id}' has insufficient break "
                                f"between '{first_exam_id}' and "
                                f"'{next_exam_id}'."
                            ),
                            entities=(student.id, first_exam_id, next_exam_id),
                        )
                    )
    return tuple(violations)
