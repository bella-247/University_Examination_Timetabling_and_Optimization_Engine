# Benchmark Suite, Measured Results, and Performance

This page records the deterministic benchmark datasets, targeted edge-case scenarios, repeated-seed results, and profiling-guided performance work. It follows [`10-evaluation-and-experimental-methodology.md`](../design/10-evaluation-and-experimental-methodology.md). Timing and memory values are specific to the environment and configuration below and are not universal performance guarantees.

## Benchmark Datasets

The deterministic dataset specifications live in `src/scheduler/data/benchmarks.py` and are committed as canonical JSON files under `data/benchmarks/`:

| Dataset | File | Departments | Sections / department | Students / section | Students | Exams / department | Exams | Enrollment / exam | Rooms | Timeslots | Days | Seed |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Small | `data/benchmarks/small.json` | 2 | 2 | 10 | 40 | 2 | 4 | 20 | 3 | 6 | 3 | 101 |
| Medium | `data/benchmarks/medium.json` | 3 | 2 | 20 | 120 | 3 | 9 | 40 | 4 | 8 | 4 | 202 |
| Large | `data/benchmarks/large.json` | 4 | 2 | 25 | 200 | 3 | 12 | 50 | 5 | 10 | 5 | 303 |

Each dataset uses two 3-hour daily periods (`09:00–12:00`, `13:00–16:00`), 120-minute examinations, unrestricted room availability, null eligibility, and rooms with physical capacity 60 (usable capacity 30 at factor `0.5`). Each student enrolls in all examinations of their department/cohort.

### Targeted Scenarios

`src/scheduler/data/benchmark_scenarios.py` defines eleven deterministic scenario datasets committed under `data/benchmarks/scenarios/` and asserted equal to their generated forms in `tests/unit/test_benchmark_scenarios.py`:

| Scenario | Purpose | Policy / capacity / limit | Measured outcome (10 SA seeds) |
|---|---|---|---|
| `standard` | Mixed two-department feasible reference | `DENY_ALL` / `0.5` / `10,000` | All 12 records feasible; SA mean C(S) `1.6000` |
| `low_conflict` | Disjoint student enrollment | `DENY_ALL` / `0.5` / `10,000` | All feasible; SA mean C(S) improved `2.1500 → 1.9250` |
| `high_conflict` | Dense intra-cohort conflict cliques | `DENY_ALL` / `0.5` / `10,000` | All feasible; C(S) `3.6000` for every run |
| `shared_room` | Disjoint exams requiring one-room sharing | `ALLOWED_PAIRS` / `0.5` / `10,000` | All feasible, policy status `ALLOWED`; C(S) `0.2000` |
| `availability_patterns` | Restricted morning/afternoon room windows | `DENY_ALL` / `0.5` / `10,000` | All feasible; C(S) `1.6000` |
| `eligibility_restrictions` | One eligible timeslot per exam | `DENY_ALL` / `0.5` / `10,000` | All feasible; C(S) `1.6000` |
| `infeasible` | One exam has no eligible timeslot | `DENY_ALL` / `0.5` / `10,000` | First-Fit `SEARCH_LIMIT_REACHED`; DSatur `INFEASIBLE`; no SA runs |
| `search_limit` | One-node DSatur search budget | `DENY_ALL` / `0.5` / `1` | First-Fit `SCHEDULED`; DSatur and all 10 SA records `SEARCH_LIMIT_REACHED` |
| `zero_enrollment` | One exam has zero enrolled students | `DENY_ALL` / `0.5` / `10,000` | All 3 exams scheduled; all feasible; C(S) `1.9000` |
| `room_capacities` | Exams require multi-room allocation | `DENY_ALL` / `0.5` / `10,000` | All feasible; C(S) `1.2000` |
| `cohort_distributions` | Unequal cohorts, sections, and sizes | `DENY_ALL` / `0.5` / `10,000` | All feasible; C(S) `2.1000` |

## Commands

```bash
PYTHONPATH=src .venv/bin/python -m scheduler.evaluation.benchmarks
PYTHONPATH=src .venv/bin/python -m scheduler.evaluation.scenarios
PYTHONPATH=src .venv/bin/python -m scheduler.evaluation.sensitivity
```

Outputs are written to `results/benchmarks/benchmark_results.{json,csv}`, `results/scenarios/scenario_results.{json,csv}`, and `results/sensitivity/sensitivity_results.{json,csv}`. All harnesses default to SA seeds `0` through `9`; `--sa-seeds` overrides them. The benchmark CLI also supports `--datasets`, `--max-search-nodes`, `--sa-*`, `--sharing-policy`, `--capacity-factor`, `--min-break-minutes`, and `--output-dir`.

## Measured Configuration and Environment

- Python `3.13.15`, Linux `7.2.4-200.fc44.x86_64` (`x86_64`), virtual environment `.venv`.
- Hard constraints H1–H14; capacity factor `0.5`; minimum break `120` minutes; room-sharing policy `DENY_ALL` unless a scenario specifies otherwise.
- Soft-objective weights all `1.0`; fairness round unit `timeslot`; maximum exams/student/day `2`; same-day gap threshold `180` minutes; unit convenience and compactness sub-weights.
- DSatur maximum search nodes `10,000` (except `search_limit`, which uses `1`).
- Simulated Annealing: seeds `0–9`, initial temperature `50.0`, minimum temperature `0.1`, cooling rate `0.9`, `10` iterations per temperature, maximum `200` iterations.
- `runtime_seconds` is untraced wall-clock time for one `SchedulingService.run`; `peak_memory_bytes` is `tracemalloc` peak Python allocation from a separate identical run, not total process RSS.

