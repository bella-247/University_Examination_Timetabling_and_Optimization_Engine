from datetime import date
from itertools import product

from scheduler.algorithms.dsatur import DSaturScheduler
from scheduler.domain.enums import SchedulingStatus
from scheduler.domain.models import Section, Timeslot
from scheduler.domain.policies import DenyAllRoomSharingPolicy
from scheduler.domain.timetable import RoomAllocation, Timetable
from scheduler.optimization.objective import ObjectiveConfig, evaluate_objective
from scheduler.optimization.simulated_annealing import (
    SimulatedAnnealingConfig,
    run_simulated_annealing,
)
from scheduler.preparation.problem_builder import build_scheduling_problem
from scheduler.validation.schedule_validator import validate_timetable
from tests.helpers import exam, make_dataset, room, student


def _enumerate_feasible_timetables(problem, sharing_policy, min_break_minutes=120):
    """Independent brute-force oracle for tiny instances."""
    exams = sorted(problem.dataset.examinations, key=lambda e: e.id)
    timeslots = sorted(problem.dataset.timeslots, key=lambda t: t.id)
    rooms = sorted(problem.dataset.rooms, key=lambda r: r.id)
    enrolled = {
        e.id: sorted(s.id for s in problem.dataset.students if e.id in s.exam_ids)
        for e in exams
    }

    feasible: list[Timetable] = []
    # Assign each exam to a timeslot and each student to a room.
    for slot_choice in product(timeslots, repeat=len(exams)):
        assignments = {e.id: t.id for e, t in zip(exams, slot_choice)}
        per_exam_room_choices = [
            list(product(rooms, repeat=len(enrolled[e.id])))
            for e in exams
        ]
        for room_choices in product(*per_exam_room_choices):
            allocations = {}
            for e, r_tuple in zip(exams, room_choices):
                grouped: dict[str, list[str]] = {}
                for sid, r in zip(enrolled[e.id], r_tuple):
                    grouped.setdefault(r.id, []).append(sid)
                allocations[e.id] = tuple(
                    RoomAllocation(room_id=rid, student_ids=tuple(sids))
                    for rid, sids in sorted(grouped.items())
                )
            tt = Timetable(
                status=SchedulingStatus.SCHEDULED,
                assignments=assignments,
                allocations=allocations,
            )
            if validate_timetable(
                problem,
                tt,
                sharing_policy=sharing_policy,
                min_break_minutes=min_break_minutes,
            ).feasible:
                feasible.append(tt)
    return feasible


def _tiny_feasible_problem():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 4), room("R2", 4)],  # usable 2 each
        students=[
            student("S1", ["EX1"], "SEC1"),
            student("S2", ["EX1"], "SEC1"),
            student("S3", ["EX2"], "SEC2"),
            student("S4", ["EX2"], "SEC2"),
        ],
        sections=[
            Section(id="SEC1", name="A", department_id="D1", academic_year=1),
            Section(id="SEC2", name="B", department_id="D1", academic_year=1),
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
            Timeslot(id="TS2", date=date(2027, 1, 11), period_id="P1"),
        ],
    )
    return build_scheduling_problem(dataset, capacity_factor=0.5)


def _tiny_infeasible_problem():
    dataset = make_dataset(
        examinations=[exam("EX1"), exam("EX2")],
        rooms=[room("R1", 4)],  # usable 2
        students=[
            student("S1", ["EX1", "EX2"], "SEC1"),
            student("S2", ["EX1", "EX2"], "SEC1"),
        ],
        sections=[
            Section(id="SEC1", name="A", department_id="D1", academic_year=1),
        ],
        timeslots=[
            Timeslot(id="TS1", date=date(2027, 1, 10), period_id="P1"),
        ],
    )
    return build_scheduling_problem(dataset, capacity_factor=0.5)


def test_oracle_matches_dsatur_on_feasible_instance_and_checks_optimum():
    problem = _tiny_feasible_problem()
    policy = DenyAllRoomSharingPolicy()
    oracle_solutions = _enumerate_feasible_timetables(problem, policy)
    assert oracle_solutions

    obj_config = ObjectiveConfig()
    true_optimum = min(
        evaluate_objective(problem, tt.assignments, tt.allocations, obj_config).total
        for tt in oracle_solutions
    )

    result = DSaturScheduler(
        problem,
        sharing_policy=policy,
        objective_config=obj_config,
        max_room_alternatives=8,
    ).solve()
    assert result.status is SchedulingStatus.SCHEDULED
    assert validate_timetable(problem, result.timetable, sharing_policy=policy).feasible

    dsatur_cost = evaluate_objective(
        problem,
        result.timetable.assignments,
        result.timetable.allocations,
        obj_config,
    ).total
    assert dsatur_cost >= true_optimum - 1e-9

    sa_result = run_simulated_annealing(
        problem,
        result.timetable,
        config=SimulatedAnnealingConfig(
            initial_temperature=10.0,
            minimum_temperature=0.1,
            cooling_rate=0.8,
            iterations_per_temperature=2,
            max_iterations=10,
            seed=0,
        ),
        sharing_policy=policy,
        objective_config=obj_config,
    )
    assert sa_result.ok
    assert validate_timetable(problem, sa_result.timetable, sharing_policy=policy).feasible
    assert sa_result.best_cost >= true_optimum - 1e-9
    assert sa_result.best_cost <= dsatur_cost + 1e-9


def test_oracle_matches_dsatur_on_infeasible_instance():
    problem = _tiny_infeasible_problem()
    policy = DenyAllRoomSharingPolicy()
    oracle_solutions = _enumerate_feasible_timetables(problem, policy)
    assert not oracle_solutions

    result = DSaturScheduler(
        problem,
        sharing_policy=policy,
        max_room_alternatives=8,
    ).solve()
    assert result.status is SchedulingStatus.INFEASIBLE
