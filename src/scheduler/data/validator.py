from dataclasses import dataclass
from math import floor
from typing import Iterable, Protocol

from scheduler.domain.dataset import Dataset
from scheduler.domain.policies import EnrollmentPolicy


class HasIdentifier(Protocol):
    """Represents an entity containing an identifier."""

    id: str


def _collect_ids(
    entities: Iterable[HasIdentifier],
    entity_name: str,
    errors: list[str],
) -> set[str]:
    """
    Collect entity IDs and detect duplicates.

    Time Complexity: O(n) average
    Space Complexity: O(n) auxiliary
    """
    ids: set[str] = set()

    for entity in entities:
        if entity.id in ids:
            errors.append(
                f"Duplicate {entity_name} ID: '{entity.id}'."
            )

        ids.add(entity.id)

    return ids


def _validate_section_references(
    dataset: Dataset,
    department_ids: set[str],
    errors: list[str],
) -> None:
    """
    Validate department references in sections.

    Time Complexity: O(S) average
    Space Complexity: O(1) auxiliary
    """
    for section in dataset.sections:
        if section.department_id not in department_ids:
            errors.append(
                f"Section '{section.id}' references "
                f"unknown department '{section.department_id}'."
            )


def _validate_examination_references(
    dataset: Dataset,
    department_ids: set[str],
    timeslot_ids: set[str],
    errors: list[str],
) -> None:
    """
    Validate department and eligible timeslot references.

    Time Complexity: O(E + N_e) average
    Space Complexity: O(1) auxiliary

    Where N_e is the total number of eligible timeslot references.
    """
    for examination in dataset.examinations:
        if examination.department_id not in department_ids:
            errors.append(
                f"Examination '{examination.id}' references "
                f"unknown department '{examination.department_id}'."
            )

        for timeslot_id in examination.eligible_timeslot_ids or []:
            if timeslot_id not in timeslot_ids:
                errors.append(
                    f"Examination '{examination.id}' references "
                    f"unknown eligible timeslot '{timeslot_id}'."
                )


def _validate_student_references(
    dataset: Dataset,
    section_ids: set[str],
    examination_ids: set[str],
    errors: list[str],
) -> None:
    """
    Validate section and examination references in students.

    Time Complexity: O(ST + N_s) average
    Space Complexity: O(1) auxiliary

    Where N_s is the total number of student examination references.
    """
    for student in dataset.students:
        if student.section_id not in section_ids:
            errors.append(
                f"Student '{student.id}' references "
                f"unknown section '{student.section_id}'."
            )

        for exam_id in student.exam_ids:
            if exam_id not in examination_ids:
                errors.append(
                    f"Student '{student.id}' references "
                    f"unknown examination '{exam_id}'."
                )


def _validate_timeslot_references(
    dataset: Dataset,
    period_ids: set[str],
    errors: list[str],
) -> None:
    """
    Validate TimePeriod references in timeslots.

    Time Complexity: O(T) average
    Space Complexity: O(1) auxiliary
    """
    for timeslot in dataset.timeslots:
        if timeslot.period_id not in period_ids:
            errors.append(
                f"Timeslot '{timeslot.id}' references "
                f"unknown time period '{timeslot.period_id}'."
            )


def _validate_room_availability_timezones(
    dataset: Dataset,
    errors: list[str],
) -> None:
    """
    Ensure room availability uses the same timezone-naive local convention
    as TimePeriod and resolved examination intervals.

    Time Complexity: O(A) average
    Space Complexity: O(1) auxiliary

    Where A is the total number of room availability intervals.
    """
    for room in dataset.rooms:
        for index, interval in enumerate(
            room.available_intervals or (),
            start=1,
        ):
            if (
                interval.start_at.utcoffset() is not None
                or interval.end_at.utcoffset() is not None
            ):
                errors.append(
                    f"Room '{room.id}' availability interval {index} must use "
                    "timezone-naive local datetimes; timezone-aware "
                    "availability is not supported."
                )


def validate_dataset(dataset: Dataset) -> Dataset:
    """
    Validate references and consistency across the complete dataset.

    Time Complexity: O(D + S + ST + E + R + P + T + N) average
    Space Complexity: O(D + S + ST + E + R + P + T) auxiliary

    Where:
        D  = number of departments
        S  = number of sections
        ST = number of students
        E  = number of examinations
        R  = number of rooms
        P  = number of time periods
        T  = number of timeslots
        N  = total number of student enrollments and eligible timeslot references
    """
    errors: list[str] = []

    department_ids = _collect_ids(dataset.departments, "department", errors)
    section_ids = _collect_ids(dataset.sections, "section", errors)
    examination_ids = _collect_ids(dataset.examinations, "examination", errors)
    period_ids = _collect_ids(dataset.time_periods, "time period", errors)
    timeslot_ids = _collect_ids(dataset.timeslots, "timeslot", errors)

    _collect_ids(dataset.students, "student", errors)
    _collect_ids(dataset.rooms, "room", errors)

    _validate_section_references(dataset, department_ids, errors)

    _validate_examination_references(
        dataset,
        department_ids,
        timeslot_ids,
        errors,
    )

    _validate_student_references(
        dataset,
        section_ids,
        examination_ids,
        errors,
    )

    _validate_timeslot_references(dataset, period_ids, errors)
    _validate_room_availability_timezones(dataset, errors)

    if errors:
        raise ValueError(
            "Dataset validation failed:\n- " + "\n- ".join(errors)
        )

    return dataset


