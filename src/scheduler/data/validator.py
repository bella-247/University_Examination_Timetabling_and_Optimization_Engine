from typing import Iterable, Protocol

from scheduler.domain.dataset import Dataset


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

    if errors:
        raise ValueError(
            "Dataset validation failed:\n- " + "\n- ".join(errors)
        )

    return dataset