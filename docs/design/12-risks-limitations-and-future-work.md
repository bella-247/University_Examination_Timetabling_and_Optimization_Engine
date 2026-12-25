# 12. Risks, Limitations, Open Decisions, and Future Work

## 12.1 Combinatorial Complexity

Examination timetabling is a computationally difficult combinatorial optimization problem. The number of possible assignments grows rapidly with examinations, timeslots, rooms, sections, and room-allocation combinations.

### Mitigation

- Use graph-based heuristics and temporal filtering.
- Use bounded backtracking and configurable search limits.
- Measure search effort and runtime.
- Avoid claiming optimality or polynomial-time performance without proof.
- Use indexes and deterministic preprocessing.

## 12.2 DSatur Limitations with Temporal Constraints

DSatur is a heuristic and is not guaranteed to find a feasible timetable whenever one exists. Saturation degree as defined counts distinct neighboring timeslots, but hard feasibility also depends on actual overlapping intervals and the two-hour minimum break. Simple graph coloring is insufficient for these constraints.

Bounded backtracking improves exploration but may require substantial computation.

### Mitigation

- Use full temporal feasibility checks for every candidate.
- Track search nodes and distinguish search-limit outcomes from proven infeasibility.
- Measure runtime and search effort experimentally.
- Evaluate the implemented temporal filtering and candidate ordering experimentally once change scope is defined.

## 12.3 Simulated Annealing Limitations

Simulated Annealing does not guarantee a global optimum. Its performance depends on initial timetable quality, neighborhood design, cooling schedule, acceptance behavior, objective weights, room-allocation moves, and random seed.

### Mitigation

- Run multiple seeds.
- Preserve the best feasible solution.
- Record optimization history and configuration.
- Experiment with parameter settings and objective weights.
- Compare against the initial DSatur timetable.
- Keep current and best solutions isolated.

## 12.4 Feasible-Only Neighborhood Limitations

Rejecting all infeasible candidate moves preserves feasibility but may disconnect the feasible search space. Two feasible timetables may exist without a sequence of feasible single-exam moves or swaps connecting them. Room-allocation changes may also require coordinated multi-room adjustments.

### Future Investigation

- Larger neighborhood operations.
- Multi-examination and multi-room reassignment.
- Repair operators with explicit temporary infeasibility only if approved later.
- More efficient room reallocation during moves.

These approaches are outside the initial implementation unless the current strategy proves insufficient.

## 12.5 Room Allocation and Shared-Room Complexity

The new room model is substantially more complex than single-room exclusivity:

- An examination may use multiple rooms.
- Multiple sections may share rooms.
- Different examinations may share a room simultaneously.
- Capacity is a shared resource across all simultaneous examinations and sections.
- Every enrolled student must be allocated to exactly one room per examination.
- Occupancy must be evaluated across actual overlapping intervals, not timeslot IDs alone.
- Separation/integrity policy values are not yet specified; the system must report the limitation rather than claim invalid sharing is verified.

This creates combinatorial allocation choices and state-restoration complexity during backtracking and Simulated Annealing.

### Mitigation

- Use a dedicated reusable room allocation engine.
- Enforce student-level allocation invariants and aggregate occupancy explicitly over actual intervals.
- Make sharing policy pluggable and refuse to invent missing policy values; report unverified policy explicitly.
- Test boundary, overlapping-interval, multi-room, shared-room, and missing-policy cases thoroughly.
- Measure allocation cost separately.

## 12.6 Time Model Complexity

Time periods and timeslots are separated. Timeslots map to actual calendar intervals, dates may skip days, and overlapping timeslot definitions are allowed.

### Risks

- Incorrect use of timeslot IDs instead of actual datetimes can miss conflicts or over-reject valid schedules.
- Partial overlaps between different timeslots require interval-based occupancy and conflict checks.
- Two-hour break calculations depend on actual examination end times, not slot end times.
- Changing a referenced TimePeriod interval after Timeslots or timetables exist could silently alter historical interpretation.
- Overlapping definitions increase candidate count and temporal-check complexity.

### Mitigation

- Derive actual start/end datetimes during preprocessing.
- Use actual intervals consistently in constraints, room allocation, validator, and objective.
- Treat referenced TimePeriods as immutable; require a new TimePeriod ID for a changed interval, and include resolved timeslot/period intervals in exports for reproducibility.
- Test 119/120-minute boundaries, overlapping timeslot cases, and rejected mutations of referenced periods.
- Keep date and period arithmetic explicit and tested.

## 12.7 Objective-Function and Fairness Limitations

The initial soft objectives and weights represent a simplified scheduling policy. Real institutions may have additional preferences or different priorities.

