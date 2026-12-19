# Evaluation and Experiments Summary

This is a concise navigation entry point; the authoritative methodology is in [`docs/design/10-evaluation-and-experimental-methodology.md`](../design/10-evaluation-and-experimental-methodology.md). Related documents: [`05`](../design/05-scheduling-constraints-and-objective.md), [`06`](../design/06-algorithm-specifications.md), [`09`](../design/09-testing-and-acceptance-criteria.md), and [`SRS`](../requirements/SRS.md).

## Algorithms Compared

1. First-Fit (deterministic baseline).
2. DSatur with bounded backtracking.
3. DSatur + Simulated Annealing.

All comparisons use the same datasets, hard constraints, policy configuration, objective definition C(S), and measurement procedure. Differences in search effort must be disclosed.

## Evaluation Procedure

- Run First-Fit and DSatur, independently validate results (including reconstructed occupancy and sharing-policy status), and record statuses, costs, runtime, and effort.
- If DSatur produces a feasible schedule, run Simulated Annealing with at least ten distinct seeds; independently validate each result and retain all runs, including failures, search-limit outcomes, and policy-unverifiable outcomes.
- Report mean, minimum, maximum, standard deviation, and mean execution time; never report only the best run or compare invalid schedules as feasible.
- Keep statuses distinct: `SCHEDULED`, `INFEASIBLE` (proven exhaustive), `SEARCH_LIMIT_REACHED` (non-exhaustive/limit), and explicit missing/unverifiable policy limitations.
- Use synthetic datasets varying departments, cohorts, sections, section sizes, students, examinations, rooms, capacities, periods, dates, overlapping timeslots, durations, availability semantics, and sharing scenarios.
- Perform sensitivity analysis over objective weights/thresholds, capacity factor, search limits, SA parameters, and policy settings.
- Experiment records include dataset, algorithm, configuration, policies and policy status, resolved timeslot/period intervals, seed, environment, status, costs, metrics, and effort.

## Metrics

Report feasibility/status and hard-constraint violations (H1–H14 categories/counts); soft-objective cost C(S) and S1–S5 components; execution time; scheduled/unscheduled examinations; room utilization; round-based cohort fairness; student gaps; rooms used; fragmentation; timeslots used; search iterations/nodes; and improvement percentage `(C_initial - C_final) / C_initial * 100` (undefined when initial cost is zero).

Exact cohort-fairness formula/round definition and default objective weights remain open (see [`12`](../design/12-risks-limitations-and-future-work.md) §12.11). No experimental results are fabricated or embedded in this summary; measured results belong in evaluation runs/exports.
