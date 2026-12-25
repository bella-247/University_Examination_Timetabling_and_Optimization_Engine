# 9. Testing and Acceptance Criteria

## 9.1 Testing Objectives

Testing must establish that:

- Input data, references, and derived cohort/section/enrollment data are validated structurally and semantically.
- Official cross-cohort enrollment policy violations are classified separately from structural reference errors, legacy exception settings are ignored, and zero-enrollment examinations are handled/reported explicitly.
- Referenced TimePeriod immutability and actual-datetime interval derivation are enforced.
- Conflict relationships and temporal compatibility information are constructed correctly.
- All hard constraints H1–H14 are enforced correctly, including actual-datetime temporal rules and room-availability semantics.
- Room allocation handles single-room and multi-room examinations, shared rooms, usable capacity over actual overlapping intervals, student-level allocations, and missing/unverifiable sharing policy reporting.
- Backtracking restores all state, including room allocations and occupancy.
- Soft objectives S1–S5 and objective C(S) calculate expected values.
- Simulated Annealing preserves feasibility, preserves the best solution, reallocates rooms through the shared allocation engine, and is reproducible with seeds.
- The independent validator detects deliberately introduced violations without relying on algorithm state, including invalid shared-room allocations and policy-unverified outcomes.
- Evaluation metrics, statistics, benchmark harness measurements, and exported data are consistent and preserve resolved intervals/policy metadata plus zero-enrollment/unscheduled reporting.

A successful execution alone does not establish algorithm correctness.

## 9.2 Unit Testing

Use pytest to test individual components.

### Input and Domain Models

Test:

- Valid parsing of departments, sections, students, examinations, rooms, time periods, and timeslots.
- Missing attributes and invalid types.
- Duplicate identifiers within entity types and duplicate IDs in list fields.
- Invalid references (section→department, student→section, student→exam, exam→timeslot, room→timeslot, timeslot→period).
- Invalid durations, physical capacities, and period times.
- Cohort derivation from `(department_id, academic_year)`.
- Students belonging to exactly one section.
- Section size derivation without hardcoded constants such as 50.
- Enrollment derivation from student records as the single source of truth.
- Overlapping timeslot definitions accepted as valid input.
- Non-contiguous dates accepted.
- Null versus empty eligibility/availability semantics.
- Official cross-cohort enrollment: a student enrolled in an examination of a different cohort is rejected/reported as a semantic enrollment-policy violation, not as a structural reference error; same-cohort enrollment passes; legacy exception settings deserialize/reconcile to the official reject policy; no exception toggle is exposed.
- Zero-enrollment examinations: remain schedulable with empty allocations, are accepted by validation, and are explicitly counted/listed in dataset summaries, evaluation metrics, UI formatting, and exports.
- Structural versus semantic validation classification is preserved.
- Referenced TimePeriod change rejection: modifying a referenced period interval while retaining its ID is rejected; defining a new TimePeriod for a changed interval is accepted.
- Room availability null/empty/list semantics for scheduling permission.
- Usable-capacity calculation, including floor rounding and configurable factor.

Usable capacity examples (default factor 0.5):

| Physical capacity | Usable capacity |
|---:|---:|
| 40 | 20 |
| 60 | 30 |
| 100 | 50 |
| 120 | 60 |
| 200 | 100 |

### Problem Preparation and Conflict Graph

Test:

- Correct vertex count for logical examinations.
- Correct edge count and edge weights from shared students.
- Correct adjacency and degree calculations.
- Exams without conflicts.
- Exams sharing multiple students.
- Cohort and section preparation.
- Actual timeslot datetime conversion from date and period.
- Candidate timeslot indexes and temporal compatibility data.
- Overlapping timeslots represented by actual intervals.
- Room availability and usable-capacity indexes preserve explicit `available_intervals` coverage semantics and actual intervals.
- Resolved period/timeslot interval metadata is available for export/validation.

### Constraints and Temporal Feasibility

Test each hard constraint H1–H14 separately, including direct independent-validator tests for every code, including:

- Complete examination assignment and single timeslot per logical examination.
- Cohort synchronization across multiple sections; all sections of the examination's cohort share one logical examination and timeslot; directly emitted H2 violation when a corrupted cohort index omits an expected examination.
- No overlapping examinations using actual datetimes, including different timeslot IDs with overlapping intervals.
- Minimum break boundary: exactly 120 minutes accepted; 119 minutes rejected.
- Examination intervals that partially overlap across different timeslot IDs are detected as overlap where student conflict applies.
- Break calculation across dates and with differing examination durations.
- Complete student room coverage and unique student room assignment.
- Usable capacity checking with aggregated occupancy across multiple exams and sections over actual overlapping intervals.
- Room sharing permitted by an explicitly configured policy and rejected when the policy denies it; missing/unverifiable policy reported explicitly.
- Room availability: a room available during an overlapping timeslot is not thereby available for the complete assigned examination interval; `available_intervals` coverage is checked against the complete interval.
- Examination eligibility.
- Duration fitting inside the period.
- No partial assignment.
- Valid entity references.
- Allocation consistency with examination assignment.
- Occupancy over partially overlapping timeslot intervals and over examinations with different durations.

### Room Allocation Engine

Test:

- Single-room allocation.
- Multi-room allocation for large enrollment.
- Every enrolled student allocated exactly once.
- No student assigned to multiple rooms for the same examination.
- Multiple sections sharing one room (same logical examination allowed).
- Different examinations sharing one room simultaneously within usable capacity when an explicitly configured sharing policy allows it.
- Shared-room policy denial and missing/unverifiable policy reporting; no silent blanket exclusivity substitution.
- Room availability across overlapping timeslots: explicit `available_intervals` coverage, no transfer from another timeslot, complete examination interval coverage.
- Room availability and usable capacity limits.
- Aggregate occupancy across overlapping examination intervals, including partially overlapping intervals and different durations.
- Deterministic behavior and tie-breaking.
- Tentative allocation and complete rollback, including shared-room/allocation state.
- Zero usable capacity room treated as unusable.
- Allocation failure reasons, including policy-unavailable/unverified.

### First-Fit

Test:

- First feasible assignment in stable input and chronological timeslot order.
- Student conflict and minimum-break rejection.
- Eligibility and duration enforcement.
- Room capacity and availability enforcement.
- Multi-room allocation.
- Greedy failure without backtracking.
- Failure not reported as `INFEASIBLE`.
- Expected-but-unscheduled examination IDs are reported accurately.

### DSatur

Test:

- Saturation-degree calculation using distinct neighboring timeslots, not weight sums.
- Highest saturation-degree selection.
- Degree tie-breaking and identifier tie-breaking.
- Temporal-aware candidate feasibility including two-hour break.
- Room-aware candidate generation and multi-room allocation.
- Candidate ordering and determinism.
- Bounded backtracking and complete state rollback.
- Search-limit termination (`SEARCH_LIMIT_REACHED`).
- Exhaustive infeasibility reporting (`INFEASIBLE`).
- Search-node accounting.
- Accurate `unscheduled_exam_ids` on partial/failed results.

### Soft Objectives and Objective Function

Test:

- Each component S1–S5 independently.
- Combined weighted cost `C(S) = wf*Cf + wu*Cu + wr*Cr + ws*Cs + wc*Cc`.
- Configurable weights and thresholds.
- Deterministic results for identical inputs/configuration.
- Zero-cost timetable.
- Fairness behavior for cohorts with differing final examination counts and round-based allocation without absolute-equality assumptions.
- Room utilization with shared rooms and multiple sections.
- Fragmentation preference for fewer unnecessary rooms while supporting required multi-room allocation.
- Student convenience boundaries.
- Timetable compactness.
- Zero-enrollment scheduled examinations contribute no allocation/utilization/fragmentation/convenience cost while counting as scheduled for coverage/compactness/fairness exam counts.
- Soft convenience threshold changes alter component cost without changing hard feasibility; hard violations are not included as soft penalties.

### Simulated Annealing

Test:

- Feasible initial solution required.
- Timeslot-change moves.
- Room reallocation moves through the reusable allocation engine.
- Room-combination moves.
- Room moves respect availability, aggregate occupancy over overlapping intervals, and the configured sharing policy; missing/unverifiable policy candidates are rejected with explicit reason.
- Feasible examination swaps.
- Rejection of infeasible candidates.
- Acceptance of better candidates.
- Acceptance probability for worse candidates.
- Geometric cooling and termination conditions.
- Best-solution preservation.
- Reproducibility with identical seeds.
- Zero-cost initial solution behavior.
- Optimization history fields.
- Rollback after rejected candidates leaves state unchanged, including room allocations/occupancy.

