from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Callable

from scheduler.domain.dataset import Dataset
from scheduler.domain.models import (
    DateTimeInterval,
    Department,
    Examination,
    Room,
    Section,
    Student,
    TimePeriod,
    Timeslot,
)


@dataclass(frozen=True)
class BenchmarkScenarioSpec:
    name: str
    description: str
    size_label: str
    sharing_policy: str = "DENY_ALL"
    allowed_pairs: tuple[tuple[str, str], ...] = ()
    capacity_factor: float = 0.5
    max_search_nodes: int = 10_000
    min_break_minutes: int = 120
    expected_feasible: bool | None = True
    expected_reason_code: str = ""


def _periods() -> list[TimePeriod]:
    return [
        TimePeriod(
            id="TP001",
            name="Morning",
            start_time=time(9, 0),
            end_time=time(12, 0),
        ),
        TimePeriod(
            id="TP002",
            name="Afternoon",
            start_time=time(13, 0),
            end_time=time(16, 0),
        ),
    ]


def _timeslots(days: int = 2) -> list[Timeslot]:
    slots: list[Timeslot] = []
    for day in range(days):
        current_date = date(2027, 1, 10 + day)
        slots.append(
            Timeslot(id=f"TS{day * 2 + 1:03}", date=current_date, period_id="TP001")
        )
        slots.append(
            Timeslot(id=f"TS{day * 2 + 2:03}", date=current_date, period_id="TP002")
        )
    return slots


def _room(room_id: str, physical_capacity: int = 20, intervals=None) -> Room:
    return Room(
        id=room_id,
        name=f"Room {room_id}",
        physical_capacity=physical_capacity,
        available_intervals=intervals,
    )


def _exam(
    exam_id: str,
    department_id: str = "D1",
    academic_year: int = 1,
    eligible_timeslot_ids: list[str] | None = None,
    duration_minutes: int = 120,
) -> Examination:
    return Examination(
        id=exam_id,
        name=f"Examination {exam_id}",
        department_id=department_id,
        academic_year=academic_year,
        duration_minutes=duration_minutes,
        eligible_timeslot_ids=eligible_timeslot_ids,
    )


def _department(department_id: str = "D1") -> Department:
    return Department(id=department_id, name=f"Department {department_id}")


def _section(
    section_id: str,
    department_id: str = "D1",
    academic_year: int = 1,
) -> Section:
    return Section(
        id=section_id,
        name=f"Section {section_id}",
        department_id=department_id,
        academic_year=academic_year,
    )


def _student(
    student_id: str,
    exam_ids: list[str],
    section_id: str = "S1",
) -> Student:
    return Student(
        id=student_id,
        name=f"Student {student_id}",
        section_id=section_id,
        exam_ids=exam_ids,
    )


def _dataset(
    *,
    departments: list[Department],
    sections: list[Section],
    students: list[Student],
    examinations: list[Examination],
    rooms: list[Room],
    timeslots: list[Timeslot] | None = None,
) -> Dataset:
    return Dataset(
        departments=departments,
        sections=sections,
        students=students,
        examinations=examinations,
        rooms=rooms,
        time_periods=_periods(),
        timeslots=timeslots or _timeslots(),
    )


def _standard_dataset() -> Dataset:
    return _dataset(
        departments=[_department("D1"), _department("D2")],
        sections=[
            _section("S1", "D1"),
            _section("S2", "D2"),
        ],
        students=[
            _student(f"S1-ST{index}", ["EX1", "EX2"], "S1")
            for index in range(1, 5)
        ]
        + [
            _student(f"S2-ST{index}", ["EX3", "EX4"], "S2")
            for index in range(1, 5)
        ],
        examinations=[
            _exam("EX1", "D1"),
            _exam("EX2", "D1"),
            _exam("EX3", "D2"),
            _exam("EX4", "D2"),
        ],
        rooms=[_room("R1"), _room("R2")],
    )


def _low_conflict_dataset() -> Dataset:
    base = _standard_dataset()
    students = [
        _student("ST1", ["EX1"], "S1"),
        _student("ST2", ["EX2"], "S1"),
        _student("ST3", ["EX3"], "S2"),
        _student("ST4", ["EX4"], "S2"),
    ]
    return base.model_copy(update={"students": students})


