# Parameter Sensitivity Analysis

This page summarizes the implemented one-parameter-group sensitivity experiment over the deterministic medium benchmark dataset. It follows [`10-evaluation-and-experimental-methodology.md`](../design/10-evaluation-and-experimental-methodology.md) §10.9. Results use unchanged hard constraints, 10 distinct SA seeds (`0–9`), and the default configuration unless the variant states otherwise; each variant changes one parameter group at a time.

Run with:

```bash
PYTHONPATH=src .venv/bin/python -m scheduler.evaluation.sensitivity
```

Raw per-seed records and variant summaries are exported to `results/sensitivity/sensitivity_results.json` and `.csv` (runtime outputs are git-ignored).

## Variants and Measured Results

| Variant | Parameter group | Records | Feasible | Failed | Mean C(S) | Min–max C(S) | Std. dev. | Mean runtime (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `baseline` | baseline | 10 | 10 | 0 | 7.1557 | 6.3395–7.4133 | 0.4057 | 0.3415 |
| `fairness_weight_zero` | objective weights | 10 | 10 | 0 | 7.0333 | 6.3333–7.3333 | 0.4583 | 0.3493 |
| `fairness_weight_double` | objective weights | 10 | 10 | 0 | 7.1781 | 6.3457–7.4933 | 0.4134 | 0.3457 |
| `fairness_round_day` | fairness round unit | 10 | 10 | 0 | 6.8407 | 6.3395–7.3416 | 0.4976 | 0.3428 |
| `tight_convenience_thresholds` | convenience thresholds | 10 | 10 | 0 | 7.3378 | 7.3333–7.3422 | 0.0033 | 0.3664 |
| `capacity_factor_040` | capacity factor | 10 | 10 | 0 | 6.9890 | 6.1728–7.2467 | 0.4057 | 0.3407 |
| `capacity_factor_060` | capacity factor | 10 | 10 | 0 | 7.2668 | 6.4506–7.5244 | 0.4057 | 0.3868 |
| `search_limit_5` | DSatur search limit | 10 | 0 | 10 | n/a | n/a | n/a | 0.0235 |
| `sa_budget_low` | SA parameters | 10 | 10 | 0 | 7.3627 | 7.3343–7.4133 | 0.0283 | 0.1411 |
| `sa_budget_high` | SA parameters | 10 | 10 | 0 | 7.0427 | 6.3395–7.3395 | 0.4484 | 0.7032 |
| `sharing_policy_allow_all` | sharing policy | 10 | 10 | 0 | 3.0000 | 3.0000–3.0000 | 0.0000 | 0.3736 |
| `shared_room_allowed_pairs` | sharing policy (`shared_room`) | 12 | 12 | 0 | 0.2000 | 0.2000–0.2000 | 0.0000 | 0.0181 |
| `shared_room_deny_all` | sharing policy (`shared_room`) | 2 | 0 | 2 | n/a | n/a | n/a | 0.0007 |

The `shared_room_*` variants run the targeted shared-room scenario: baselines plus 10 SA records when feasible, or only the 2 failed baseline records when `DENY_ALL` is infeasible. `search_limit_5` emits ten `SEARCH_LIMIT_REACHED` records and no feasible objective. `shared_room_deny_all` records `INFEASIBLE`/`SEARCH_LIMIT_REACHED` failures rather than feasibility.

## Observations and Limits

- Lower SA budget (`max_iterations=50`, `5` iterations/temperature, `20.0` initial temperature, `0.8` cooling) weakened optimization and cut mean runtime; higher budget (`400` iterations, `20` iterations/temperature) lowered mean C(S) further at about twice the runtime.
- Reducing DSatur's search budget to 5 nodes prevented any feasible construction on the medium dataset, demonstrating that sparse search limits can dominate objective behavior.
- Tightening convenience thresholds to one exam/day and a 90-minute soft gap threshold made the objective more restrictive under that objective definition and sharply reduced between-seed variation; the values are not comparable one-to-one with other objective definitions.
- `fairness_round_day` changes the fairness definition (day rounds versus timeslot rounds), and `fairness_weight_zero` removes a weighted component, so their lower mean costs must not be read as better schedules under the baseline objective.
- Changing usable capacity factor from `0.5` to `0.4` or `0.6`, or sharing policy to `ALLOW_ALL`, changes hard feasibility/occupancy behavior. The `shared_room` variants confirm that `ALLOWED_PAIRS` permits the class while `DENY_ALL` rejects it; an unconfigured sharing policy remains explicitly unverifiable rather than being counted as allowed or denied.
- These are finite one-group-at-a-time experiments on one synthetic dataset. They show sensitivity and support reproducibility; they do not establish universally optimal defaults or replace university approval of the fairness formula and weights.
