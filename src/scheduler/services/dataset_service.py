import json
from pathlib import Path
from typing import Any

from scheduler.data.synthetic import generate_synthetic_dataset
from scheduler.data.validator import (
    SemanticIssue,
    collect_semantic_issues,
    validate_dataset,
)
from scheduler.domain.dataset import Dataset
from scheduler.domain.policies import EnrollmentPolicy
from scheduler.preparation.problem_builder import (
    SchedulingProblem,
    build_scheduling_problem,
)


def summarize_dataset(dataset: Dataset) -> dict[str, int]:
    enrolled_exam_ids = {
        exam_id
        for student in dataset.students
        for exam_id in student.exam_ids
    }
    return {
        "departments": len(dataset.departments),
        "sections": len(dataset.sections),
        "students": len(dataset.students),
        "examinations": len(dataset.examinations),
        "rooms": len(dataset.rooms),
        "time_periods": len(dataset.time_periods),
        "timeslots": len(dataset.timeslots),
        "enrollments": sum(
            len(student.exam_ids) for student in dataset.students
        ),
        "zero_enrollment_examinations": sum(
            1
            for examination in dataset.examinations
            if examination.id not in enrolled_exam_ids
        ),
    }


def load_dataset_bytes(
    content: bytes | str,
    filename: str = "dataset.json",
) -> Dataset:
    suffix = Path(filename).suffix.lower()
    if suffix != ".json":
        raise ValueError(
            "Only JSON dataset uploads are supported; received "
            f"'{filename}'. Export or convert the dataset to JSON first."
        )
    if isinstance(content, bytes):
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError as error:
            raise ValueError("Dataset file is not valid UTF-8 text.") from error
    else:
        text = content
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON in uploaded dataset: {error.msg}."
        ) from error
    dataset = Dataset.model_validate(data)
    return validate_dataset(dataset)


def semantic_issues_for_dataset(
    dataset: Dataset,
    capacity_factor: float = 0.5,
    enrollment_policy: EnrollmentPolicy | None = None,
) -> tuple[SemanticIssue, ...]:
    return collect_semantic_issues(
        dataset,
        capacity_factor=capacity_factor,
        enrollment_policy=enrollment_policy or EnrollmentPolicy(),
    )


def build_problem_from_dataset(
    dataset: Dataset,
    capacity_factor: float = 0.5,
    enrollment_policy: EnrollmentPolicy | None = None,
) -> SchedulingProblem:
    return build_scheduling_problem(
        dataset,
        capacity_factor=capacity_factor,
        enrollment_policy=enrollment_policy,
    )


class DatasetService:
    @staticmethod
    def load_bytes(
        content: bytes | str,
        filename: str = "dataset.json",
    ) -> Dataset:
        return load_dataset_bytes(content, filename)

    @staticmethod
    def load_path(file_path: str | Path) -> Dataset:
        from scheduler.data.loader import load_dataset

        return load_dataset(file_path)

    @staticmethod
    def create_synthetic(**kwargs: Any) -> Dataset:
        return generate_synthetic_dataset(**kwargs)

    @staticmethod
    def summarize(dataset: Dataset) -> dict[str, int]:
        return summarize_dataset(dataset)

    @staticmethod
    def semantic_issues(
        dataset: Dataset,
        capacity_factor: float = 0.5,
        enrollment_policy: EnrollmentPolicy | None = None,
    ) -> tuple[SemanticIssue, ...]:
        return semantic_issues_for_dataset(
            dataset,
            capacity_factor=capacity_factor,
            enrollment_policy=enrollment_policy,
        )

    @staticmethod
    def build_problem(
        dataset: Dataset,
        capacity_factor: float = 0.5,
        enrollment_policy: EnrollmentPolicy | None = None,
    ) -> SchedulingProblem:
        return build_problem_from_dataset(
            dataset,
            capacity_factor=capacity_factor,
            enrollment_policy=enrollment_policy,
        )
