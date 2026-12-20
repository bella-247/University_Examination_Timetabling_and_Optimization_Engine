from scheduler.algorithms import run_dsatur
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.policies import EnrollmentPolicy
from scheduler.domain.timetable import RoomAllocation, Timetable
from scheduler.evaluation import evaluate_schedule
from scheduler.optimization.objective import ObjectiveConfig
from scheduler.preparation.problem_builder import build_scheduling_problem
from scheduler.services import DatasetService
from scheduler.ui.formatting import evaluation_row, timetable_dataframe
from scheduler.validation import validate_timetable
from tests.helpers import basic_problem, exam, make_dataset, room, student


def test_official_enrollment_policy_rejects_cross_cohort_enrollment():
    policy = EnrollmentPolicy()
    assert policy.status == "OFFICIAL_CROSS_COHORT_REJECTED"
    assert policy.allows(("D1", 1), ("D1", 1))
    assert not policy.allows(("D1", 1), ("D2", 1))


def test_zero_enrollment_examinations_are_scheduled_and_reported():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 10)],
        students=[student("ST1", ["EX1"])],
    )
    problem = build_scheduling_problem(dataset)
    result = run_dsatur(problem)
    assert result.status is SchedulingStatus.SCHEDULED
    assert result.timetable.assignments["EX2"]
    assert result.timetable.allocations.get("EX2", ()) == ()
    validation = validate_timetable(problem, result.timetable)
    assert validation.feasible

    metrics = evaluate_schedule(problem, result.timetable)
    assert metrics.zero_enrollment_examinations == 1
    assert metrics.zero_enrollment_exam_ids == ("EX2",)
    assert metrics.as_dict()["zero_enrollment_exam_ids"] == ["EX2"]
    assert metrics.as_dict()["zero_enrollment_examinations"] == 1
    assert evaluation_row(metrics)["Zero Enrollment"] == 1
    assert DatasetService.summarize(dataset)["zero_enrollment_examinations"] == 1

    frame = timetable_dataframe(problem, result.timetable)
    row = frame.loc[frame["Exam ID"] == "EX2"].iloc[0]
    assert row["Status"] == "Scheduled"
    assert row["Students"] == 0


def test_soft_convenience_thresholds_do_not_change_hard_feasibility():
    problem = basic_problem()
    timetable = Timetable(
        assignments={"EX1": "TS1", "EX2": "TS2"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1", "ST2")),
            ),
            "EX2": (
                RoomAllocation(room_id="R1", student_ids=("ST1", "ST3")),
            ),
        },
    )
    config = ObjectiveConfig(
        max_exams_per_student_per_day=1,
        same_day_gap_threshold_minutes=30,
    )
    assert validate_timetable(problem, timetable).feasible
    metrics = evaluate_schedule(
        problem,
        timetable,
        objective_config=config,
    )
    assert metrics.feasible
    assert metrics.convenience > 0.0
    assert metrics.hard_violation_count == 0
