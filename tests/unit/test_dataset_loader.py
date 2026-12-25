import json

import pytest
from pydantic import ValidationError

from scheduler.data.loader import load_dataset
from scheduler.domain.dataset import Dataset


def create_valid_dataset_data() -> dict:
    """Create a minimal dataset with valid entity references."""
    return {
        "departments": [
            {"id": "D001", "name": "Software Engineering"}
        ],
        "sections": [
            {
                "id": "S001",
                "name": "Section A",
                "department_id": "D001",
                "academic_year": 3,
            }
        ],
        "students": [
            {
                "id": "ST001",
                "name": "Student One",
                "section_id": "S001",
                "exam_ids": ["E001"],
            }
        ],
        "examinations": [
            {
                "id": "E001",
                "name": "Data Structures",
                "department_id": "D001",
                "academic_year": 3,
                "duration_minutes": 120,
                "eligible_timeslot_ids": ["TS001"],
            }
        ],
        "rooms": [
            {
                "id": "R001",
                "name": "Room 101",
                "physical_capacity": 60,
            }
        ],
        "time_periods": [
            {
                "id": "TP001",
                "name": "Morning",
                "start_time": "09:00:00",
                "end_time": "11:00:00",
            }
        ],
        "timeslots": [
            {
                "id": "TS001",
                "date": "2026-12-21",
                "period_id": "TP001",
            }
        ],
    }


def write_dataset(tmp_path, data: dict):
    """Write test data to a temporary JSON file."""
    file_path = tmp_path / "dataset.json"
    file_path.write_text(json.dumps(data), encoding="utf-8")

    return file_path


def test_load_valid_dataset(tmp_path):
    data = create_valid_dataset_data()
    file_path = write_dataset(tmp_path, data)

    dataset = load_dataset(file_path)

    assert isinstance(dataset, Dataset)
    assert len(dataset.departments) == 1
    assert dataset.students[0].exam_ids == ["E001"]


def test_load_missing_file_raises_error(tmp_path):
    file_path = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError, match="Dataset file not found"):
        load_dataset(file_path)


def test_load_invalid_json_raises_error(tmp_path):
    file_path = tmp_path / "invalid.json"
    file_path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON"):
        load_dataset(file_path)


def test_load_invalid_model_structure_raises_error(tmp_path):
    data = create_valid_dataset_data()
    del data["departments"][0]["name"]

    file_path = write_dataset(tmp_path, data)

    with pytest.raises(ValidationError):
        load_dataset(file_path)


def test_load_invalid_references_raises_error(tmp_path):
    data = create_valid_dataset_data()
    data["students"][0]["exam_ids"] = ["UNKNOWN"]

    file_path = write_dataset(tmp_path, data)

    with pytest.raises(ValueError, match="unknown examination"):
        load_dataset(file_path)


def test_load_timezone_aware_room_availability_raises_error(tmp_path):
    data = create_valid_dataset_data()
    data["rooms"][0]["available_intervals"] = [
        {
            "start_at": "2026-12-21T09:00:00+00:00",
            "end_at": "2026-12-21T11:00:00+00:00",
        }
    ]

    file_path = write_dataset(tmp_path, data)

    with pytest.raises(ValueError, match="timezone-naive"):
        load_dataset(file_path)