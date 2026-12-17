# 12. Risks, Limitations, and Future Work

## 12.1 Combinatorial Complexity

Examination timetabling is a computationally difficult combinatorial optimization problem.

The number of possible assignments can grow rapidly with the number of examinations, timeslots, and rooms.

### Mitigation

- Use graph-based heuristics.
- Use bounded backtracking.
- Use configurable search limits.
- Measure search effort and runtime.
- Avoid claiming optimality without proof.

## 12.2 DSatur Limitations

DSatur is a heuristic.

It is not guaranteed to find a feasible timetable whenever one exists.

Bounded backtracking improves its ability to explore alternatives but may require substantial computation.

### Mitigation

- Use a meaningful variable-selection heuristic.
- Order candidate assignments carefully.
- Track search nodes.
- Distinguish search-limit exhaustion from proven infeasibility.

## 12.3 Simulated Annealing Limitations

Simulated Annealing does not guarantee a globally optimal solution.

Its performance depends on:

- Initial timetable quality.
- Neighborhood design.
- Temperature schedule.
- Acceptance behavior.
- Objective-function weights.
- Random seed.

### Mitigation

- Run multiple seeds.
- Preserve the best feasible solution.
- Record optimization history.
- Experiment with parameter settings.
- Compare results against the initial DSatur timetable.

## 12.4 Feasible Neighborhood Limitations

The initial optimizer rejects all infeasible candidate moves.

This preserves feasibility, but it may disconnect the feasible search space.

Two valid timetables may exist without a sequence of valid single-exam moves or swaps connecting them.

### Mitigation and Future Investigation

Potential future improvements include:

- Larger neighborhood operations.
- Multi-examination reassignment.
- Carefully designed repair operators.
- Temporary infeasibility with explicit penalties and repair.

These approaches are outside the initial implementation unless the current strategy proves insufficient.

## 12.5 Objective-Function Limitations

The initial soft constraints and weights represent a simplified scheduling policy.

Real institutions may have additional preferences, such as:

- Avoiding early-morning examinations.
- Avoiding late-day examinations.
- Considering examination importance.
- Accounting for student accessibility requirements.
- Balancing invigilator workloads.

### Mitigation

Keep objective weights and thresholds configurable.

Investigate alternative weights through sensitivity experiments.

Do not claim that the initial objective function represents every university's scheduling policy.

## 12.6 Room Allocation Limitations

The initial version assigns exactly one room to each examination.

An examination whose enrollment exceeds every room's capacity cannot be scheduled under this assumption.

### Future Improvement

Support splitting examinations across multiple rooms, including the additional constraints required to coordinate students, rooms, and examination administration.

## 12.7 Data Quality Risks

Incorrect enrollment data, missing rooms, or invalid timeslots can lead to misleading scheduling results.

### Mitigation

- Validate input data before scheduling.
- Report meaningful errors.
- Maintain one authoritative enrollment representation.
- Independently validate generated timetables.

## 12.8 Performance Risks

Backtracking may become expensive for difficult scheduling instances.

Repeated SA experiments can also increase total execution time.

### Mitigation

- Use configurable search and iteration limits.
- Measure runtime.
- Optimize data structures only after profiling.
- Provide clear execution status.

## 12.9 Future Enhancements

Potential future capabilities include:

1. Multiple rooms per examination.
2. Advanced room allocation.
3. Additional graph-coloring heuristics.
4. Tabu Search.
5. Genetic Algorithms.
6. More sophisticated SA neighborhoods.
7. Additional student-centered soft constraints.
8. Benchmark dataset integration.
9. Persistent scheduling history.
10. React and TypeScript frontend.
11. FastAPI backend.
12. Multi-user scheduling and approval workflows.

## 12.10 Scope Control

Future enhancements must not be treated as initial requirements.

Any expansion of the project must be evaluated against:

- Academic objectives.
- Implementation complexity.
- Testing requirements.
- Performance implications.
- Available development time.

The initial priority remains a correct, testable, reproducible examination timetabling and optimization system.