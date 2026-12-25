from dataclasses import replace
from datetime import datetime, time

import pytest

from scheduler.constraints.feasibility_checker import FeasibilityChecker
from scheduler.domain.enums import SharingDecision
from scheduler.domain.models import DateTimeInterval, TimePeriod
from scheduler.domain.policies import (
    AllowAllRoomSharingPolicy,
    AllowedPairsRoomSharingPolicy,
    DenyAllRoomSharingPolicy,
    RoomSharingResult,
)
from scheduler.domain.timetable import RoomAllocation, Timetable
from scheduler.preparation.problem_builder import build_scheduling_problem
from scheduler.validation import ScheduleValidator, validate_timetable
from tests.helpers import basic_problem, exam, make_dataset, room, student


class _PairOnlyRoomSharingPolicy:
    @property
    def name(self) -> str:
        return "pair-only"

    def evaluate(self, room_id, allocations):
        if len(allocations) == 2:
            return RoomSharingResult(
                decision=SharingDecision.ALLOWED,
                reason="Only one overlapping pair is present.",
                policy_name=self.name,
            )
        return RoomSharingResult(
            decision=SharingDecision.DENIED,
            reason="More than one overlapping pair is present.",
            policy_name=self.name,
        )


class _AllowFirstPairRoomSharingPolicy:
    @property
    def name(self) -> str:
        return "allow-first-pair"

    def evaluate(self, room_id, allocations):
        if {view.exam_id for view in allocations} == {"EX1", "EX2"}:
            return RoomSharingResult(
                decision=SharingDecision.ALLOWED,
                reason="First overlapping pair is allowed.",
                policy_name=self.name,
            )
        return RoomSharingResult(
            decision=SharingDecision.DENIED,
            reason="Only the first overlapping pair is allowed.",
            policy_name=self.name,
        )


def four_exam_shared_room_case():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[
                exam("EX1"),
                exam("EX2"),
                exam("EX3"),
                exam("EX4"),
            ],
            rooms=[room("R1", 20)],
            students=[
                student("ST1", ["EX1"]),
                student("ST2", ["EX2"]),
                student("ST3", ["EX3"]),
                student("ST4", ["EX4"]),
            ],
        )
    )
    timetable = Timetable(
        assignments={
            "EX1": "TS1",
            "EX2": "TS1",
            "EX3": "TS2",
            "EX4": "TS2",
        },
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1",)),
            ),
            "EX2": (
                RoomAllocation(room_id="R1", student_ids=("ST2",)),
            ),
            "EX3": (
                RoomAllocation(room_id="R1", student_ids=("ST3",)),
            ),
            "EX4": (
                RoomAllocation(room_id="R1", student_ids=("ST4",)),
            ),
        },
    )
    return problem, timetable


def valid_timetable() -> Timetable:
    return Timetable(
        assignments={"EX1": "TS1", "EX2": "TS3"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1", "ST2")),
            ),
            "EX2": (
                RoomAllocation(room_id="R1", student_ids=("ST1", "ST3")),
            ),
        },
    )


def violation_codes(problem, timetable, **kwargs) -> set[str]:
    report = validate_timetable(problem, timetable, **kwargs)
    return {violation.code for violation in report.violations}


def test_validator_detects_h1_missing_examination_assignment():
    problem = basic_problem()
    timetable = valid_timetable().model_copy(
        update={
            "assignments": {"EX2": "TS3"},
            "allocations": {"EX2": valid_timetable().allocations["EX2"]},
        }
    )
    assert "H1" in violation_codes(problem, timetable)


def test_validator_detects_h2_cohort_synchronization_corruption():
    problem = basic_problem()
    corrupted_cohort_index = replace(
        problem.cohort_index,
        cohort_to_examinations={},
    )
    corrupted_problem = replace(
        problem,
        cohort_index=corrupted_cohort_index,
    )
    report = validate_timetable(corrupted_problem, valid_timetable())
    assert "H2" in {violation.code for violation in report.violations}


def test_validator_detects_h3_student_overlap():
    problem = basic_problem()
    timetable = valid_timetable().model_copy(
        update={"assignments": {"EX1": "TS1", "EX2": "TS1"}}
    )
    assert "H3" in violation_codes(
        problem,
        timetable,
        sharing_policy=AllowAllRoomSharingPolicy(),
    )


