import json
from datetime import date, datetime, time

from scheduler.data.exporter import export_dataset
from scheduler.data.loader import load_dataset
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


def create_valid_dataset() -> Dataset:
    """Create a valid dataset for exporter tests."""
    return Dataset(
        departments=[
            Department(
                id="D001",
                name="Software Engineering",
            )
        ],
        sections=[
            Section(
                id="S001",
                name="Section A",
                department_id="D001",
                academic_year=3,
            )
        ],
        students=[
            Student(
                id="ST001",
                name="Abel Mekonen",
                section_id="S001",
                exam_ids=["EX001"],
            )
        ],
        examinations=[
            Examination(
                id="EX001",
                name="Data Structures",
                department_id="D001",
                academic_year=3,
                duration_minutes=120,
                eligible_timeslot_ids=["TS001"],
            )
        ],
        rooms=[
            Room(
                id="R001",
                name="Room A",
                physical_capacity=60,
                available_intervals=[
                    DateTimeInterval(
                        start_at=datetime(2027, 1, 10, 8, 0),
                        end_at=datetime(2027, 1, 10, 17, 0),
                    )
                ],
            )
        ],
        time_periods=[
            TimePeriod(
                id="TP001",
                name="Morning",
                start_time=time(9, 0),
                end_time=time(12, 0),
            )
        ],
        timeslots=[
            Timeslot(
                id="TS001",
                date=date(2027, 1, 10),
                period_id="TP001",
            )
        ],
    )


def test_export_dataset_creates_json_file(tmp_path):
    dataset = create_valid_dataset()
    file_path = tmp_path / "dataset.json"

    result = export_dataset(dataset, file_path)

    assert result == file_path
    assert file_path.exists()


def test_export_dataset_contains_correct_data(tmp_path):
    dataset = create_valid_dataset()
    file_path = tmp_path / "dataset.json"

    export_dataset(dataset, file_path)

    with file_path.open("r", encoding="utf-8") as file:
        exported_data = json.load(file)

    assert exported_data["departments"][0]["name"] == "Software Engineering"
    assert exported_data["students"][0]["exam_ids"] == ["EX001"]
    assert exported_data["rooms"][0]["physical_capacity"] == 60


def test_export_dataset_serializes_dates_and_times(tmp_path):
    dataset = create_valid_dataset()
    file_path = tmp_path / "dataset.json"

    export_dataset(dataset, file_path)

    with file_path.open("r", encoding="utf-8") as file:
        exported_data = json.load(file)

    assert exported_data["timeslots"][0]["date"] == "2027-01-10"
    assert exported_data["time_periods"][0]["start_time"] == "09:00:00"
    assert (
        exported_data["rooms"][0]["available_intervals"][0]["start_at"]
        == "2027-01-10T08:00:00"
    )


def test_export_dataset_creates_missing_directories(tmp_path):
    dataset = create_valid_dataset()
    file_path = tmp_path / "exports" / "datasets" / "dataset.json"

    export_dataset(dataset, file_path)

    assert file_path.exists()


def test_export_dataset_preserves_unicode(tmp_path):
    dataset = Dataset(
        departments=[
            Department(
                id="D001",
                name="ሶፍትዌር ምህንድስና",
            )
        ]
    )
    file_path = tmp_path / "dataset.json"

    export_dataset(dataset, file_path)

    content = file_path.read_text(encoding="utf-8")

    assert "ሶፍትዌር ምህንድስና" in content


def test_exported_dataset_can_be_loaded_again(tmp_path):
    original_dataset = create_valid_dataset()
    file_path = tmp_path / "dataset.json"

    export_dataset(original_dataset, file_path)
    loaded_dataset = load_dataset(file_path)

    assert loaded_dataset == original_dataset