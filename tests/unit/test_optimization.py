from datetime import date
from random import Random

import pytest

from scheduler.algorithms import run_dsatur
from scheduler.allocation import RoomAllocator
from scheduler.constraints import FeasibilityChecker
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.models import (
    Department,
    Room,
    Section,
    TimePeriod,
    Timeslot,
)
from scheduler.domain.policies import AllowAllRoomSharingPolicy
from scheduler.domain.timetable import RoomAllocation, Timetable
from scheduler.optimization import (
    Move,
    MoveType,
    Neighborhood,
    ObjectiveConfig,
    ObjectiveWeights,
    SimulatedAnnealingConfig,
    SimulatedAnnealingOptimizer,
    accept_delta,
    acceptance_probability,
    compute_compactness_cost,
    compute_convenience_cost,
    compute_fragmentation_cost,
    compute_utilization_cost,
    evaluate_objective,
    run_simulated_annealing,
)
from scheduler.preparation import build_scheduling_problem
from scheduler.scheduling.schedule_state import ScheduleState
from scheduler.validation import validate_timetable
from tests.helpers import (
    basic_dataset,
    basic_problem,
    exam,
    make_dataset,
    room,
    student,
)


def test_acceptance_probability_and_metropolis_decisions():
    assert acceptance_probability(-1.0, 10.0) == 1.0
    assert acceptance_probability(0.0, 10.0) == 1.0
    assert acceptance_probability(10.0, 10.0) == pytest.approx(
        0.36787944117144233
    )
    assert accept_delta(-5.0, 1.0, Random(0)) is True
    assert accept_delta(1000.0, 0.001, Random(0)) is False
    with pytest.raises(ValueError):
        acceptance_probability(1.0, 0.0)
    with pytest.raises(ValueError):
        acceptance_probability(float("inf"), 1.0)


def test_objective_components_on_basic_schedule():
    problem = basic_problem()
    assignments = {"EX1": "TS1", "EX2": "TS2"}
    allocations = {
        "EX1": (RoomAllocation(room_id="R1", student_ids=("ST1", "ST2")),),
        "EX2": (RoomAllocation(room_id="R1", student_ids=("ST1", "ST3")),),
    }
    utilization_cost, utilization_ratio = compute_utilization_cost(
        problem, assignments, allocations
    )
    assert utilization_ratio == pytest.approx(0.4)
    assert utilization_cost == pytest.approx(0.6)
    assert compute_fragmentation_cost(problem, assignments, allocations) == 0.0
    objective = evaluate_objective(
        problem,
        assignments,
        allocations,
        ObjectiveConfig(),
    )
    assert objective.fairness == pytest.approx(0.0)
    assert objective.utilization == pytest.approx(0.6)
    assert objective.fragmentation == pytest.approx(0.0)
    assert objective.convenience == pytest.approx(0.0)
    assert objective.compactness == pytest.approx(1.0)
    assert objective.total == pytest.approx(1.6)
    assert objective.Cf == objective.fairness
    assert objective.Cu == objective.utilization
    assert objective.Cr == objective.fragmentation
    assert objective.Cs == objective.convenience
    assert objective.Cc == objective.compactness


def test_convenience_penalizes_heavy_and_gappy_days():
    problem = basic_problem()
    config = ObjectiveConfig(
        max_exams_per_student_per_day=1,
        same_day_gap_threshold_minutes=30,
    )
    daylight = compute_convenience_cost(
        problem,
        {"EX1": "TS1", "EX2": "TS2"},
        config,
    )
    assert daylight == pytest.approx(2.5)
    spaced = compute_convenience_cost(
        problem,
        {"EX1": "TS1", "EX2": "TS3"},
        config,
    )
    assert spaced == pytest.approx(0.0)