def test_validator_detects_h4_short_break():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1"), exam("EX2")],
            rooms=[room("R1", 10)],
            students=[
                student("ST1", ["EX1", "EX2"]),
                student("ST2", ["EX1"]),
                student("ST3", ["EX2"]),
            ],
            periods=[
                TimePeriod(
                    id="P1",
                    name="Morning",
                    start_time=time(9, 0),
                    end_time=time(12, 0),
                ),
                TimePeriod(
                    id="P2",
                    name="Afternoon",
                    start_time=time(12, 0),
                    end_time=time(15, 0),
                ),
            ],
        )
    )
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
    assert "H4" in violation_codes(problem, timetable)


def test_validator_detects_h5_unallocated_enrolled_student():
    problem = basic_problem()
    timetable = valid_timetable().model_copy(
        update={
            "allocations": {
                "EX1": (
                    RoomAllocation(room_id="R1", student_ids=("ST1",)),
                ),
                "EX2": valid_timetable().allocations["EX2"],
            }
        }
    )
    assert "H5" in violation_codes(problem, timetable)


def test_validator_detects_h6_usable_capacity_excess():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1")],
            rooms=[room("R1", 4)],
            students=[
                student("ST1", ["EX1"]),
                student("ST2", ["EX1"]),
                student("ST3", ["EX1"]),
            ],
        ),
        capacity_factor=0.5,
    )
    timetable = Timetable(
        assignments={"EX1": "TS1"},
        allocations={
            "EX1": (
                RoomAllocation(
                    room_id="R1",
                    student_ids=("ST1", "ST2", "ST3"),
                ),
            )
        },
    )
    assert "H6" in violation_codes(problem, timetable)


def test_validator_detects_h7_shared_room_policy_decisions():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1"), exam("EX2")],
            rooms=[room("R1", 10)],
            students=[
                student("ST1", ["EX1"]),
                student("ST2", ["EX2"]),
            ],
        )
    )
    timetable = Timetable(
        assignments={"EX1": "TS1", "EX2": "TS1"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1",)),
            ),
            "EX2": (
                RoomAllocation(room_id="R1", student_ids=("ST2",)),
            ),
        },
    )
    unverified = validate_timetable(problem, timetable)
    h7 = [v for v in unverified.violations if v.code == "H7"]
    assert len(h7) == 1
    assert h7[0].unverified
    assert unverified.policy_status == "UNVERIFIED"

    denied = validate_timetable(
        problem,
        timetable,
        sharing_policy=DenyAllRoomSharingPolicy(),
    )
    denied_h7 = [v for v in denied.violations if v.code == "H7"]
    assert len(denied_h7) == 1
    assert not denied_h7[0].unverified
    assert denied.policy_status == "DENIED"

    allowed = validate_timetable(
        problem,
        timetable,
        sharing_policy=AllowAllRoomSharingPolicy(),
    )
    assert "H7" not in {v.code for v in allowed.violations}
    assert allowed.policy_status == "ALLOWED"


def test_validator_detects_h8_incomplete_room_availability_coverage():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1")],
            rooms=[
                room(
                    "R1",
                    10,
                    [
                        DateTimeInterval(
                            start_at=datetime(2027, 1, 10, 9, 0),
                            end_at=datetime(2027, 1, 10, 10, 0),
                        )
                    ],
                )
            ],
            students=[student("ST1", ["EX1"])],
        )
    )
    timetable = Timetable(
        assignments={"EX1": "TS1"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1",)),
            )
        },
    )
    assert "H8" in violation_codes(problem, timetable)


def test_validator_detects_h9_duration_exceeding_timeslot():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1", duration_minutes=300)],
            rooms=[room("R1", 10)],
            students=[student("ST1", ["EX1"])],
        )
    )
    timetable = Timetable(
        assignments={"EX1": "TS1"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1",)),
            )
        },
    )
    assert "H9" in violation_codes(problem, timetable)


def test_validator_detects_h10_ineligible_timeslot():
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1", eligible_timeslot_ids=["TS2"])],
            rooms=[room("R1", 10)],
            students=[student("ST1", ["EX1"])],
        )
    )
    timetable = Timetable(
        assignments={"EX1": "TS1"},
        allocations={
            "EX1": (
                RoomAllocation(room_id="R1", student_ids=("ST1",)),
            )
        },
    )
    assert "H10" in violation_codes(problem, timetable)


def test_validator_detects_h11_student_repeated_across_allocations():
    problem = basic_problem()
    timetable = valid_timetable().model_copy(
        update={
            "allocations": {
                "EX1": (
                    RoomAllocation(
                        room_id="R1",
                        student_ids=("ST1", "ST2"),
                    ),
                    RoomAllocation(room_id="R1", student_ids=("ST1",)),
                ),
                "EX2": valid_timetable().allocations["EX2"],
            }
        }
    )
    assert "H11" in violation_codes(problem, timetable)


