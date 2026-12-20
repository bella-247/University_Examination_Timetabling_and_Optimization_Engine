from scheduler.evaluation.fairness import (
    CohortFairnessResult,
    compute_cohort_fairness,
    evaluate_cohort_fairness,
)

_METRICS_EXPORTS = {
    "EvaluationMetrics",
    "StudentGapMetrics",
    "calculate_improvement_percentage",
    "compute_evaluation_metrics",
    "compute_student_gap_metrics",
    "evaluate_schedule",
    "evaluate_timetable",
}
_REPORTING_EXPORTS = {
    "RepeatedRunSummary",
    "compare_algorithms",
    "evaluate_metrics_row",
    "summarize_repeated_runs",
}
_BENCHMARK_EXPORTS = {
    "BenchmarkRunRecord",
    "default_benchmark_sa_config",
    "run_benchmark",
}


def __getattr__(name: str):
    if name in _METRICS_EXPORTS:
        from scheduler.evaluation import metrics

        return getattr(metrics, name)
    if name in _REPORTING_EXPORTS:
        from scheduler.evaluation import reporting

        return getattr(reporting, name)
    if name in _BENCHMARK_EXPORTS:
        from scheduler.evaluation import benchmarks

        return getattr(benchmarks, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "BenchmarkRunRecord",
    "CohortFairnessResult",
    "EvaluationMetrics",
    "RepeatedRunSummary",
    "StudentGapMetrics",
    "calculate_improvement_percentage",
    "compare_algorithms",
    "compute_cohort_fairness",
    "compute_evaluation_metrics",
    "compute_student_gap_metrics",
    "default_benchmark_sa_config",
    "evaluate_cohort_fairness",
    "evaluate_metrics_row",
    "evaluate_schedule",
    "evaluate_timetable",
    "run_benchmark",
    "summarize_repeated_runs",
]