def test_fairness_measures_cohort_position_variance():
    from scheduler.evaluation.fairness import evaluate_cohort_fairness

    dataset = make_dataset(
        examinations=[
            exam("EX1", department_id="D1"),
            exam("EX2", department_id="D2"),
        ],
        rooms=[room("R1", 10)],
        students=[
            student("ST1", ["EX1"], "SEC1"),
            student("ST2", ["EX2"], "SEC2"),
        ],
        sections=[
            Section(id="SEC1", name="D1", department_id="D1", academic_year=1),
            Section(id="SEC2", name="D2", department_id="D2", academic_year=1),
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 11), period_id="P1"),
        ],
    )
    dataset = dataset.model_copy(
        update={
            "departments": [
                Department(id="D1", name="Department 1"),
                Department(id="D2", name="Department 2"),
            ]
        }
    )
    problem = build_scheduling_problem(dataset)
    result = evaluate_cohort_fairness(
        problem,
        {"EX1": "TS1", "EX2": "TS2"},
        "timeslot",
    )
    assert result.round_count == 2
    assert result.value == pytest.approx(0.25)
    assert result.cohort_mean_positions == {("D1", 1): 0.0, ("D2", 1): 1.0}


def test_fragmentation_penalty_above_minimum_rooms():
    dataset = make_dataset(
        examinations=[exam("EX1")],
        rooms=[room("R1", 4), room("R2", 4), room("R3", 4)],
        students=[
            student(f"S{index}", ["EX1"])
            for index in range(1, 5)
        ],
    )
    problem = build_scheduling_problem(dataset, capacity_factor=0.5)
    allocations = {
        "EX1": (
            RoomAllocation(room_id="R1", student_ids=("S1",)),
            RoomAllocation(room_id="R2", student_ids=("S2",)),
            RoomAllocation(room_id="R3", student_ids=("S3", "S4")),
        )
    }
    assert compute_fragmentation_cost(problem, {"EX1": "TS1"}, allocations) == 1.0
    compact = {
        "EX1": (
            RoomAllocation(room_id="R1", student_ids=("S1", "S2")),
            RoomAllocation(room_id="R2", student_ids=("S3", "S4")),
        )
    }
    assert compute_fragmentation_cost(problem, {"EX1": "TS1"}, compact) == 0.0


def test_compactness_counts_used_timeslots_days_and_span():
    problem = basic_problem()
    assert compute_compactness_cost(
        problem,
        {"EX1": "TS1", "EX2": "TS2"},
        ObjectiveConfig(),
    ) == pytest.approx(1.0)
    assert compute_compactness_cost(
        problem,
        {"EX1": "TS1", "EX2": "TS3"},
        ObjectiveConfig(),
    ) == pytest.approx(2.0)
    with pytest.raises(ValueError):
        ObjectiveConfig(weights=ObjectiveWeights(fairness=-1.0))
    with pytest.raises(ValueError):
        ObjectiveConfig(fairness_round_unit="week")


def test_neighborhood_rejects_infeasible_moves_without_mutating_state():
    problem = basic_problem()
    result = run_dsatur(problem)
    state = ScheduleState.from_timetable(problem, result.timetable)
    before = state.to_timetable(status=SchedulingStatus.SCHEDULED)
    checker = FeasibilityChecker(problem)
    allocator = RoomAllocator(problem)
    neighborhood = Neighborhood(problem, checker, allocator)
    move = Move(
        move_type=MoveType.ROOM_COMBINATION_CHANGE,
        exam_id="EX1",
        target_timeslot_id=state.assignments["EX1"],
        excluded_room_ids=frozenset({"R1"}),
    )
    outcome = neighborhood.apply(state, move)
    assert not outcome.feasible
    assert outcome.state is None
    assert "No feasible" in outcome.reason or outcome.reason
    assert state.to_timetable(status=SchedulingStatus.SCHEDULED) == before

    invalid_move = Move(
        move_type=MoveType.TIMESLOT_CHANGE,
        exam_id="EX1",
        target_timeslot_id="TS2",
    )
    eligible_problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1", eligible_timeslot_ids=["TS1"])],
            rooms=[room("R1", 10)],
            students=[student("ST1", ["EX1"])],
        )
    )
    eligible_result = run_dsatur(eligible_problem)
    eligible_state = ScheduleState.from_timetable(
        eligible_problem, eligible_result.timetable
    )
    outcome = Neighborhood(
        eligible_problem,
        FeasibilityChecker(eligible_problem),
        RoomAllocator(eligible_problem),
    ).apply(eligible_state, invalid_move)
    assert not outcome.feasible
    assert eligible_state.assignments["EX1"] == "TS1"