@dataclass(frozen=True)
class SemanticIssue:
    code: str
    message: str
    entities: tuple[str, ...] = ()


class SemanticValidationError(ValueError):
    def __init__(self, issues: tuple[SemanticIssue, ...]) -> None:
        self.issues = issues
        super().__init__(
            "Semantic validation failed:\n- "
            + "\n- ".join(f"{issue.code}: {issue.message}" for issue in issues)
        )


def _find_enrollment_issues(
    dataset: Dataset,
    enrollment_policy: EnrollmentPolicy,
) -> list[SemanticIssue]:
    sections = {section.id: section for section in dataset.sections}
    examinations = {exam.id: exam for exam in dataset.examinations}
    issues: list[SemanticIssue] = []

    for student in dataset.students:
        section = sections.get(student.section_id)
        if section is None:
            continue
        student_cohort = (section.department_id, section.academic_year)
        for exam_id in student.exam_ids:
            examination = examinations.get(exam_id)
            if examination is None:
                continue
            exam_cohort = (
                examination.department_id,
                examination.academic_year,
            )
            if not enrollment_policy.allows(student_cohort, exam_cohort):
                issues.append(
                    SemanticIssue(
                        code="ENROLLMENT_POLICY_VIOLATION",
                        message=(
                            f"Cross-cohort enrollment rejected for student "
                            f"'{student.id}' in cohort {student_cohort} and "
                            f"examination '{exam_id}' of cohort {exam_cohort}; "
                            f"enrollment policy status is "
                            f"{enrollment_policy.status}."
                        ),
                        entities=(student.id, exam_id),
                    )
                )
    return issues


def validate_enrollment_policy(
    dataset: Dataset,
    enrollment_policy: EnrollmentPolicy | None = None,
) -> tuple[SemanticIssue, ...]:
    return tuple(
        _find_enrollment_issues(
            dataset,
            enrollment_policy or EnrollmentPolicy(),
        )
    )


def collect_semantic_issues(
    dataset: Dataset,
    capacity_factor: float = 0.5,
    enrollment_policy: EnrollmentPolicy | None = None,
) -> tuple[SemanticIssue, ...]:
    if not 0 < capacity_factor <= 1:
        raise ValueError("capacity_factor must be greater than 0 and at most 1.")

    policy = enrollment_policy or EnrollmentPolicy()
    issues = _find_enrollment_issues(dataset, policy)

    periods = {period.id: period for period in dataset.time_periods}
    for examination in dataset.examinations:
        eligible_ids = examination.eligible_timeslot_ids
        if eligible_ids == []:
            issues.append(
                SemanticIssue(
                    code="NO_ELIGIBLE_TIMESLOT",
                    message=(
                        f"Examination '{examination.id}' has an empty "
                        "eligible timeslot list."
                    ),
                    entities=(examination.id,),
                )
            )
            continue
        candidate_timeslots = [
            timeslot
            for timeslot in dataset.timeslots
            if eligible_ids is None or timeslot.id in eligible_ids
        ]
        fits = False
        for timeslot in candidate_timeslots:
            period = periods.get(timeslot.period_id)
            if period is None:
                continue
            start_minutes = period.start_time.hour * 60 + period.start_time.minute
            end_minutes = period.end_time.hour * 60 + period.end_time.minute
            if end_minutes - start_minutes >= examination.duration_minutes:
                fits = True
                break
        if not fits:
            issues.append(
                SemanticIssue(
                    code="NO_ELIGIBLE_TIMESLOT",
                    message=(
                        f"Examination '{examination.id}' has no eligible "
                        "timeslot whose period can fit its duration."
                    ),
                    entities=(examination.id,),
                )
            )

    for room in dataset.rooms:
        if floor(room.physical_capacity * capacity_factor) == 0:
            issues.append(
                SemanticIssue(
                    code="ZERO_USABLE_CAPACITY",
                    message=(
                        f"Room '{room.id}' has zero usable capacity under "
                        f"factor {capacity_factor}."
                    ),
                    entities=(room.id,),
                )
            )

    return tuple(issues)


def validate_dataset_semantics(
    dataset: Dataset,
    capacity_factor: float = 0.5,
    enrollment_policy: EnrollmentPolicy | None = None,
) -> Dataset:
    issues = collect_semantic_issues(
        dataset,
        capacity_factor=capacity_factor,
        enrollment_policy=enrollment_policy,
    )
    if issues:
        raise SemanticValidationError(issues)
    return dataset


def validate_dataset_update(previous: Dataset, updated: Dataset) -> Dataset:
    previous_periods = {period.id: period for period in previous.time_periods}
    updated_periods = {period.id: period for period in updated.time_periods}
    referenced_period_ids = {
        timeslot.period_id
        for timeslot in (*previous.timeslots, *updated.timeslots)
    }
    errors: list[str] = []
    for period_id in sorted(referenced_period_ids):
        old_period = previous_periods.get(period_id)
        new_period = updated_periods.get(period_id)
        if old_period is None or new_period is None:
            continue
        if (
            old_period.start_time != new_period.start_time
            or old_period.end_time != new_period.end_time
        ):
            errors.append(
                f"Referenced time period '{period_id}' changed its interval; "
                "create a new period ID instead."
            )
    if errors:
        raise ValueError(
            "Semantic validation failed:\n- " + "\n- ".join(errors)
        )
    return updated
