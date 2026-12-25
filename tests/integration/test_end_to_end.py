import csv
import json

import pytest

from scheduler.data import export_dataset
from scheduler.data.exporter import (
    export_allocations_csv,
    export_evaluation_csv,
    export_evaluation_json,
    export_timetable_csv,
    export_timetable_json,
)
from scheduler.data.validator import SemanticValidationError
from scheduler.domain.models import Department, Section
from scheduler.domain.enums import SchedulingStatus
from scheduler.infrastructure import (
    EngineConfiguration,
    RoomSharingPolicyConfiguration,
    RoomSharingPolicyMode,
)
from scheduler.services import (
    DatasetService,
    EvaluationService,
    SchedulingService,
    run_repeated_sa_experiments,
)
from scheduler.optimization import SimulatedAnnealingConfig
from tests.helpers import basic_dataset, basic_problem, exam, make_dataset, room, student


def test_dataset_json_roundtrip_and_upload_errors(tmp_path):
    dataset = basic_dataset()
    path = export_dataset(dataset, tmp_path / "dataset.json")
    loaded_path = DatasetService.load_path(path)
    loaded_bytes = DatasetService.load_bytes(
        path.read_bytes(), "dataset.json"
    )
    assert loaded_path == dataset
    assert loaded_bytes == dataset
    assert DatasetService.summarize(loaded_path) == {
        "departments": 1,
        "sections": 1,
        "students": 3,
        "examinations": 2,
        "rooms": 1,
        "time_periods": 2,
        "timeslots": 4,
        "enrollments": 4,
        "zero_enrollment_examinations": 0,
    }
    assert DatasetService.semantic_issues(loaded_path) == ()
    problem = DatasetService.build_problem(loaded_path)
    assert problem.dataset == loaded_path
    assert len(problem.enrollment_index.exams_for_student("ST1")) == 2

    with pytest.raises(ValueError, match="Only JSON"):
        DatasetService.load_bytes(b"", "dataset.csv")
    with pytest.raises(ValueError, match="Invalid JSON"):
        DatasetService.load_bytes("{", "dataset.json")
    with pytest.raises(ValueError, match="UTF-8"):
        DatasetService.load_bytes(b"\xff\xfe", "dataset.json")


def test_synthetic_dataset_service_and_cross_cohort_policy():
    dataset = DatasetService.create_synthetic(
        department_count=1,
        sections_per_department=1,
        students_per_section=4,
        examinations_per_department=2,
        room_count=2,
        scheduling_days=2,
        seed=3,
    )
    summary = DatasetService.summarize(dataset)
    assert summary["departments"] == 1
    assert summary["examinations"] == 2
    assert summary["students"] == 4
    assert summary["timeslots"] > 0

    cross_cohort = make_dataset(
        examinations=[exam("EX1", department_id="D2")],
        rooms=[room("R1", 10)],
        students=[student("ST1", ["EX1"], "SEC1")],
        sections=[
            Section(id="SEC1", name="D1", department_id="D1", academic_year=1)
        ],
    ).model_copy(
        update={
            "departments": [
                Department(id="D1", name="Department 1"),
                Department(id="D2", name="Department 2"),
            ]
        }
    )
    issues = DatasetService.semantic_issues(cross_cohort)
    assert any(
        issue.code == "ENROLLMENT_POLICY_VIOLATION" for issue in issues
    )
    with pytest.raises(SemanticValidationError):
        DatasetService.build_problem(cross_cohort)


