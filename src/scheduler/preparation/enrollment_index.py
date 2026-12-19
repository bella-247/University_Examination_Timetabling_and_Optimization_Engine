from dataclasses import dataclass

from scheduler.domain.dataset import Dataset


@dataclass(frozen=True)
class EnrollmentIndex:
    """Provides bidirectional lookup for student examination enrollments."""

    student_to_exams: dict[str, frozenset[str]]
    exam_to_students: dict[str, frozenset[str]]

    def exams_for_student(self, student_id: str) -> frozenset[str]:
        """
        Return all examinations taken by a student.

        Time Complexity: O(1) average
        Space Complexity: O(1)
        """
        return self.student_to_exams.get(student_id, frozenset())

    def students_for_exam(self, exam_id: str) -> frozenset[str]:
        """
        Return all students enrolled in an examination.

        Time Complexity: O(1) average
        Space Complexity: O(1)
        """
        return self.exam_to_students.get(exam_id, frozenset())

    def shared_students(
        self,
        first_exam_id: str,
        second_exam_id: str,
    ) -> frozenset[str]:
        """
        Return students enrolled in both examinations.

        Time Complexity: O(min(a, b)) average
        Space Complexity: O(min(a, b))

        Where a and b are the enrollment counts of the two examinations.
        """
        first_students = self.students_for_exam(first_exam_id)
        second_students = self.students_for_exam(second_exam_id)

        return first_students & second_students


def build_enrollment_index(dataset: Dataset) -> EnrollmentIndex:
    """
    Build bidirectional student-examination lookup mappings.

    Time Complexity: O(S + X + E) average
    Space Complexity: O(S + X + E)

    Where:
        S = number of students
        X = number of examinations
        E = total student-examination enrollments
    """
    student_to_exams = {}
    exam_to_students = {
        examination.id: set()
        for examination in dataset.examinations
    }

    for student in dataset.students:
        enrolled_exams = set(student.exam_ids)

        student_to_exams[student.id] = enrolled_exams

        for exam_id in enrolled_exams:
            exam_to_students[exam_id].add(student.id)

    return EnrollmentIndex(
        student_to_exams={
            student_id: frozenset(exam_ids)
            for student_id, exam_ids in student_to_exams.items()
        },
        exam_to_students={
            exam_id: frozenset(student_ids)
            for exam_id, student_ids in exam_to_students.items()
        },
    )