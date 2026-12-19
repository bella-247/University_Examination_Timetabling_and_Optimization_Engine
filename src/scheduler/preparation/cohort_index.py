from dataclasses import dataclass

from scheduler.domain.dataset import Dataset


CohortKey = tuple[str, int]


@dataclass(frozen=True)
class CohortIndex:
    """Provides lookup for sections and examinations by academic cohort."""

    cohort_to_sections: dict[CohortKey, frozenset[str]]
    cohort_to_examinations: dict[CohortKey, frozenset[str]]

    def sections_for_cohort(
        self,
        department_id: str,
        academic_year: int,
    ) -> frozenset[str]:
        """
        Return all sections belonging to an academic cohort.

        Time Complexity: O(1) average
        Space Complexity: O(1)
        """
        cohort = (department_id, academic_year)

        return self.cohort_to_sections.get(cohort, frozenset())

    def examinations_for_cohort(
        self,
        department_id: str,
        academic_year: int,
    ) -> frozenset[str]:
        """
        Return all examinations belonging to an academic cohort.

        Time Complexity: O(1) average
        Space Complexity: O(1)
        """
        cohort = (department_id, academic_year)

        return self.cohort_to_examinations.get(cohort, frozenset())


def build_cohort_index(dataset: Dataset) -> CohortIndex:
    """
    Build section and examination lookup mappings by academic cohort.

    Time Complexity: O(C + X) average
    Space Complexity: O(C + X + K)

    Where:
        C = number of sections
        X = number of examinations
        K = number of distinct cohorts
    """
    cohort_to_sections = {}
    cohort_to_examinations = {}

    for section in dataset.sections:
        cohort = (section.department_id, section.academic_year)

        cohort_to_sections.setdefault(cohort, set()).add(section.id)

    for examination in dataset.examinations:
        cohort = (
            examination.department_id,
            examination.academic_year,
        )

        cohort_to_examinations.setdefault(cohort, set()).add(
            examination.id
        )

    return CohortIndex(
        cohort_to_sections={
            cohort: frozenset(section_ids)
            for cohort, section_ids in cohort_to_sections.items()
        },
        cohort_to_examinations={
            cohort: frozenset(examination_ids)
            for cohort, examination_ids in cohort_to_examinations.items()
        },
    )