def test_timetable_and_evaluation_exports(tmp_path):
    problem = basic_problem()
    configuration = EngineConfiguration(
        algorithm="DSATUR",
        room_sharing=RoomSharingPolicyConfiguration(
            mode=RoomSharingPolicyMode.UNCONFIGURED
        ),
    )
    service = SchedulingService(problem, configuration)
    run = service.run(algorithm="DSATUR", optimize=False)
    assert run.status is SchedulingStatus.SCHEDULED

    json_path = export_timetable_json(
        problem,
        run.timetable,
        tmp_path / "timetable.json",
        algorithm=run.algorithm,
        configuration=configuration,
        validation_report=run.validation_report,
        evaluation_metrics=run.evaluation,
        extra_metadata={"source": "test"},
    )
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["schema_version"] == "1.0"
    assert payload["timetable_status"] == "SCHEDULED"
    assert payload["assignments"] == {"EX1": "TS1", "EX2": "TS2"}
    assert len(payload["resolved_timeslots"]) == 4
    assert set(
        item["timeslot_id"] for item in payload["resolved_timeslots"]
    ) == {"TS1", "TS2", "TS3", "TS4"}
    assert len(payload["resolved_exam_intervals"]) == 2
    assert payload["allocations"]["EX1"][0]["room_id"] == "R1"
    assert payload["allocations"]["EX1"][0]["student_count"] == 2
    metadata = payload["metadata"]
    assert metadata["algorithm"] == "DSATUR"
    assert metadata["policy_name"] == "unconfigured"
    assert metadata["policy_status"] == "NOT_REQUIRED"
    assert metadata["configuration"]["capacity_factor"] == 0.5
    assert metadata["validation"]["feasible"] is True
    assert metadata["evaluation"]["algorithm"] == "DSATUR"
    assert metadata["extra"] == {"source": "test"}

    csv_path = export_timetable_csv(
        problem,
        run.timetable,
        tmp_path / "timetable.csv",
        algorithm=run.algorithm,
        configuration=configuration,
        validation_report=run.validation_report,
        evaluation_metrics=run.evaluation,
    )
    with csv_path.open(encoding="utf-8", newline="") as formula:
        rows = list(csv.DictReader(formula))
    assert len(rows) == 2
    assert [row["exam_id"] for row in rows] == ["EX1", "EX2"]
    first = rows[0]
    assert first["timetable_status"] == "SCHEDULED"
    assert first["timeslot_id"] == "TS1"
    assert first["room_ids"] == "R1"
    assert first["student_count"] == "2"
    assert first["validation_feasible"] == "True"
    assert json.loads(first["configuration_json"])["algorithm"] == "DSATUR"

    allocation_path = export_allocations_csv(
        problem,
        run.timetable,
        tmp_path / "allocations.csv",
        algorithm=run.algorithm,
        configuration=configuration,
        validation_report=run.validation_report,
    )
    with allocation_path.open(encoding="utf-8", newline="") as formula:
        allocation_rows = list(csv.DictReader(formula))
    assert len(allocation_rows) == 2
    assert allocation_rows[0]["exam_id"] == "EX1"
    assert allocation_rows[0]["room_id"] == "R1"
    assert allocation_rows[0]["student_ids"] == "ST1;ST2"

    repeated = run_repeated_sa_experiments(
        problem,
        run.timetable,
        [1, 2],
        base_config=SimulatedAnnealingConfig(
            initial_temperature=10.0,
            minimum_temperature=0.1,
            cooling_rate=0.7,
            iterations_per_temperature=1,
            max_iterations=2,
            seed=0,
        ),
    )
    evaluations = list(repeated.metrics)
    serialized_rows = EvaluationService.compare(evaluations)
    evaluation_json_path = export_evaluation_json(
        serialized_rows,
        tmp_path / "evaluation.json",
        metadata={"experiment": "pipeline"},
    )
    evaluation_payload = json.loads(
        evaluation_json_path.read_text(encoding="utf-8")
    )
    assert len(evaluation_payload["evaluations"]) == 2
    assert evaluation_payload["metadata"] == {"experiment": "pipeline"}
    assert evaluation_payload["evaluations"][0]["algorithm"] == "DSATUR+SA"

    evaluation_csv_path = export_evaluation_csv(
        evaluations,
        tmp_path / "evaluation.csv",
        metadata={"experiment": "pipeline"},
    )
    with evaluation_csv_path.open(encoding="utf-8", newline="") as formula:
        evaluation_rows = list(csv.DictReader(formula))
    assert len(evaluation_rows) == 2
    assert "objective_total" in evaluation_rows[0]
    assert "metadata_json" in evaluation_rows[0]
    assert json.loads(evaluation_rows[0]["metadata_json"]) == {
        "experiment": "pipeline"
    }
