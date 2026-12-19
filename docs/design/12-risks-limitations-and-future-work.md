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
- Keep the temporal-aware DSatur design decision open until explicitly resolved.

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

Cohort fairness is specifically round-based and must not be reduced to absolute equality or raw final examination totals. The precise fairness formula depends on the definition of rounds and normalization, which remains open.

### Mitigation

- Keep weights, thresholds, and fairness parameters configurable.
- Report each objective component separately.
- Investigate sensitivity through experiments.
- Do not claim the initial objective represents every university's policy.
- Resolve fairness formalization before treating optimization results as authoritative.

## 12.8 Data Quality Risks

Incorrect department/section membership, missing references, inconsistent enrollment, ignored cross-cohort enrollment policy, wrong room capacities, or misinterpreted availability can produce misleading results.

### Mitigation

- Validate input before scheduling, separating structural errors from semantic policy/scheduling issues.
- Derive enrollment and section sizes from authoritative student records.
- Report proposed cross-cohort enrollment violations separately from structural reference errors and make policy status visible.
- Do not hardcode section sizes or section counts.
- Apply explicit `available_timeslot_ids` semantics and actual-interval checks rather than inferring permission from overlapping timeslots.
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

### Mitigation

- Use configurable search and iteration limits.
- Use indexes and incremental feasibility/room reallocation where safe.
- Profile before optimizing data structures.
- Report runtime and search effort honestly.
- Provide clear execution status.

## 12.11 Decision Status, Open Policies, and Architectural Questions

### 12.11.1 Resolved and Recommended Initial Decisions

These items are not open university-policy questions; they are the agreed design baseline or recommended initial decisions for this refinement.

| Area | Decision | Classification / Rationale |
|---|---|---|
| Package organization | Use the agreed `src/scheduler/` organization in section 7.14 of document 07: `domain/`, `data/`, `preparation/`, `graph/`, `constraints/`, `allocation/`, `algorithms/`, `scheduling/`, `optimization/`, `validation/`, `evaluation/`, `services/`, `infrastructure/`, `ui/`. | Recommended/agreed architecture baseline; preserve existing files and avoid duplicate modules. Actual graph file is currently `graph/graph_metric.py` versus agreed target name `graph_metrics.py` (non-functional naming difference). |
| Export responsibility | Keep JSON/CSV serialization/export in `data/exporter.py`; keep `infrastructure/configuration.py` focused on technical configuration. | Recommended architecture correction; exporter is data responsibility, not infrastructure-specific. |
| Shared-room model | Use a configurable room-sharing/separation policy abstraction evaluated over room, overlapping allocations, and actual intervals; keep allocations student-level and room-level without invented seat/zone/distance fields. | Recommended initial design; preserves shared-room support without overengineering. |
| Missing shared-room policy | When different examinations would share a room at overlapping intervals and policy/data is missing or unverifiable, return an explicit policy-unavailable/unverified result; never invent a rule, claim validity, or silently impose blanket exclusivity. | Confirmed requirement for honest limitation reporting; implementation approach recommended. |
| Room availability | `available_timeslot_ids` is an explicit permission list (`null` all, empty none, otherwise assigned timeslot must be included). Permission does not propagate from an overlapping timeslot. Actual datetimes govern overlap, occupancy, and validation. | Recommended initial semantics preserving existing input contract; partial-period availability is a documented limitation. |
| TimePeriod history | Treat referenced TimePeriods as immutable; changed intervals require new TimePeriod IDs. Exports include resolved timeslot/period intervals for reproducibility. No snapshot fields or versioning in the initial schema. | Recommended initial design; simpler than Timeslot snapshots while preserving historical interpretation in exports. |
| Constraint vs validation | A centralized constraint engine supports scheduling/optimization; the independent validator rechecks H1–H14 from original input and policies and never trusts algorithm feasibility flags/cached state. | Confirmed requirement and architecture boundary. |
| Allocation vs algorithms | A reusable room allocation engine handles student-level allocations and rollback; First-Fit, DSatur, and Simulated Annealing must not duplicate room-allocation logic. | Confirmed requirement and architecture boundary. |
| Outcomes | Distinguish `SCHEDULED`, `INFEASIBLE`, and `SEARCH_LIMIT_REACHED`; heuristic dead ends and search-limit exhaustion are never proven infeasibility. | Confirmed requirement. |
| Graph coloring scope | Standard graph coloring/timeslot-ID checks alone are insufficient; actual temporal intervals, shared-room capacity, and room allocations require additional feasibility checks. | Confirmed requirement. |