def test_neighborhood_propose_is_seeded_and_returns_applicable_move():
    problem = basic_problem()
    result = run_dsatur(problem)
    state = ScheduleState.from_timetable(problem, result.timetable)
    neighborhood = Neighborhood(
        problem,
        FeasibilityChecker(problem),
        RoomAllocator(problem),
    )
    first = neighborhood.propose(state, Random(42))
    second = neighborhood.propose(state, Random(42))
    assert first == second
    assert first is not None
    before = state.to_timetable(status=SchedulingStatus.SCHEDULED)
    outcome = neighborhood.apply(state, first)
    if outcome.feasible:
        assert outcome.state is not None
        assert validate_timetable(
            problem,
            outcome.state.to_timetable(status=SchedulingStatus.SCHEDULED),
        ).feasible
    else:
        assert outcome.state is None
    assert state.to_timetable(status=SchedulingStatus.SCHEDULED) == before


def test_simulated_annealing_is_reproducible_and_valid():
    problem = basic_problem()
    initial = run_dsatur(problem).timetable
    config = SimulatedAnnealingConfig(
        initial_temperature=20.0,
        minimum_temperature=0.1,
        cooling_rate=0.7,
        iterations_per_temperature=2,
        max_iterations=8,
        seed=11,
    )
    first = run_simulated_annealing(problem, initial, config)
    second = SimulatedAnnealingOptimizer(
        problem,
        initial_timetable=initial,
        config=config,
    ).optimize()
    for result in (first, second):
        assert result.status is SchedulingStatus.SCHEDULED
        assert result.ok
        assert result.best_cost <= result.initial_cost
        assert result.best_cost <= result.final_cost
        assert result.iterations == 8
        assert len(result.history) == 8
        assert result.initial_timetable == initial
        assert validate_timetable(problem, result.timetable).feasible
    assert first.timetable == second.timetable
    assert first.history == second.history
    assert first.statistics.move_counts == second.statistics.move_counts
    assert first.final_cost == pytest.approx(second.final_cost)


def test_simulated_annealing_requires_valid_initial_timetable():
    problem = basic_problem()
    initial = run_dsatur(problem).timetable
    invalid = initial.model_copy(
        update={"assignments": {"EX1": "TS1"}, "allocations": {"EX1": initial.allocations["EX1"]}}
    )
    config = SimulatedAnnealingConfig(
        initial_temperature=10.0,
        minimum_temperature=0.1,
        cooling_rate=0.8,
        iterations_per_temperature=1,
        max_iterations=2,
        seed=1,
    )
    result = run_simulated_annealing(problem, invalid, config)
    assert result.status is SchedulingStatus.INVALID_INPUT
    assert result.reason_code == "INVALID_INITIAL_TIMETABLE"
    assert result.timetable == invalid
    assert result.current_timetable == invalid
    assert result.validation_report is not None
    assert not result.validation_report.feasible

    not_scheduled = Timetable(
        status=SchedulingStatus.INFEASIBLE,
        assignments=initial.assignments,
        allocations=initial.allocations,
    )
    result = run_simulated_annealing(problem, not_scheduled, config)
    assert result.status is SchedulingStatus.INVALID_INPUT
    assert result.reason_code == "INITIAL_TIMETABLE_NOT_SCHEDULED"


def test_simulated_annealing_rejects_unverified_initial_policy():
    sections = [
        Section(id="SEC1", name="A", department_id="D1", academic_year=1),
        Section(id="SEC2", name="B", department_id="D1", academic_year=1),
    ]
    problem = build_scheduling_problem(
        make_dataset(
            examinations=[exam("EX1"), exam("EX2")],
            rooms=[room("R1", 20)],
            students=[
                student("S1", ["EX1"], "SEC1"),
                student("S2", ["EX2"], "SEC2"),
            ],
            sections=sections,
            timeslots=[Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1")],
        )
    )
    initial = run_dsatur(
        problem, sharing_policy=AllowAllRoomSharingPolicy()
    ).timetable
    config = SimulatedAnnealingConfig(
        initial_temperature=10.0,
        minimum_temperature=0.1,
        cooling_rate=0.8,
        iterations_per_temperature=1,
        max_iterations=2,
        seed=1,
    )
    result = run_simulated_annealing(problem, initial, config)
    assert result.status is SchedulingStatus.INVALID_INPUT
    assert result.reason_code == "INITIAL_TIMETABLE_POLICY_UNVERIFIED"
    assert result.timetable == initial