def _high_conflict_dataset() -> Dataset:
    return _dataset(
        departments=[_department("D1"), _department("D2")],
        sections=[_section("S1", "D1"), _section("S2", "D2")],
        students=[
            _student(f"S1-ST{index}", ["EX1", "EX2", "EX3"], "S1")
            for index in range(1, 5)
        ]
        + [
            _student(f"S2-ST{index}", ["EX4", "EX5", "EX6"], "S2")
            for index in range(1, 5)
        ],
        examinations=[
            _exam("EX1", "D1"),
            _exam("EX2", "D1"),
            _exam("EX3", "D1"),
            _exam("EX4", "D2"),
            _exam("EX5", "D2"),
            _exam("EX6", "D2"),
        ],
        rooms=[_room("R1"), _room("R2")],
        timeslots=_timeslots(days=3),
    )


def _shared_room_dataset() -> Dataset:
    return _dataset(
        departments=[_department("D1")],
        sections=[_section("S1", "D1")],
        students=[
            _student("ST1", ["EX1"], "S1"),
            _student("ST2", ["EX1"], "S1"),
            _student("ST3", ["EX2"], "S1"),
            _student("ST4", ["EX2"], "S1"),
        ],
        examinations=[
            _exam("EX1", "D1", eligible_timeslot_ids=["TS001"]),
            _exam("EX2", "D1", eligible_timeslot_ids=["TS001"]),
        ],
        rooms=[_room("R1", physical_capacity=10)],
        timeslots=[Timeslot(id="TS001", date=date(2027, 1, 10), period_id="TP001")],
    )


def _availability_dataset() -> Dataset:
    morning = [DateTimeInterval(
        start_at=datetime(2027, 1, 10, 8, 0),
        end_at=datetime(2027, 1, 10, 12, 0),
    )]
    afternoon = [DateTimeInterval(
        start_at=datetime(2027, 1, 10, 13, 0),
        end_at=datetime(2027, 1, 10, 17, 0),
    )]
    return _dataset(
        departments=[_department("D1")],
        sections=[_section("S1", "D1")],
        students=[
            _student(f"ST{index}", ["EX1", "EX2"], "S1")
            for index in range(1, 5)
        ],
        examinations=[_exam("EX1", "D1"), _exam("EX2", "D1")],
        rooms=[
            _room("R1", physical_capacity=20, intervals=morning),
            _room("R2", physical_capacity=20, intervals=afternoon),
        ],
        timeslots=_timeslots(days=1),
    )


def _eligibility_dataset() -> Dataset:
    return _dataset(
        departments=[_department("D1")],
        sections=[_section("S1", "D1")],
        students=[
            _student(f"ST{index}", ["EX1", "EX2"], "S1")
            for index in range(1, 5)
        ],
        examinations=[
            _exam("EX1", "D1", eligible_timeslot_ids=["TS001"]),
            _exam("EX2", "D1", eligible_timeslot_ids=["TS002"]),
        ],
        rooms=[_room("R1")],
    )


def _infeasible_dataset() -> Dataset:
    dataset = _standard_dataset()
    examinations = list(dataset.examinations)
    examinations[0] = _exam(
        "EX1",
        "D1",
        eligible_timeslot_ids=[],
    )
    return dataset.model_copy(update={"examinations": examinations})


def _search_limit_dataset() -> Dataset:
    return _standard_dataset()


def _zero_enrollment_dataset() -> Dataset:
    return _dataset(
        departments=[_department("D1")],
        sections=[_section("S1", "D1")],
        students=[
            _student("ST1", ["EX1"], "S1"),
            _student("ST2", ["EX2"], "S1"),
        ],
        examinations=[
            _exam("EX1", "D1"),
            _exam("EX2", "D1"),
            _exam("EX3", "D1"),
        ],
        rooms=[_room("R1")],
    )


def _room_capacities_dataset() -> Dataset:
    return _dataset(
        departments=[_department("D1")],
        sections=[_section("S1", "D1")],
        students=[
            _student(f"ST{index}", ["EX1", "EX2"], "S1")
            for index in range(1, 9)
        ],
        examinations=[_exam("EX1", "D1"), _exam("EX2", "D1")],
        rooms=[
            _room("R1", physical_capacity=8),
            _room("R2", physical_capacity=12),
        ],
    )