## Repeated-Seed Benchmark Results

All 36 measured runs across small, medium, and large datasets were `SCHEDULED`, independently validated feasible, and had no unscheduled examinations or zero-enrollment examinations. Baseline First-Fit/DSatur each produced one record per dataset; DSatur+SA produced ten records per dataset.

| Dataset | Algorithm | Runs | Objective mean | Min | Max | Std. dev. | Mean runtime (s) | Mean fairness S1 | Peak max (bytes) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Small | First-Fit | 1 | 1.333333 | 1.333333 | 1.333333 | — | 0.0057 | 0.000000 | 37,336 |
| Small | DSatur | 1 | 1.333333 | 1.333333 | 1.333333 | — | 0.0097 | 0.000000 | 37,445 |
| Small | DSatur + SA | 10 | 1.333333 | 1.333333 | 1.333333 | 0.000000 | 0.1248 | 0.000000 | 90,859 |
| Medium | First-Fit | 1 | 7.413333 | 7.413333 | 7.413333 | — | 0.0287 | 0.080000 | 98,680 |
| Medium | DSatur | 1 | 7.413333 | 7.413333 | 7.413333 | — | 0.0497 | 0.080000 | 117,024 |
| Medium | DSatur + SA | 10 | 7.155716 | 6.339506 | 7.413333 | 0.405684 | 0.3853 | 0.022383 | 154,660 |
| Large | First-Fit | 1 | 7.256667 | 7.256667 | 7.256667 | — | 0.0554 | 0.090000 | 100,224 |
| Large | DSatur | 1 | 7.256667 | 7.256667 | 7.256667 | — | 0.0935 | 0.090000 | 189,669 |
| Large | DSatur + SA | 10 | 7.243556 | 7.205556 | 7.256667 | 0.020232 | 0.5574 | 0.076889 | 194,469 |

Search effort matched across baseline and SA runs: `4` search nodes / `22` construction allocations on small, `9` / `63` on medium, and `12` / `108` on large. Every SA run completed `200` iterations; total allocation calls were `262`, `306`, and `348` respectively.

### Objective Component Summary

| Dataset | Algorithm | Fairness S1 | Utilization S2 | Fragmentation S3 | Convenience S4 | Compactness S5 |
|---|---|---:|---:|---:|---:|---:|
| Small | First-Fit / DSatur / SA | 0.000000 | 0.333333 | 0.000000 | 0.000000 | 1.000000 |
| Medium | First-Fit / DSatur | 0.080000 | 0.333333 | 0.000000 | 0.000000 | 7.000000 |
| Medium | DSatur + SA (mean) | 0.022383 | 0.333333 | 0.000000 | 0.000000 | 6.800000 |
| Large | First-Fit / DSatur | 0.090000 | 0.166667 | 0.000000 | 0.000000 | 7.000000 |
| Large | DSatur + SA (mean) | 0.076889 | 0.166667 | 0.000000 | 0.000000 | 7.000000 |

## Profiling-Guided Performance Work

A `cProfile` run of the large dataset with DSATUR+SA (`seed=0`, 200 iterations) was used to locate real hotspots before changing code. The profiled run initially took `3.376 s` over `2,418,602` calls; major cumulative hotspots were the objective/convenience evaluation, repeated temporal schedule checks, and repeated construction of identical examination datetime intervals.

The implemented changes preserve behavior:

- `EnrollmentIndex` derives exact student enrollment-pattern counts, allowing convenience cost to aggregate students with identical exam sets instead of rescanning every student for each objective call.
- `find_schedule_temporal_violations` first checks each unique scheduled enrollment pattern for feasible schedules; if any conflict exists it falls back to the original per-student pass so violation ordering and identities remain unchanged.
- `TimeIndex.examination_interval` caches actual-interval models by `(timeslot_id, duration_minutes)`.

After optimization, the same profiled run took `1.417 s` over `940,004` calls (about 58% less profiled runtime). The full automated test suite passes after these changes.

## Observations and Limits

- First-Fit and DSatur again produced identical baseline objective costs on these synthetic datasets, while DSatur took longer. Across ten seeds, SA improved the medium objective on average through lower fairness and compactness, and made a small average improvement on large; it could not improve the already-minimal small objective.
- Failed and limited outcomes are retained rather than averaged as feasible: `infeasible` distinguishes non-exhaustive First-Fit failure from proven DSatur infeasibility, `search_limit` reports `SEARCH_LIMIT_REACHED` without claiming infeasibility, and `infeasible` records no spurious SA runs.
- Scenarios exercise shared-room policy status, restricted availability, eligibility, multi-room allocation, zero enrollment, and unequal cohorts that the unconstrained small/medium/large datasets do not.
- Fragmentation and convenience remain zero on the unconstrained standard datasets; sensitivity results are reported separately in [`sensitivity.md`](sensitivity.md).
- Raw records, including full precision, are preserved in the generated `results/` JSON/CSV files. Those runtime outputs are git-ignored and reproducible with the commands above.
