from dataclasses import dataclass

from scheduler.data.synthetic import generate_synthetic_dataset
from scheduler.domain.dataset import Dataset


@dataclass(frozen=True)
class BenchmarkDatasetSpec:
    name: str
    size_label: str
    description: str
    department_count: int
    sections_per_department: int
    students_per_section: int
    examinations_per_department: int
    room_count: int
    scheduling_days: int
    seed: int

    @property
    def parameters(self) -> dict[str, int]:
        return {
            "department_count": self.department_count,
            "sections_per_department": self.sections_per_department,
            "students_per_section": self.students_per_section,
            "examinations_per_department": self.examinations_per_department,
            "room_count": self.room_count,
            "scheduling_days": self.scheduling_days,
            "seed": self.seed,
        }

    def generate(self) -> Dataset:
        return generate_synthetic_dataset(**self.parameters)


SMALL_BENCHMARK = BenchmarkDatasetSpec(
    name="small",
    size_label="small",
    description=(
        "Small benchmark: 2 departments, 4 examinations, 40 students, "
        "3 rooms, and 6 timeslots."
    ),
    department_count=2,
    sections_per_department=2,
    students_per_section=10,
    examinations_per_department=2,
    room_count=3,
    scheduling_days=3,
    seed=101,
)
MEDIUM_BENCHMARK = BenchmarkDatasetSpec(
    name="medium",
    size_label="medium",
    description=(
        "Medium benchmark: 3 departments, 9 examinations, 120 students, "
        "4 rooms, and 8 timeslots."
    ),
    department_count=3,
    sections_per_department=2,
    students_per_section=20,
    examinations_per_department=3,
    room_count=4,
    scheduling_days=4,
    seed=202,
)
LARGE_BENCHMARK = BenchmarkDatasetSpec(
    name="large",
    size_label="large",
    description=(
        "Large benchmark: 4 departments, 12 examinations, 200 students, "
        "5 rooms, and 10 timeslots."
    ),
    department_count=4,
    sections_per_department=2,
    students_per_section=25,
    examinations_per_department=3,
    room_count=5,
    scheduling_days=5,
    seed=303,
)

BENCHMARK_DATASETS = (
    SMALL_BENCHMARK,
    MEDIUM_BENCHMARK,
    LARGE_BENCHMARK,
)
BENCHMARK_DATASETS_BY_NAME = {
    spec.name: spec for spec in BENCHMARK_DATASETS
}


def list_benchmark_datasets() -> tuple[str, ...]:
    return tuple(spec.name for spec in BENCHMARK_DATASETS)


def get_benchmark_spec(name: str) -> BenchmarkDatasetSpec:
    normalized = name.strip().lower()
    spec = BENCHMARK_DATASETS_BY_NAME.get(normalized)
    if spec is None:
        available = ", ".join(list_benchmark_datasets())
        raise ValueError(
            f"Unknown benchmark dataset '{name}'. Available: {available}."
        )
    return spec


def generate_benchmark_dataset(name: str) -> Dataset:
    return get_benchmark_spec(name).generate()