def _cohort_distributions_dataset() -> Dataset:
    return _dataset(
        departments=[
            _department("D1"),
            _department("D2"),
            _department("D3"),
        ],
        sections=[
            _section("S1", "D1", academic_year=1),
            _section("S2", "D1", academic_year=1),
            _section("S3", "D1", academic_year=2),
            _section("S4", "D2", academic_year=1),
            _section("S5", "D3", academic_year=3),
        ],
        students=[
            _student("ST1", ["EX1"], "S1"),
            _student("ST2", ["EX1"], "S2"),
            _student("ST3", ["EX2"], "S3"),
            _student("ST4", ["EX3"], "S4"),
            _student("ST5", ["EX4"], "S5"),
            _student("ST6", ["EX4"], "S5"),
        ],
        examinations=[
            _exam("EX1", "D1", academic_year=1),
            _exam("EX2", "D1", academic_year=2),
            _exam("EX3", "D2", academic_year=1),
            _exam("EX4", "D3", academic_year=3),
        ],
        rooms=[_room("R1"), _room("R2")],
    )


_SCENARIO_BUILDERS: dict[str, Callable[[], Dataset]] = {
    "standard": _standard_dataset,
    "low_conflict": _low_conflict_dataset,
    "high_conflict": _high_conflict_dataset,
    "shared_room": _shared_room_dataset,
    "availability_patterns": _availability_dataset,
    "eligibility_restrictions": _eligibility_dataset,
    "infeasible": _infeasible_dataset,
    "search_limit": _search_limit_dataset,
    "zero_enrollment": _zero_enrollment_dataset,
    "room_capacities": _room_capacities_dataset,
    "cohort_distributions": _cohort_distributions_dataset,
}

BENCHMARK_SCENARIOS = (
    BenchmarkScenarioSpec(
        name="standard",
        description="Mixed two-department feasible reference scenario.",
        size_label="scenario",
        allowed_pairs=(),
    ),
    BenchmarkScenarioSpec(
        name="low_conflict",
        description="Four examinations with disjoint student enrollment.",
        size_label="scenario",
    ),
    BenchmarkScenarioSpec(
        name="high_conflict",
        description="Six examinations forming dense intra-cohort conflict cliques.",
        size_label="scenario",
    ),
    BenchmarkScenarioSpec(
        name="shared_room",
        description=(
            "Two disjoint examinations need room sharing in one timeslot; "
            "feasible only when the sharing policy permits the pair."
        ),
        size_label="scenario",
        sharing_policy="ALLOWED_PAIRS",
        allowed_pairs=(("EX1", "EX2"),),
    ),
    BenchmarkScenarioSpec(
        name="availability_patterns",
        description="Rooms have restricted morning/afternoon availability windows.",
        size_label="scenario",
    ),
    BenchmarkScenarioSpec(
        name="eligibility_restrictions",
        description="Each examination is eligible for one different timeslot only.",
        size_label="scenario",
    ),
    BenchmarkScenarioSpec(
        name="infeasible",
        description="One examination has an empty eligible-timeslot set.",
        size_label="scenario",
        expected_feasible=False,
        expected_reason_code="INFEASIBLE",
    ),
    BenchmarkScenarioSpec(
        name="search_limit",
        description="Two-or-more-examination scenario with a one-node search budget.",
        size_label="scenario",
        max_search_nodes=1,
        expected_feasible=False,
        expected_reason_code="SEARCH_LIMIT_REACHED",
    ),
    BenchmarkScenarioSpec(
        name="zero_enrollment",
        description="Includes an examination with no enrolled students.",
        size_label="scenario",
    ),
    BenchmarkScenarioSpec(
        name="room_capacities",
        description=(
            "Eight-student examinations exceed either room alone at the "
            "default capacity factor and require multi-room allocation."
        ),
        size_label="scenario",
    ),
    BenchmarkScenarioSpec(
        name="cohort_distributions",
        description="Unequal departments, years, sections, and cohort sizes.",
        size_label="scenario",
    ),
)

BENCHMARK_SCENARIOS_BY_NAME = {
    spec.name: spec for spec in BENCHMARK_SCENARIOS
}


def list_benchmark_scenarios() -> tuple[str, ...]:
    return tuple(spec.name for spec in BENCHMARK_SCENARIOS)


def get_benchmark_scenario(name: str) -> BenchmarkScenarioSpec:
    normalized = name.strip().lower()
    spec = BENCHMARK_SCENARIOS_BY_NAME.get(normalized)
    if spec is None:
        available = ", ".join(list_benchmark_scenarios())
        raise ValueError(
            f"Unknown benchmark scenario '{name}'. Available: {available}."
        )
    return spec


def generate_benchmark_scenario(name: str) -> Dataset:
    spec = get_benchmark_scenario(name)
    return _SCENARIO_BUILDERS[spec.name]()
