from scheduler.domain.violations import ConstraintViolation
from scheduler.preparation.problem_builder import SchedulingProblem


def check_cohort_synchronization(
    problem: SchedulingProblem,
    assignments: dict[str, str],
) -> tuple[ConstraintViolation, ...]:
    violations: list[ConstraintViolation] = []
    examinations = {exam.id: exam for exam in problem.dataset.examinations}
    for exam_id, timeslot_id in sorted(assignments.items()):
        examination = examinations.get(exam_id)
        if examination is None:
            violations.append(
                ConstraintViolation(
                    code="H13",
                    message=(
                        f"Assignment references unknown examination '{exam_id}'."
                    ),
                    entities=(exam_id,),
                )
            )
            continue
        cohort = problem.cohort_index.examinations_for_cohort(
            examination.department_id,
            examination.academic_year,
        )
        if exam_id not in cohort:
            violations.append(
                ConstraintViolation(
                    code="H2",
                    message=(
                        f"Examination '{exam_id}' is not represented in its "
                        "derived cohort synchronization index."
                    ),
                    entities=(exam_id,),
                )
            )
        if not isinstance(timeslot_id, str) or not timeslot_id:
            violations.append(
                ConstraintViolation(
                    code="H1",
                    message=(
                        f"Examination '{exam_id}' does not have a valid single "
                        "timeslot assignment."
                    ),
                    entities=(exam_id,),
                )
            )
    return tuple(violations)
