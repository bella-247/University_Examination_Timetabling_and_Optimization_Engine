import csv
import json
from pathlib import Path

from scheduler.data.benchmarks import (
    BENCHMARK_DATASETS,
    generate_benchmark_dataset,
    get_benchmark_spec,
    list_benchmark_datasets,
)
from scheduler.data.exporter import (
    export_benchmark_records_csv,
    export_benchmark_records_json,
)
from scheduler.data.loader import load_dataset
from scheduler.evaluation.benchmarks import run_benchmark
from scheduler.optimization import SimulatedAnnealingConfig


def test_benchmark_specs_match_committed_datasets_and_are_deterministic():
    assert list_benchmark_datasets() == ("small", "medium", "large")
    expected_dimensions = {
        "small": (4, 40, 6, 3),
        "medium": (9, 120, 8, 4),
        "large": (12, 200, 10, 5),
    }
    for spec in BENCHMARK_DATASETS:
        generated = generate_benchmark_dataset(spec.name)
        assert generated == generate_benchmark_dataset(spec.name)
        committed = load_dataset(
            Path("data/benchmarks") / f"{spec.name}.json"
        )
        assert committed == generated
        assert (
            len(generated.examinations),
            len(generated.students),
            len(generated.timeslots),
            len(generated.rooms),
        ) == expected_dimensions[spec.name]


def test_unknown_benchmark_dataset_is_rejected():
    try:
        get_benchmark_spec("unknown")
    except ValueError as error:
        assert "Available: small, medium, large" in str(error)
    else:
        raise AssertionError("Unknown benchmark name should fail.")


def test_benchmark_harness_records_measurements_and_limits(tmp_path):
    sa_config = SimulatedAnnealingConfig(
        max_iterations=5,
        iterations_per_temperature=1,
        seed=7,
    )
    records = run_benchmark(
        ("small",),
        dsatur_max_search_nodes=1,
        sa_config=sa_config,
        sa_seeds=(7,),
    )
    assert [record.algorithm for record in records] == [
        "FIRST_FIT",
        "DSATUR",
        "DSATUR+SA",
    ]
    first_fit = records[0]
    assert first_fit.status == "SCHEDULED"
    assert first_fit.feasible
    assert first_fit.scheduled_examinations == 4
    assert first_fit.unscheduled_examinations == 0
    assert first_fit.runtime_seconds >= 0.0
    assert first_fit.peak_memory_bytes > 0
    assert first_fit.search_nodes == 4
    assert first_fit.allocation_calls == 22

    limited = records[1]
    assert limited.status == "SEARCH_LIMIT_REACHED"
    assert limited.reason_code == "SEARCH_LIMIT_REACHED"
    assert not limited.feasible
    assert limited.search_nodes == 1
    assert records[2].algorithm == "DSATUR+SA"
    assert records[2].seed == 7
    assert records[2].status == "SEARCH_LIMIT_REACHED"
    assert records[2].iterations == 0

    json_path = export_benchmark_records_json(
        records,
        tmp_path / "benchmark_results.json",
        metadata={"sharing_policy": "DENY_ALL"},
    )
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["metadata"]["sharing_policy"] == "DENY_ALL"
    assert len(payload["benchmarks"]) == 3
    assert payload["benchmarks"][2]["algorithm"] == "DSATUR+SA"

    csv_path = export_benchmark_records_csv(
        records,
        tmp_path / "benchmark_results.csv",
        metadata={"sharing_policy": "DENY_ALL"},
    )
    with csv_path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 3
    assert rows[2]["seed"] == "7"
    assert json.loads(rows[2]["metadata_json"]) == {
        "sharing_policy": "DENY_ALL"
    }