def test_validator_detects_h12_partial_assignment():
    problem = basic_problem()
    timetable = valid_timetable().model_copy(
        update={
            "assignments": {"EX1": "TS1"},
            "allocations": {"EX1": valid_timetable().allocations["EX1"]},
        }
    )
    assert "H12" in violation_codes(problem, timetable)


def test_validator_detects_h13_unknown_room_reference():
    problem = basic_problem()
    timetable = valid_timetable().model_copy(
        update={
            "allocations": {
                "EX1": (
                    RoomAllocation(
                        room_id="R_UNKNOWN",
                        student_ids=("ST1", "ST2"),
                    ),
                ),
                "EX2": valid_timetable().allocations["EX2"],
            }
        }
    )
    assert "H13" in violation_codes(problem, timetable)


def test_validator_detects_h14_allocations_for_non_enrolled_student():
    problem = basic_problem()
    timetable = valid_timetable().model_copy(
        update={
            "allocations": {
                "EX1": (
                    RoomAllocation(
                        room_id="R1",
                        student_ids=("ST1", "ST2", "ST3"),
                    ),
                ),
                "EX2": valid_timetable().allocations["EX2"],
            }
        }
    )
    assert "H14" in violation_codes(problem, timetable)


def test_validator_detects_h14_allocations_for_unscheduled_examination():
    problem = basic_problem()
    timetable = valid_timetable().model_copy(
        update={
            "assignments": {"EX1": "TS1"},
            "allocations": {
                "EX1": valid_timetable().allocations["EX1"],
                "EX2": valid_timetable().allocations["EX2"],
            },
        }
    )
    assert "H14" in violation_codes(problem, timetable)


def test_validator_accepts_valid_timetable_without_policy_when_unneeded():
    problem = basic_problem()
    report = validate_timetable(problem, valid_timetable())
    assert report.feasible
    assert report.checked_examinations == 2
    assert report.checked_allocations == 2
    assert report.checked_policy_cases == 0
    assert report.policy_status == "NOT_REQUIRED"


def test_custom_policy_is_evaluated_per_disconnected_overlap_component():
    problem, timetable = four_exam_shared_room_case()
    policy = _PairOnlyRoomSharingPolicy()

    report = validate_timetable(
        problem,
        timetable,
        sharing_policy=policy,
    )
    checker_violations = FeasibilityChecker(
        problem,
        sharing_policy=policy,
    ).check_schedule(timetable.assignments, timetable.allocations)

    assert "H7" not in {violation.code for violation in report.violations}
    assert "H7" not in {
        violation.code for violation in checker_violations
    }
    assert report.checked_policy_cases == 2


def test_custom_policy_denial_reports_only_affected_component():
    problem, timetable = four_exam_shared_room_case()
    policy = _AllowFirstPairRoomSharingPolicy()

    report = validate_timetable(
        problem,
        timetable,
        sharing_policy=policy,
    )
    checker_violations = FeasibilityChecker(
        problem,
        sharing_policy=policy,
    ).check_schedule(timetable.assignments, timetable.allocations)

    validator_h7 = [
        violation for violation in report.violations if violation.code == "H7"
    ]
    checker_h7 = [
        violation
        for violation in checker_violations
        if violation.code == "H7"
    ]
    assert len(validator_h7) == 1
    assert validator_h7[0].entities == ("R1", "EX3", "EX4")
    assert len(checker_h7) == 1
    assert checker_h7[0].entities == ("R1", "EX3", "EX4")
    assert report.checked_policy_cases == 2


def test_allowed_pairs_policy_normalizes_unsorted_pairs():
    policy = AllowedPairsRoomSharingPolicy(
        frozenset({("EX2", "EX1")})
    )
    assert policy.allowed_pairs == frozenset({("EX1", "EX2")})


def test_allowed_pairs_policy_rejects_self_pair_and_malformed_pairs():
    with pytest.raises(ValueError, match="same examination twice"):
        AllowedPairsRoomSharingPolicy(frozenset({("EX1", "EX1")}))
    with pytest.raises(ValueError, match="exactly two"):
        AllowedPairsRoomSharingPolicy(frozenset({("EX1",)}))  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="non-empty"):
        AllowedPairsRoomSharingPolicy(frozenset({("EX1", " ")}))


def test_validator_rejects_nan_capacity_factor():
    problem = basic_problem()
    with pytest.raises(ValueError, match="capacity_factor"):
        ScheduleValidator(problem, capacity_factor=float("nan"))


def test_validator_rejects_negative_min_break_minutes():
    problem = basic_problem()
    with pytest.raises(ValueError, match="min_break_minutes"):
        ScheduleValidator(problem, min_break_minutes=-1)
