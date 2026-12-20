from typing import Any

import streamlit as st

from scheduler.domain.dataset import Dataset
from scheduler.infrastructure import EngineConfiguration
from scheduler.preparation.problem_builder import SchedulingProblem

DATASET_KEY = "dataset"
PROBLEM_KEY = "problem"
CONFIGURATION_KEY = "configuration"
LATEST_RUN_KEY = "latest_run"
COMPARISON_RUNS_KEY = "comparison_runs"
REPEATED_RESULT_KEY = "repeated_result"


def initialize_state() -> None:
    for key in (
        DATASET_KEY,
        PROBLEM_KEY,
        CONFIGURATION_KEY,
        LATEST_RUN_KEY,
        COMPARISON_RUNS_KEY,
        REPEATED_RESULT_KEY,
    ):
        if key not in st.session_state:
            st.session_state[key] = None


def get_dataset() -> Dataset | None:
    initialize_state()
    return st.session_state.get(DATASET_KEY)


def set_dataset(dataset: Dataset) -> None:
    initialize_state()
    st.session_state[DATASET_KEY] = dataset
    st.session_state[PROBLEM_KEY] = None
    st.session_state[CONFIGURATION_KEY] = None
    clear_results()


def get_problem() -> SchedulingProblem | None:
    initialize_state()
    return st.session_state.get(PROBLEM_KEY)


def get_configuration() -> EngineConfiguration | None:
    initialize_state()
    return st.session_state.get(CONFIGURATION_KEY)


def save_configuration(
    configuration: EngineConfiguration,
    problem: SchedulingProblem,
) -> None:
    initialize_state()
    st.session_state[CONFIGURATION_KEY] = configuration
    st.session_state[PROBLEM_KEY] = problem
    clear_results()


def get_latest_run() -> Any | None:
    initialize_state()
    return st.session_state.get(LATEST_RUN_KEY)


def set_latest_run(run: Any) -> None:
    initialize_state()
    st.session_state[LATEST_RUN_KEY] = run


def get_comparison_runs() -> dict[str, Any] | None:
    initialize_state()
    return st.session_state.get(COMPARISON_RUNS_KEY)


def set_comparison_runs(runs: dict[str, Any]) -> None:
    initialize_state()
    st.session_state[COMPARISON_RUNS_KEY] = runs


def get_repeated_result() -> Any | None:
    initialize_state()
    return st.session_state.get(REPEATED_RESULT_KEY)


def set_repeated_result(result: Any) -> None:
    initialize_state()
    st.session_state[REPEATED_RESULT_KEY] = result


def clear_results() -> None:
    st.session_state[LATEST_RUN_KEY] = None
    st.session_state[COMPARISON_RUNS_KEY] = None
    st.session_state[REPEATED_RESULT_KEY] = None


def reset_all_state() -> None:
    initialize_state()
    for key in (
        DATASET_KEY,
        PROBLEM_KEY,
        CONFIGURATION_KEY,
        LATEST_RUN_KEY,
        COMPARISON_RUNS_KEY,
        REPEATED_RESULT_KEY,
    ):
        st.session_state[key] = None