### 12.11.2 Policies and University Input Requiring Approval

| Policy | Proposed Initial Handling | Status |
|---|---|---|
| Cross-cohort enrollment | A student should normally be enrolled only in examinations belonging to their section-derived cohort `(department_id, academic_year)`; reject cross-cohort enrollment by default unless an explicit university exception is approved. Enforce as a semantic enrollment-policy validation rule, distinct from structural reference errors. | **Proposed policy pending university approval**, not an established rule. |
| Concrete shared-room separation and integrity rules | Await approved rules/distance/layout/operational policy. The system exposes the policy interface and reports missing policy rather than inventing values. | **Unresolved university policy**; exact required layout/data fields depend on the approved rule. |

### 12.11.3 Remaining Unresolved Architectural Questions

The following decisions still require detailed resolution before the affected behavior is considered final:

| # | Open Decision / Question | Current Handling |
|---|---|---|
| 1 | **Efficient room occupancy representation:** which interval-sweep/profile data structure aggregates occupancy across overlapping intervals and multiple examinations/sections. | Requirement is total occupancy ≤ usable capacity at every time using actual intervals; data structure choice remains open. |
| 2 | **Efficient two-hour break enforcement:** how to precompute or incrementally check actual-datetime temporal compatibility for every student/pair. | Must use actual datetimes; computational approach remains open. |
| 3 | **DSatur with temporal interval slots:** how saturation degree, candidate ordering, and selection should handle overlapping interval slots and two-hour incompatibilities beyond standard coloring. | Standard saturation degree is defined; temporal adaptation remains open. |
| 4 | **Room allocation integration with backtracking:** when to allocate rooms, whether to branch over room combinations, and how to roll back allocation/occupancy state efficiently. | Dedicated room engine with rollback required; integration strategy remains open. |
| 5 | **Room-allocation moves in Simulated Annealing:** exact move set, repair/reallocation strategy, and incremental state updates for room reallocation/combination changes. | Moves include timeslot changes, room reallocation, room combination changes, and feasible swaps; detailed implementation remains open. |
| 6 | **Cohort fairness calculation:** definition of rounds, normalization, handling of differing final examination counts, and penalty formula. | Round-based soft fairness principles are fixed; exact formula remains open. |
| 7 | **Proven infeasibility versus bounded heuristic failure:** precise conditions for `INFEASIBLE`, mapping First-Fit/non-exhaustive failure reasons, and search-limit accounting. | `INFEASIBLE` only on complete exhaustion without a limit/policy block; non-exhaustive failures never claim infeasibility. Exact reason-code mapping remains open. |
| 8 | **Room availability partial-period granularity:** how to express finer availability if a period is only partially available. | Initial availability is timeslot-ID-based with actual-interval checks; partial-period availability is a documented limitation and future policy extension. |
| 9 | **Independent validator policy verification details:** data required to independently verify H7 for all approved sharing policies without trusting allocator state. | Validator must re-evaluate policy from original configuration/input; detailed policy-data contracts remain open. |
| 10 | **Zero-enrollment examinations and other semantic corner cases:** whether an examination with no enrolled students is allowed, schedulable, and allocated. | Must be explicitly approved rather than assumed; validation/reporting semantics remain open. |

Additional validation semantics beyond the proposed cross-cohort policy should be explicitly approved if encountered rather than assumed.

## 12.12 Future Enhancements

Potential future capabilities include:

1. Advanced room-sharing/layout and separation policies.
2. Richer room allocation optimization and fragmentation strategies.
3. Additional graph-coloring heuristics and metaheuristics such as Tabu Search or Genetic Algorithms.
4. Additional student, cohort, and institutional soft objectives.
5. More sophisticated neighborhoods and repair operators.
6. Benchmark dataset integration and transformation tooling.
7. Persistent scheduling history and approval workflows.
8. Student information system integration and enrollment management.
9. React and TypeScript frontend with FastAPI backend.
10. Multi-user collaboration and distributed optimization.

Future enhancements must not be treated as initial requirements. Any expansion must be evaluated against academic objectives, complexity, testing requirements, performance implications, and available time.

The initial priority remains a correct, testable, reproducible examination timetabling and optimization system that respects the approved domain model, hard constraints, and policies.
