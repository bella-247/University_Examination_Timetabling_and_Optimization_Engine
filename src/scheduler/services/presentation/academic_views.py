from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from typing import Sequence

from scheduler.domain.dataset import Dataset
from scheduler.domain.policies import CapacityPolicy
from scheduler.domain.timetable import Timetable
from scheduler.preparation.problem_builder import SchedulingProblem


@dataclass(frozen=True)

class CohortMembershipView:
    department_id: str
    academic_year: int
    section_ids: tuple[str, ...]
    student_ids: tuple[str, ...]
    examination_ids: tuple[str, ...]

    @property
    def cohort_key(self) -> tuple[str, int]:
        return (self.department_id, self.academic_year)


@dataclass(frozen=True)
class SectionMembershipView:
    section_id: str
    section_name: str
    department_id: str
    academic_year: int
    student_ids: tuple[str, ...]
    examination_ids: tuple[str, ...]


@dataclass(frozen=True)
class TimePeriodStatusView:
    period_id: str
    period_name: str
    start_time: str
    end_time: str
    timeslot_ids: tuple[str, ...]
    referenced: bool
    immutable: bool
    resolved_interval_count: int
    earliest_start: datetime | None
    latest_end: datetime | None

    @property
    def status(self) -> str:
        return "REFERENCED_IMMUTABLE" if self.referenced else "UNREFERENCED"

@dataclass(frozen=True)
class TimetableGrouping:
    group_by: str
    label: str
    examination_ids: tuple[str, ...]

def build_cohort_membership_views(
    dataset: Dataset,
) -> tuple[CohortMembershipView, ...]:
    sections_by_cohort: dict[tuple[str, int], list[str]] = defaultdict(list)
    exams_by_cohort: dict[tuple[str, int], list[str]] = defaultdict(list)
    students_by_section: dict[str, list[str]] = defaultdict(list)
    for section in dataset.sections:
        sections_by_cohort[(section.department_id, section.academic_year)].append(
            section.id
        )
    for examination in dataset.examinations:
        exams_by_cohort[
            (examination.department_id, examination.academic_year)
        ].append(examination.id)
    for student in dataset.students:
        students_by_section[student.section_id].append(student.id)
    views: list[CohortMembershipView] = []
    for cohort in sorted(set(sections_by_cohort) | set(exams_by_cohort)):
        section_ids = tuple(sorted(sections_by_cohort.get(cohort, ())))
        student_ids = tuple(
            sorted(
                {
                    student_id
                    for section_id in section_ids
                    for student_id in students_by_section.get(section_id, ())
                }
            )
        )
        views.append(
            CohortMembershipView(
                department_id=cohort[0],
                academic_year=cohort[1],
                section_ids=section_ids,
                student_ids=student_ids,
                examination_ids=tuple(
                    sorted(exams_by_cohort.get(cohort, ()))
                ),
            )
        )
    return tuple(views)


def build_section_membership_views(
    dataset: Dataset,
) -> tuple[SectionMembershipView, ...]:
    students_by_section: dict[str, list[str]] = defaultdict(list)
    exams_by_section: dict[str, set[str]] = defaultdict(set)
    student_by_id = {student.id: student for student in dataset.students}
    for student in dataset.students:
        students_by_section[student.section_id].append(student.id)
        exams_by_section[student.section_id].update(student.exam_ids)
    views: list[SectionMembershipView] = []
    for section in sorted(dataset.sections, key=lambda item: item.id):
        student_ids = tuple(sorted(students_by_section.get(section.id, ())))
        enrolled_exams = set(exams_by_section.get(section.id, set()))
        for student_id in student_ids:
            student = student_by_id.get(student_id)
            if student is not None:
                enrolled_exams.update(student.exam_ids)
        views.append(
            SectionMembershipView(
                section_id=section.id,
                section_name=section.name,
                department_id=section.department_id,
                academic_year=section.academic_year,
                student_ids=student_ids,
                examination_ids=tuple(sorted(enrolled_exams)),
            )
        )
    return tuple(views)