### Independent Validator

Test each hard constraint separately and timetables containing multiple simultaneous violations.

Test deliberate corruptions including:

- Overlapping student examinations with different timeslot IDs.
- 119-minute break violation.
- Unscheduled exam or partial allocation.
- Student in two rooms for one exam or unallocated student.
- Total occupancy exceeding usable capacity across multiple exams over overlapping/partially overlapping intervals.
- Shared-room policy violation for different examinations with overlapping intervals.
- Shared-room policy missing/unverifiable, reported explicitly rather than marked valid; validator detects invalid sharing independently.
- Room unavailable for assigned timeslot even when available in another overlapping timeslot; availability across overlapping intervals.
- Examination interval not covered by room availability / duration overflow.
- Unknown entity references.
- Room allocation with mismatched examination assignment.
- Unscheduled expected examination/allocations for unscheduled examinations; every hard code H1–H14 has at least one direct validator test, including H2 cohort-index corruption.

The validator must report violations with affected identifiers and must not rely on algorithm-provided feasibility flags or cached allocator state.

### Evaluation and Export

Test:

- Metric calculations and summary statistics.
- Repeated-seed aggregation (mean, minimum, maximum, standard deviation, mean time).
- Correct handling of undefined improvement percentage when initial cost is zero.
- JSON and CSV export structure and round-trip reload where applicable.
- Export includes resolved timeslot/period intervals and configuration/policy metadata needed for interpretation and reproducible historical checks.
- Shared/unverified policy status is preserved in validation and export reports.
- Zero-enrollment count/IDs and unscheduled exam IDs appear in metric serialization/reporting as applicable.
- Benchmark specification/dataset determinism, committed JSON equality, harness configurability, status/limit recording, measurement fields, and benchmark JSON/CSV export structure.

## 9.3 Integration Testing

Integration tests shall verify:

1. JSON loading followed by domain-model construction and cohort/enrollment derivation.
2. Problem preparation followed by conflict graph construction.
3. Conflict graph and temporal preparation followed by First-Fit and independent validation.
4. DSatur scheduling with room allocation followed by independent validation.
5. Cohort-synchronized multi-section examination scheduled once with multi-room allocations.
6. Shared-room scenario with multiple sections/examinations within usable capacity and allowed policy.
7. DSatur output followed by Simulated Annealing and independent validation.
8. Optimization failure preserving the existing feasible timetable.
9. Evaluation and report generation with metrics and objective components.
10. Timetable export followed by reload and consistency comparison.
11. Missing room-sharing policy handled explicitly without invented behavior.
12. Zero-enrollment dataset scheduled with empty allocations and reported in summaries/evaluation/export/UI formatting.
13. Benchmark harness run on small dataset with configurable search/SA limits and exported measurements.

## 9.4 Required Edge Cases

The test suite shall include the following edge cases:

1. No student conflicts.
2. All examinations mutually conflicting.
3. Multiple examinations sharing students.
4. Different examination durations.
5. Insufficient usable room capacity.
6. Room unavailable in a required timeslot.
7. Examination with restricted eligibility.
8. No feasible room allocation for an examination.
9. More mutually conflicting examinations than usable timeslots.
10. A valid timetable requiring backtracking.
11. Search limit reached before a solution is found.
12. Invalid enrollment references.
13. Multiple sections in one cohort requiring one synchronized examination assignment and combined room allocations.
14. Multiple rooms for one examination with every student in exactly one room.
15. Multiple sections sharing a room.
16. Different examinations sharing the same room simultaneously within usable capacity and permitted sharing policy.
17. Different examinations sharing a room when the separation policy is violated.
18. Two-hour break boundary: 120 minutes accepted and 119 minutes rejected using actual datetimes.
19. Overlapping timeslot definitions accepted: different timeslot IDs with overlapping actual intervals rejected as student conflicts; non-contiguous dates accepted.
20. Student assigned to multiple rooms for one examination rejected.
21. Unallocated student or partial timetable rejected.
22. Varying section counts and section sizes, not hardcoded to 50.
23. Departments with different section counts and multiple cohorts in one dataset.
24. Room usable capacity floor rounding and zero usable capacity.
25. Room availability and examination eligibility interaction.
26. Total shared-room occupancy violation across overlapping intervals.
27. First-Fit greedy failure not reported as `INFEASIBLE`.
28. Simulated Annealing with zero-cost initial solution.
29. Simulated Annealing rejecting infeasible candidates and preserving best solution.
30. Identical seeds producing reproducible results.
31. Rollback after backtracking or rejected optimization move leaves no leaked allocation or occupancy state.
32. Empty or malformed JSON dataset.
33. Cross-cohort enrollment rejected/reported as a semantic enrollment-policy violation under the official policy, distinct from structural errors; legacy exception settings are ignored; invalid enrolled references remain structural errors.
34. Attempt to change a referenced TimePeriod interval while retaining its ID; new TimePeriod ID accepted; exported schedule preserves resolved intervals.
35. Room availability across overlapping timeslots: room permitted for TS001 but not TS002 cannot be used for an examination assigned to TS002 merely because the actual intervals overlap.
36. Partially overlapping examination intervals (including different timeslot IDs and durations) enforce actual-interval student overlap and room occupancy correctly.
37. Examination intervals sharing a room are aggregated toward usable capacity at actual overlap segments; different examinations sharing a room require configured separation policy.
38. Shared-room policy denied or missing/unverifiable: allocation rejected or reported unverified, never marked valid; independent validator detects invalid sharing and cannot verify missing policy.
39. Simulated Annealing room reallocation/room-combination moves use the allocation engine, preserve availability/aggregate occupancy/sharing policy, and roll back cleanly when rejected.
40. Honest status distinction: First-Fit dead end and DSatur heuristic failure/search-limit exhaustion are reported as non-proof failures (`SEARCH_LIMIT_REACHED` with reason where applicable), while `INFEASIBLE` only follows exhaustive search without a limit or missing-policy block.
41. Zero-enrollment examination scheduled without room allocation and explicitly reported; empty allocation does not trigger capacity/coverage false positives.
42. Soft threshold changes that make convenience nonzero do not create hard violations or change feasibility status.

## 9.5 Acceptance Criteria

The initial implementation is accepted when:

- Supported JSON datasets can be loaded and validated with meaningful errors.
- Cohorts and enrollment mappings are derived correctly, including variable section counts and sizes.
- Conflict graphs match manually verified examples.
- Temporal checks use actual datetimes and correctly enforce overlap and two-hour breaks.
- Room allocation supports single-room and multi-room allocations with exact student coverage.
- Room availability semantics and actual-interval coverage are enforced, including overlapping timeslots that do not transfer availability.
- Shared-room occupancy respects usable capacity over actual overlapping intervals and the configured sharing/separation policy without blanket exclusivity; missing/unverifiable policy is reported explicitly.
- Official cross-cohort enrollment policy, zero-enrollment handling/reporting, and referenced-TimePeriod immutability are enforced and classified correctly; exports preserve resolved intervals and policy/configuration metadata.
- First-Fit follows its deterministic greedy specification and never labels failure as `INFEASIBLE`.
- DSatur correctly selects by saturation degree, applies tie-breaking, explores with bounded backtracking, and restores state.
- Search exhaustion and search-limit outcomes are distinguished.
- The independent validator detects all deliberately introduced H1–H14 violations, with direct unit coverage for every code and H2 emitted from the cohort index.
- Each soft objective and combined objective matches manually verified examples and configuration; soft thresholds remain separate from hard feasibility.
- Deterministic benchmark datasets and configurable harness run and export measured comparisons with statuses, quality, runtime, search effort, and peak-memory proxy.
- Simulated Annealing preserves feasibility, preserves the best feasible solution, and is reproducible.
- Algorithm comparison reports and repeated-seed statistics are generated correctly.
- Results can be displayed, visualized, and exported.
- The automated unit and integration test suite passes.

## 9.6 Testing Principles

- Test behavior rather than internal implementation details where practical.
- Use small hand-verifiable datasets for correctness.
- Use larger synthetic datasets for performance and robustness testing.
- Keep algorithm and constraint tests independent of Streamlit.
- Do not weaken tests to accommodate incorrect behavior.
- Explicitly test policy boundaries and unresolved-policy handling.