Cohort fairness is specifically round-based and must not be reduced to absolute equality or raw final examination totals. The implemented formula computes the exam-count-weighted variance of cohort mean normalized positions across chronologically ordered used rounds; the configured round unit (`timeslot` by default, optionally `day`) and the acceptability of this formalization remain policy choices requiring evaluation and university confirmation.

### Mitigation

- Keep weights, thresholds, and fairness parameters configurable.
- Report each objective component separately.
- Investigate sensitivity through experiments.
- Do not claim the initial objective represents every university's policy.
- Confirm institutional acceptance of the fairness formula before treating optimization results as authoritative policy.

## 12.8 Data Quality Risks

Incorrect department/section membership, missing references, inconsistent enrollment, ignored official cross-cohort enrollment policy, unreported zero-enrollment examinations, wrong room capacities, or misinterpreted availability can produce misleading results.

### Mitigation

- Validate input before scheduling, separating structural errors from semantic policy/scheduling issues.
- Derive enrollment and section sizes from authoritative student records.
- Report official cross-cohort enrollment violations separately from structural reference errors and make policy status visible; reconcile legacy exception settings to the official reject policy.
- Report zero-enrollment examinations explicitly rather than inventing allocations or silently dropping them.
- Do not hardcode section sizes or section counts.
- Apply explicit `available_intervals` coverage semantics and actual-interval checks rather than inferring permission from overlapping timeslots.
- Report referenced TimePeriod interval-change attempts and require new IDs.
- Independently validate schedules against original input and policies.

## 12.9 Status and Infeasibility Honesty

Heuristic failure, First-Fit dead ends, and search-limit exhaustion are not proofs of infeasibility.

### Mitigation

- Use distinct `SCHEDULED`, `INFEASIBLE`, and `SEARCH_LIMIT_REACHED` outcomes.
- Claim `INFEASIBLE` only after complete relevant search-space exhaustion without reaching a limit or policy block; report First-Fit dead ends under `SEARCH_LIMIT_REACHED` with a non-proof reason.
- Keep missing/unverifiable room-sharing policy distinct from proven infeasibility and report it explicitly.
- Record failure reasons.
- Keep the status-mapping policy explicit in tests and UI.

## 12.10 Performance Risks

Bounded backtracking, multi-room allocation, shared-room occupancy checks, and repeated Simulated Annealing experiments can increase runtime.

Profiling the large DSATUR+SA benchmark identified convenience evaluation, repeated temporal feasibility passes, and repeated datetime interval construction as real hotspots. The implementation now aggregates identical student enrollment patterns for convenience cost and feasible temporal fast paths, and caches examination intervals in `TimeIndex`; the profiled run dropped from about `3.376 s` to `1.417 s` with unchanged semantics. See [`../evaluation/benchmarks.md`](../evaluation/benchmarks.md).

### Mitigation

- Use configurable search and iteration limits.
- Use indexes and incremental feasibility/room reallocation where safe.
- Profile before optimizing data structures.
- Report runtime, peak-memory proxy (`tracemalloc`), search nodes, iterations, allocation calls, and statuses honestly using the benchmark harness.
- Provide clear execution status and distinguish search-limit outcomes from proven infeasibility.

## 12.11 Decision Status, Open Policies, and Architectural Questions

### 12.11.1 Resolved and Recommended Initial Decisions

These items are not open university-policy questions; they are the agreed design baseline or recommended initial decisions for this refinement.

