import csv
import json

import pytest

from scheduler.evaluation.sensitivity import (
    default_sensitivity_variants,
    export_sensitivity_csv,
    export_sensitivity_json,
    run_sensitivity_analysis,
)
from scheduler.optimization import SimulatedAnnealingConfig


def short_sa_config() -> SimulatedAnnealingConfig:
    return SimulatedAnnealingConfig(
        initial_temperature=10.0,
        minimum_temperature=0.1,
        cooling_rate=0.8,
        iterations_per_temperature=1,
        max_iterations=1,
        seed=0,
    )


def test_sensitivity_variants_cover_required_parameter_groups():
    variants = default_sensitivity_variants(short_sa_config())
    groups = {variant.parameter_group for variant in variants}
    assert {
        "baseline",
        "objective_weights",
        "fairness_round_unit",
        "convenience_thresholds",
        "capacity_factor",
        "dsatur_search_limit",
        "sa_parameters",
        "sharing_policy",
    }.issubset(groups)
    assert len({variant.name for variant in variants}) == len(variants)
    assert any(variant.scenario_names == ("shared_room",) for variant in variants)


def test_sensitivity_analysis_summarizes_and_exports_runs(tmp_path):
    results = run_sensitivity_analysis(
        dataset_name="small",
        seeds=(0, 1),
        base_sa_config=short_sa_config(),
        variant_names=("baseline", "capacity_factor_040"),
    )
    assert [result.name for result in results] == [
        "baseline",
        "capacity_factor_040",
    ]
    baseline = results[0]
    assert baseline.record_count == 2
    assert baseline.feasible_count == 2
    assert baseline.failed_count == 0
    assert baseline.mean_objective_total is not None
    assert baseline.min_objective_total is not None
    assert baseline.max_objective_total is not None
    assert baseline.std_objective_total is not None
    assert baseline.status_counts == {"SCHEDULED": 2}
    assert baseline.settings["objective"]["weights"]["fairness"] == 1.0
    assert results[1].settings["capacity_factor"] == 0.4
    assert len(baseline.records) == 2
    assert baseline.records[0].dataset == "small"

    json_path = export_sensitivity_json(
        results,
        tmp_path / "sensitivity.json",
        metadata={"dataset": "small"},
    )
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["metadata"] == {"dataset": "small"}
    assert [item["name"] for item in payload["variants"]] == [
        "baseline",
        "capacity_factor_040",
    ]
    assert len(payload["variants"][0]["records"]) == 2

    csv_path = export_sensitivity_csv(
        results,
        tmp_path / "sensitivity.csv",
        metadata={"dataset": "small"},
    )
    with csv_path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 2
    assert rows[0]["name"] == "baseline"
    assert json.loads(rows[0]["settings_json"])["capacity_factor"] == 0.5


def test_sensitivity_validation_errors():
    with pytest.raises(ValueError, match="At least one SA seed"):
        run_sensitivity_analysis(dataset_name="small", seeds=())
    with pytest.raises(ValueError, match="Unknown sensitivity variant"):
        run_sensitivity_analysis(
            dataset_name="small",
            seeds=(0,),
            base_sa_config=short_sa_config(),
            variant_names=("missing",),
        )
