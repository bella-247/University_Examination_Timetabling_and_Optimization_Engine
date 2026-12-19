import pytest

from scheduler.domain.dataset import Dataset
from scheduler.domain.models import (
    Department,
    Examination,
    Section,
)
from scheduler.preparation.cohort_index import (
    CohortIndex,
    build_cohort_index,
)


@pytest.fixture
def dataset():
    return Dataset(
        departments=[
            Department(id="D001", name="Software Engineering"),
            Department(id="D002", name="Computer Science"),
        ],
        sections=[
            Section(
                id="S001",
                name="Section 1",
                department_id="D001",
                academic_year=3,
            ),
            Section(
                id="S002",
                name="Section 2",
                department_id="D001",
                academic_year=3,
            ),
            Section(
                id="S003",
                name="Section 3",
                department_id="D001",
                academic_year=4,
            ),
            Section(
                id="S004",
                name="Section 4",
                department_id="D002",
                academic_year=3,
            ),
        ],
        examinations=[
            Examination(
                id="EX001",
                name="Data Structures",
                department_id="D001",
                academic_year=3,
                duration_minutes=120,
            ),
            Examination(
                id="EX002",
                name="Algorithms",
                department_id="D001",
                academic_year=3,
                duration_minutes=120,
            ),
            Examination(
                id="EX003",
                name="Database Systems",
                department_id="D001",
                academic_year=4,
                duration_minutes=120,
            ),
            Examination(
                id="EX004",
                name="Computer Architecture",
                department_id="D002",
                academic_year=3,
                duration_minutes=120,
            ),
        ],
    )


@pytest.fixture
def cohort_index(dataset):
    return build_cohort_index(dataset)


def test_build_cohort_index(cohort_index):
    assert isinstance(cohort_index, CohortIndex)

    assert cohort_index.cohort_to_sections == {
        ("D001", 3): frozenset({"S001", "S002"}),
        ("D001", 4): frozenset({"S003"}),
        ("D002", 3): frozenset({"S004"}),
    }

    assert cohort_index.cohort_to_examinations == {
        ("D001", 3): frozenset({"EX001", "EX002"}),
        ("D001", 4): frozenset({"EX003"}),
        ("D002", 3): frozenset({"EX004"}),
    }


def test_sections_for_cohort(cohort_index):
    assert cohort_index.sections_for_cohort(
        "D001",
        3,
    ) == {"S001", "S002"}


def test_examinations_for_cohort(cohort_index):
    assert cohort_index.examinations_for_cohort(
        "D001",
        3,
    ) == {"EX001", "EX002"}


def test_sections_are_separated_by_academic_year(cohort_index):
    assert cohort_index.sections_for_cohort(
        "D001",
        4,
    ) == {"S003"}


def test_examinations_are_separated_by_academic_year(cohort_index):
    assert cohort_index.examinations_for_cohort(
        "D001",
        4,
    ) == {"EX003"}


def test_cohorts_are_separated_by_department(cohort_index):
    assert cohort_index.sections_for_cohort(
        "D002",
        3,
    ) == {"S004"}


def test_unknown_cohort_returns_empty_sections(cohort_index):
    assert cohort_index.sections_for_cohort(
        "UNKNOWN",
        3,
    ) == frozenset()


def test_unknown_cohort_returns_empty_examinations(cohort_index):
    assert cohort_index.examinations_for_cohort(
        "UNKNOWN",
        3,
    ) == frozenset()


def test_empty_dataset():
    index = build_cohort_index(Dataset())

    assert index.cohort_to_sections == {}
    assert index.cohort_to_examinations == {}


def test_cohort_values_are_immutable(cohort_index):
    with pytest.raises(AttributeError):
        cohort_index.sections_for_cohort("D001", 3).add("S005")

    with pytest.raises(AttributeError):
        cohort_index.examinations_for_cohort(
            "D001",
            3,
        ).add("EX005")