| Area | Decision | Classification / Rationale |
|---|---|---|
| Package organization | Use the agreed `src/scheduler/` organization in section 7.14 of document 07: `domain/`, `data/`, `preparation/`, `graph/`, `constraints/`, `allocation/`, `algorithms/`, `scheduling/`, `optimization/`, `validation/`, `evaluation/`, `services/`, `infrastructure/`, `ui/`. | Recommended/agreed architecture baseline; preserve existing files and avoid duplicate modules. Actual graph file is currently `graph/graph_metric.py` versus agreed target name `graph_metrics.py` (non-functional naming difference). |
| Export responsibility | Keep JSON/CSV serialization/export in `data/exporter.py`; keep `infrastructure/configuration.py` focused on technical configuration. | Recommended architecture correction; exporter is data responsibility, not infrastructure-specific. |
| Shared-room model | Use a configurable room-sharing/separation policy abstraction evaluated over room, overlapping allocations, and actual intervals; keep allocations student-level and room-level without invented seat/zone/distance fields. | Recommended initial design; preserves shared-room support without overengineering. |
| Missing shared-room policy | When different examinations would share a room at overlapping intervals and policy/data is missing or unverifiable, return an explicit policy-unavailable/unverified result; never invent a rule, claim validity, or silently impose blanket exclusivity. | Confirmed requirement for honest limitation reporting; implementation approach recommended. |
| Room availability | `available_intervals` is a list of actual datetime windows (`null` unrestricted, empty unavailable, otherwise the complete examination interval must be covered by their union). Permission does not propagate from an overlapping timeslot. Actual datetimes govern coverage, overlap, occupancy, and validation. | Implemented explicit interval-window semantics; availability can express partial-period windows and gaps. |
| TimePeriod history | Treat referenced TimePeriods as immutable; changed intervals require new TimePeriod IDs. Exports include resolved timeslot/period intervals for reproducibility. No snapshot fields or versioning in the initial schema. | Recommended initial design; simpler than Timeslot snapshots while preserving historical interpretation in exports. |
| Constraint vs validation | A centralized constraint engine supports scheduling/optimization; the independent validator rechecks H1–H14 from original input and policies and never trusts algorithm feasibility flags/cached state. | Confirmed requirement and architecture boundary. |
| Allocation vs algorithms | A reusable room allocation engine handles student-level allocations and rollback; First-Fit, DSatur, and Simulated Annealing must not duplicate room-allocation logic. | Confirmed requirement and architecture boundary. |
| Outcomes | Distinguish `SCHEDULED`, `INFEASIBLE`, and `SEARCH_LIMIT_REACHED`; heuristic dead ends and search-limit exhaustion are never proven infeasibility. | Confirmed requirement. |
| Graph coloring scope | Standard graph coloring/timeslot-ID checks alone are insufficient; actual temporal intervals, shared-room capacity, and room allocations require additional feasibility checks. | Confirmed requirement. |
| Cross-cohort enrollment | Official policy rejects enrollment outside the student's section-derived cohort, reports semantic `ENROLLMENT_POLICY_VIOLATION` separately from structural errors, serializes `mode=REJECT_CROSS_COHORT` / `status=OFFICIAL_CROSS_COHORT_REJECTED`, and ignores legacy `allow_cross_cohort` payloads; no exception toggle is offered. | Implemented official policy. |
| Zero-enrollment examinations | Remain schedulable with an empty allocation set, contribute no utilization/fragmentation/convenience cost (while counting as scheduled for coverage/compactness/fairness exam counts), and are explicitly reported in summaries, results, evaluation metrics, UI, and exports. | Implemented behavior; institutional confirmation of alternative handling remains optional. |
| Direct H1–H14 validator coverage | The independent validator emits H1–H14 independently, including direct H2 comparison against the cohort index's expected examinations; direct unit tests cover every code. | Implemented validation improvement. |
| Benchmark datasets and harness | Deterministic committed small/medium/large datasets (`data/benchmarks/*.json`), eleven committed targeted scenarios (`data/benchmarks/scenarios/`), configurable benchmark/scenario/sensitivity harnesses with ten-seed defaults, JSON/CSV export through `data/exporter.py`, and measured records/results in `results/` and `docs/evaluation/`. | Implemented evaluation suite with repeated-seed statistics, scenario coverage, and one-group sensitivity analysis. |

### 12.11.2 Policies and University Input Still Unresolved

| Policy | Current Handling | Status |
|---|---|---|
| Concrete shared-room separation and integrity rules | Configurable policy modes (`DENY_ALL`, `ALLOW_ALL`, `ALLOWED_PAIRS`, or unconfigured/unverified). The system reports missing policy rather than inventing values. | **Unresolved university policy**; exact required layout/distance/data fields depend on the approved rule. |
| Fairness formula/default objective weights | Implemented normalized-position variance and documented experimental defaults; all configurable. | **Experimental assumptions**, not university-approved policy; sensitivity evaluation and confirmation required. |

### 12.11.3 Architectural Decisions Resolved in the Implementation

