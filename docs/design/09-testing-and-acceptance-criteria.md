# 9. Testing and Acceptance Criteria

## 9.1 Testing Objectives

Testing must establish that:

- Input data is validated correctly.
- Conflict relationships are constructed correctly.
- Scheduling algorithms respect hard constraints.
- Backtracking restores the correct state.
- The objective function calculates expected penalties.
- Simulated Annealing preserves feasibility.
- Evaluation results are consistent.
- Exported data is correct.

A successful execution alone does not establish algorithm correctness.

## 9.2 Unit Testing

Use pytest to test individual components.

### Input and Domain Models

Test:

- Valid dataset parsing.
- Missing attributes.
- Duplicate identifiers.
- Invalid references.
- Invalid durations.
- Invalid room capacities.
- Invalid timeslot definitions.
- Invalid enrollment relationships.

### Conflict Graph

Test:

- Correct vertex count.
- Correct edge count.
- Correct edge weights.
- Correct adjacency relationships.
- Correct degree calculations.
- Exams without conflicts.
- Exams sharing multiple students.

### First-Fit

Test:

- First feasible assignment.
- Examination conflict rejection.
- Room capacity enforcement.
- Room availability enforcement.
- Examination eligibility.
- Greedy failure without backtracking.

### DSatur

Test:

- Saturation-degree calculation.
- Highest saturation-degree selection.
- Degree tie-breaking.
- Identifier tie-breaking.
- Room-aware assignment.
- Candidate ordering.
- Backtracking.
- State rollback.
- Search-limit termination.
- Exhaustive infeasibility reporting.

### Objective Function

Test:

- Consecutive-exam penalties.
- Excessive-gap penalties.
- Daily examination-load penalties.
- Weighted objective cost.
- Zero-cost timetable.
- Configurable thresholds and weights.

### Simulated Annealing

Test:

- Better candidate acceptance.
- Worse candidate acceptance probability.
- Infeasible candidate rejection.
- Temperature reduction.
- Single-exam moves.
- Two-exam swaps.
- Best-solution preservation.
- Reproducibility with identical seeds.
- Zero-cost initial solution.
- Termination conditions.

### Independent Validator

Test each hard constraint separately.

Also test timetables containing multiple simultaneous violations.

The validator must report violations without relying on the algorithm that produced the timetable.

## 9.3 Integration Testing

Integration tests shall verify:

1. JSON loading followed by domain-model construction.
2. Domain-model construction followed by conflict graph generation.
3. First-Fit scheduling followed by independent validation.
4. DSatur scheduling followed by independent validation.
5. DSatur output followed by Simulated Annealing.
6. Optimized timetable followed by independent validation.
7. Evaluation followed by report generation.
8. Timetable export followed by reload and comparison.

## 9.4 Required Edge Cases

The test suite shall include:

1. No student conflicts.
2. All examinations mutually conflicting.
3. Multiple examinations sharing students.
4. Different examination durations.
5. Insufficient room capacity.
6. Room unavailable in a required timeslot.
7. Examination with restricted eligibility.
8. No feasible room for an examination.
9. More mutually conflicting examinations than usable timeslots.
10. A valid timetable requiring backtracking.
11. Search limit reached before a solution is found.
12. Invalid enrollment references.
13. Empty input dataset.
14. Malformed JSON.
15. Zero-cost initial timetable.
16. Simulated Annealing rejecting an infeasible candidate.
17. Simulated Annealing preserving its best solution.
18. Identical seeds producing reproducible results.

## 9.5 Acceptance Criteria

The initial implementation is accepted when:

- Supported JSON datasets can be loaded.
- Invalid datasets produce meaningful validation errors.
- Conflict graphs match manually verified examples.
- First-Fit behaves according to its specification.
- DSatur correctly calculates saturation degrees and applies tie-breaking.
- DSatur handles bounded backtracking correctly.
- Search exhaustion and search-limit outcomes are distinguished.
- The objective function matches manually calculated examples.
- Simulated Annealing does not introduce hard-constraint violations.
- The independent validator detects deliberately introduced violations.
- The best feasible SA solution is preserved.
- Algorithm comparison reports are generated correctly.
- Results can be displayed and exported.
- The automated test suite passes.

## 9.6 Testing Principles

- Test behavior rather than internal implementation details where practical.
- Use small hand-verifiable datasets for algorithm correctness.
- Use larger synthetic datasets for performance testing.
- Keep algorithm tests independent of the Streamlit interface.
- Do not weaken tests to accommodate incorrect algorithm behavior.