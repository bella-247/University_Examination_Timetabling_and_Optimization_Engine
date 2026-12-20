# Evaluation and Experiments Summary

This is a concise navigation entry point; the authoritative methodology is in [`docs/design/10-evaluation-and-experimental-methodology.md`](../design/10-evaluation-and-experimental-methodology.md). Related documents: [`05`](../design/05-scheduling-constraints-and-objective.md), [`06`](../design/06-algorithm-specifications.md), [`09`](../design/09-testing-and-acceptance-criteria.md), [`SRS`](../requirements/SRS.md), [`benchmarks.md`](benchmarks.md), and [`sensitivity.md`](sensitivity.md).

## Algorithms Compared

1. First-Fit (deterministic baseline).
2. DSatur with bounded backtracking.
3. DSatur + Simulated Annealing.

All comparisons use the same datasets, hard constraints, policy configuration, objective definition C(S), and measurement procedure. Differences in search effort must be disclosed.

## Evaluation Procedure

- Run First-Fit and DSatur, independently validate results (including reconstructed occupancy and sharing-policy status), and record statuses, reason codes, costs, runtime, and effort.
- If DSatur produces a feasible timetable, run Simulated Annealing with at least ten distinct seeds for repeated-run experiments; independently validate each result and retain all runs, including failures, search-limit outcomes, and policy-unverifiable outcomes.
- Report mean, minimum, maximum, standard deviation, and mean execution time; never report only the best run or compare invalid schedules as feasible.
- Keep statuses distinct: `SCHEDULED`, `INFEASIBLE` (proven exhaustive within relevant search), `SEARCH_LIMIT_REACHED` (non-exhaustive/limit), and explicit missing/unverifiable policy limitations.
- Use the deterministic committed small/medium/large benchmark datasets (`data/benchmarks/`) and the eleven committed targeted scenario datasets (`data/benchmarks/scenarios/`) plus synthetic datasets varying departments, cohorts, sections, sizes, students, examinations, rooms, capacities, periods, dates, overlapping timeslots, durations, availability semantics, sharing scenarios, eligibility, and zero-enrollment cases.
- Run `PYTHONPATH=src .venv/bin/python -m scheduler.evaluation.benchmarks`, `... -m scheduler.evaluation.scenarios`, and `... -m scheduler.evaluation.sensitivity` to generate raw records under `results/`.
- Experiment records include dataset, algorithm, configuration, policies and policy status, resolved timeslot/period intervals, seed, environment, status/reason code, costs, metrics, zero-enrollment/unscheduled reporting, runtime, peak-memory proxy, and effort.

## Measured Benchmark Summary

The repeated-seed benchmark, targeted scenarios, and profiling-guided performance results are documented in [`benchmarks.md`](benchmarks.md):

- All 36 small/medium/large records (First-Fit, DSatur, and ten DSatur+SA seeds) were `SCHEDULED` and independently feasible. SA mean objective on medium was `7.155716` (range `6.339506–7.413333`, std. dev. `0.405684`) versus baseline `7.413333`; large SA mean was `7.243556` versus baseline `7.256667`; small was unchanged at `1.333333`.
- All eleven scenarios retained failures honestly: `infeasible` reports First-Fit `SEARCH_LIMIT_REACHED` and DSatur `INFEASIBLE`; `search_limit` reports `SEARCH_LIMIT_REACHED`; shared-room, availability, eligibility, multi-room, zero-enrollment, and cohort-distribution scenarios exercised their targeted behavior.
- Profiling the large DSATUR+SA run identified repeated convenience and temporal-check work; caching interval construction, aggregating identical enrollment patterns, and adding a feasible fast path reduced profiled runtime from `3.376 s` to `1.417 s` with identical semantics.

## Parameter Sensitivity

[`sensitivity.md`](sensitivity.md) reports the 13-variant one-parameter-group experiment on the medium dataset with 10 seeds, covering objective weights, fairness round unit, convenience thresholds, capacity factor, DSatur search limit, SA budgets, and sharing policies. Examples: high SA budget lowered mean C(S) to `7.0427` at higher runtime, low budget raised it to `7.3627`; `search_limit_5` produced only `SEARCH_LIMIT_REACHED`; `shared_room` succeeded under `ALLOWED_PAIRS` and failed under `DENY_ALL`. Objective values across changed objective definitions are not directly comparable as schedule-quality rankings.

## Metrics

Report feasibility/status and hard-constraint violations (H1–H14 categories/counts); soft-objective cost C(S) and S1–S5 components; execution time; peak-memory proxy where practical; scheduled/unscheduled examinations and IDs; zero-enrollment examination count/IDs; room utilization; round-based cohort fairness; student gaps; rooms used; fragmentation; timeslots used; search iterations/nodes/allocation calls; and improvement percentage `(C_initial - C_final) / C_initial * 100` (undefined when initial cost is zero).

The implemented fairness metric is the exam-count-weighted variance of cohort mean normalized positions across chronologically ordered used rounds (timeslots by default, or days when configured). Its institutional acceptability and the default objective weights remain policy choices to validate with the university (see [`12`](../design/12-risks-limitations-and-future-work.md) §12.11).