| Area | Implemented Resolution |
|---|---|
| Room occupancy representation | `constraints/room_constraints.py` clips overlapping allocation intervals to the candidate window and computes peak occupancy with a sorted start/end event sweep. The room allocator derives per-room free capacity from existing allocations and usable capacity. |
| Two-hour break enforcement | `constraints/temporal_constraints.py` compares actual examination start/end datetimes for candidate assignments and full schedules, enforcing no overlap and the configurable minimum break between chronologically consecutive examinations. |
| DSatur temporal handling | Saturation degree counts distinct assigned neighbor timeslots, with degree and exam ID tie-breaks. Candidate generation filters timeslots using full temporal and room feasibility, then sorts feasible candidates by partial objective cost, fragmentation, capacity waste, chronological start, timeslot ID, and room allocation tuple. |
| Room allocation in backtracking | DSatur obtains a complete candidate allocation from the shared `RoomAllocator` before applying an assignment; backtracking calls `ScheduleState.undo_assignment`. `AllocationState` and `ScheduleState` also expose snapshot/restore operations for isolated state handling. |
| Simulated Annealing room moves | `Neighborhood` samples timeslot changes, room reallocations, room-combination changes that exclude one current room, and two-exam timeslot swaps. Each move works on a copied state, uses `BEST_FIT` or `SPREAD` through the shared allocator, runs full constraint checks, and rejects failures without mutating current or best solutions. |
| Infeasibility and failure reason codes | First-Fit uses `GREEDY_FAILURE`, `POLICY_UNVERIFIED`, and internal failure codes; DSatur distinguishes `SEARCH_LIMIT_REACHED`, `POLICY_UNVERIFIED`, `INFEASIBLE`, and internal failure; the service records `OPTIMIZATION_FAILED_TIMETABLE_PRESERVED` and `INDEPENDENT_VALIDATION_FAILED`. |
| Validator policy independence | The validator reconstructs room allocation views from the timetable and original inputs, then re-evaluates the configured sharing policy rather than trusting allocator state. H2 is independently emitted via the cohort index, and direct unit tests cover H1–H14. The policy interface is ready for additional approved physical-sharing predicates; their exact data contract remains dependent on university policy. |
| Zero-enrollment reporting | Dataset summaries, evaluation metrics, UI notices, and timetable/evaluation exports expose zero-enrollment counts/IDs; `AlgorithmResult.unscheduled_exam_ids` exposes expected-but-unscheduled IDs. |
| Presentation view-models | `services/presentation_service.py` derives cohort/section membership, referenced-period status, exam-section mappings, room occupancy timelines, and cohort/section timetable groupings without importing Streamlit; UI formatting consumes these pure read models. |
| Performance optimization | Profiling-guided changes aggregate identical enrollment patterns for convenience/temporal feasible checks and cache examination intervals in `TimeIndex`; measured profiled large DSATUR+SA runtime fell from about `3.376 s` to `1.417 s`. |

### 12.11.4 Remaining Policy and Evaluation Questions

| # | Open Decision / Question | Current Handling |
|---|---|---|
| 1 | **Cohort fairness acceptance:** whether the implemented round-unit/normalized-position variance formula and default weights correspond to university policy. | Implemented exam-count-weighted variance over normalized positions in used rounds (`timeslot` or `day`), fully configurable weights/thresholds and documented as experimental; institutional approval and sensitivity evaluation remain open. |
| 2 | **Future physical room-sharing rules:** exact separation/layout/integrity data and verification needed for approved sharing beyond the current policy modes. | Current policy modes are configurable and reported honestly; any approved physical rule needs a concrete policy implementation and corresponding validator tests. |
| 3 | **Evidence beyond synthetic benchmarks:** whether the implemented ten-seed, scenario, and one-group sensitivity experiments are sufficient for university decisions or require broader datasets and institutional validation. | Multi-seed benchmarks, eleven scenarios, sensitivity analysis, and profiling-guided optimization are implemented and documented; university data/constraints and external benchmark validation remain future evaluation work. |

No additional enrollment-policy exception or validation semantics should be introduced unless explicitly approved later; the current official policy rejects cross-cohort enrollment and the current UI provides no exception toggle.

## 12.12 Future Enhancements

Potential future capabilities include:

1. Advanced room-sharing/layout and separation policies.
2. Richer room allocation optimization and fragmentation strategies.
3. Additional graph-coloring heuristics and metaheuristics such as Tabu Search or Genetic Algorithms.
4. Additional student, cohort, and institutional soft objectives.
5. More sophisticated neighborhoods and repair operators.
6. Extension to established external examination-timetabling benchmark datasets and transformation tooling beyond the implemented small/medium/large suite.
7. Persistent scheduling history and approval workflows.
8. Student information system integration and enrollment management.
9. React and TypeScript frontend with FastAPI backend.
10. Multi-user collaboration and distributed optimization.
11. Deferred UI polish: sample-dataset gallery, graphical conflict graph layout, and dedicated per-metric charts. Implemented derived-cohort/section membership views, referenced-period status, per-room occupancy timelines, and cohort/section-grouped timetable views remain covered by presentation tests.

Future enhancements must not be treated as initial requirements. Any expansion must be evaluated against academic objectives, complexity, testing requirements, performance implications, and available time.

The initial priority remains a correct, testable, reproducible examination timetabling and optimization system that respects the approved domain model, hard constraints, and policies.