def build_time_period_status_views(
    dataset: Dataset,
) -> tuple[TimePeriodStatusView, ...]:
    timeslots_by_period: dict[str, list] = defaultdict(list)
    for timeslot in dataset.timeslots:
        timeslots_by_period[timeslot.period_id].append(timeslot)
    period_by_id = {period.id: period for period in dataset.time_periods}
    views: list[TimePeriodStatusView] = []
    for period in sorted(dataset.time_periods, key=lambda item: item.id):
        slots = sorted(
            timeslots_by_period.get(period.id, ()),
            key=lambda item: (item.date, item.id),
        )
        valid_slots = [
            slot for slot in slots if slot.period_id in period_by_id
        ]
        resolved = [
            (
                datetime.combine(slot.date, period.start_time),
                datetime.combine(slot.date, period.end_time),
            )
            for slot in valid_slots
        ]
        views.append(
            TimePeriodStatusView(
                period_id=period.id,
                period_name=period.name,
                start_time=period.start_time.isoformat(),
                end_time=period.end_time.isoformat(),
                timeslot_ids=tuple(slot.id for slot in slots),
                referenced=bool(slots),
                immutable=bool(slots),
                resolved_interval_count=len(resolved),
                earliest_start=(
                    min(item[0] for item in resolved) if resolved else None
                ),
                latest_end=(
                    max(item[1] for item in resolved) if resolved else None
                ),
            )
        )
    referenced_ids = {view.period_id for view in views}
    for period_id in sorted(set(period_by_id) - referenced_ids):
        period = period_by_id[period_id]
        views.append(
            TimePeriodStatusView(
                period_id=period.id,
                period_name=period.name,
                start_time=period.start_time.isoformat(),
                end_time=period.end_time.isoformat(),
                timeslot_ids=(),
                referenced=False,
                immutable=False,
                resolved_interval_count=0,
                earliest_start=None,
                latest_end=None,
            )
        )
    return tuple(sorted(views, key=lambda item: item.period_id))

def _exam_sections(
    problem: SchedulingProblem,
    exam_id: str,
) -> tuple[str, ...]:
    sections_by_id = {
        section.id: section for section in problem.dataset.sections
    }
    section_ids: set[str] = set()
    for student_id in problem.enrollment_index.students_for_exam(exam_id):
        student = next(
            (
                item
                for item in problem.dataset.students
                if item.id == student_id
            ),
            None,
        )
        if student is not None and student.section_id in sections_by_id:
            section_ids.add(student.section_id)
    if not section_ids:
        exams = {
            examination.id: examination
            for examination in problem.dataset.examinations
        }
        examination = exams.get(exam_id)
        if examination is not None:
            section_ids.update(
                problem.cohort_index.sections_for_cohort(
                    examination.department_id,
                    examination.academic_year,
                )
            )
    return tuple(sorted(section_ids))


def build_exam_section_map(
    problem: SchedulingProblem,
) -> dict[str, tuple[str, ...]]:
    return {
        examination.id: _exam_sections(problem, examination.id)
        for examination in sorted(
            problem.dataset.examinations,
            key=lambda item: item.id,
        )
    }


def examination_cohort_label(
    department_id: str,
    academic_year: int,
) -> str:
    return f"{department_id} / Year {academic_year}"


def _group_by_cohort(problem: SchedulingProblem) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    for examination in sorted(
        problem.dataset.examinations,
        key=lambda item: item.id,
    ):
        label = examination_cohort_label(
            examination.department_id,
            examination.academic_year,
        )
        grouped[label].append(examination.id)
    return grouped


def _group_by_section(problem: SchedulingProblem) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    section_by_id = {
        section.id: section for section in problem.dataset.sections
    }
    section_map = build_exam_section_map(problem)
    for examination in sorted(
        problem.dataset.examinations,
        key=lambda item: item.id,
    ):
        section_ids = section_map.get(examination.id, ())
        if not section_ids:
            grouped["Unassigned"].append(examination.id)
            continue
        for section_id in section_ids:
            section = section_by_id.get(section_id)
            label = (
                "Unassigned"
                if section is None
                else f"{section.id} ({section.department_id} / Year {section.academic_year})"
            )
            grouped[label].append(examination.id)
    return grouped


def build_timetable_groupings(
    problem: SchedulingProblem,
    group_by: str,
) -> tuple[TimetableGrouping, ...]:
    normalized = group_by.strip().lower()
    if normalized not in {"cohort", "section"}:
        raise ValueError("group_by must be 'cohort' or 'section'.")
    grouped = (
        _group_by_cohort(problem)
        if normalized == "cohort"
        else _group_by_section(problem)
    )
    return tuple(
        TimetableGrouping(
            group_by=normalized,
            label=label,
            examination_ids=tuple(sorted(set(exam_ids))),
        )
        for label, exam_ids in sorted(grouped.items())
    )

