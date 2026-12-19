import pytest

from scheduler.domain.dataset import Dataset
from scheduler.domain.models import (
    Department,
    Examination,
    Section,
    Student,
)
from scheduler.preparation.enrollment_index import (
    EnrollmentIndex,
    build_enrollment_index,
)


@pytest.fixture
def dataset():
    return Dataset(
        departments=[
            Department(id="D001", name="Software Engineering"),
        ],
        sections=[
            Section(
                id="S001",
                name="Section 1",
                department_id="D001",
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
                academic_year=3,
                duration_minutes=120,
            ),
            Examination(
                id="EX004",
                name="Unused Examination",
                department_id="D001",
                academic_year=3,
                duration_minutes=120,
            ),
        ],
        students=[
            Student(
                id="ST001",
                name="Student 1",
                section_id="S001",
                exam_ids=["EX001", "EX002"],
            ),
            Student(
                id="ST002",
                name="Student 2",
                section_id="S001",
                exam_ids=["EX001", "EX003"],
            ),
            Student(
                id="ST003",
                name="Student 3",
                section_id="S001",
                exam_ids=["EX002", "EX003"],
            ),
        ],
    )


@pytest.fixture
def enrollment_index(dataset):
    return build_enrollment_index(dataset)


def test_build_enrollment_index(enrollment_index):
    assert isinstance(enrollment_index, EnrollmentIndex)

    assert enrollment_index.student_to_exams == {
        "ST001": frozenset({"EX001", "EX002"}),
        "ST002": frozenset({"EX001", "EX003"}),
        "ST003": frozenset({"EX002", "EX003"}),
    }

    assert enrollment_index.exam_to_students == {
        "EX001": frozenset({"ST001", "ST002"}),
        "EX002": frozenset({"ST001", "ST003"}),
        "EX003": frozenset({"ST002", "ST003"}),
        "EX004": frozenset(),
    }


def test_exams_for_student(enrollment_index):
    assert enrollment_index.exams_for_student("ST001") == {
        "EX001",
        "EX002",
    }


def test_students_for_exam(enrollment_index):
    assert enrollment_index.students_for_exam("EX001") == {
        "ST001",
        "ST002",
    }


def test_shared_students(enrollment_index):
    assert enrollment_index.shared_students(
        "EX001",
        "EX002",
    ) == {"ST001"}


def test_examinations_without_shared_students(enrollment_index):
    assert enrollment_index.shared_students(
        "EX001",
        "EX003",
    ) == {"ST002"}


def test_examination_with_no_students(enrollment_index):
    assert enrollment_index.students_for_exam("EX004") == frozenset()


def test_unknown_student_returns_empty_set(enrollment_index):
    assert enrollment_index.exams_for_student("UNKNOWN") == frozenset()


def test_unknown_examination_returns_empty_set(enrollment_index):
    assert enrollment_index.students_for_exam("UNKNOWN") == frozenset()


def test_shared_students_with_unknown_examination(enrollment_index):
    assert enrollment_index.shared_students(
        "EX001",
        "UNKNOWN",
    ) == frozenset()


def test_enrollment_values_are_immutable(enrollment_index):
    with pytest.raises(AttributeError):
        enrollment_index.exams_for_student("ST001").add("EX004")

    with pytest.raises(AttributeError):
        enrollment_index.students_for_exam("EX001").add("ST003")


def test_empty_dataset():
    index = build_enrollment_index(Dataset())

    assert index.student_to_exams == {}
    assert index.exam_to_students == {}