from typing import Any

import streamlit as st

from scheduler.domain.dataset import Dataset
from scheduler.infrastructure import EngineConfiguration
from scheduler.preparation.problem_builder import SchedulingProblem
from scheduler.ui.dataset_undo_stack import DatasetUndoStack

DATASET_KEY = "dataset"
DATASET_NAME_KEY = "dataset_name"
DATASET_DIRTY_KEY = "dataset_dirty"
DATASET_REVISION_KEY = "dataset_revision"
DATASET_UNDO_STACK_KEY = "dataset_undo_stack"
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
    if DATASET_NAME_KEY not in st.session_state:
        st.session_state[DATASET_NAME_KEY] = "Unsaved dataset"
    if DATASET_DIRTY_KEY not in st.session_state:
        st.session_state[DATASET_DIRTY_KEY] = False
    if DATASET_REVISION_KEY not in st.session_state:
        st.session_state[DATASET_REVISION_KEY] = 0
    if DATASET_UNDO_STACK_KEY not in st.session_state:
        st.session_state[DATASET_UNDO_STACK_KEY] = DatasetUndoStack(max_depth=20)


def get_dataset() -> Dataset | None:
    initialize_state()
    return st.session_state.get(DATASET_KEY)


def get_dataset_name() -> str:
    initialize_state()
    return str(st.session_state.get(DATASET_NAME_KEY) or "Unsaved dataset")


def is_dataset_dirty() -> bool:
    initialize_state()
    return bool(st.session_state.get(DATASET_DIRTY_KEY, False))


def get_dataset_revision() -> int:
    initialize_state()
    return int(st.session_state[DATASET_REVISION_KEY])


def mark_dataset_saved(name: str | None = None) -> None:
    initialize_state()
    if name is not None:
        st.session_state[DATASET_NAME_KEY] = name
    st.session_state[DATASET_DIRTY_KEY] = False


def set_dataset(
    dataset: Dataset,
    *,
    name: str | None = None,
    dirty: bool = False,
    track_undo: bool = False,
    preserve_undo: bool = False,
) -> None:
    initialize_state()
    undo_stack = get_dataset_undo_stack()
    current = st.session_state.get(DATASET_KEY)
    if track_undo and current is not None:
        undo_stack.push(current)
    elif not preserve_undo:
        undo_stack.clear()
    st.session_state[DATASET_KEY] = dataset
    st.session_state[DATASET_REVISION_KEY] += 1
    if name is not None:
        st.session_state[DATASET_NAME_KEY] = name
    st.session_state[DATASET_DIRTY_KEY] = dirty
    st.session_state[PROBLEM_KEY] = None
    st.session_state[CONFIGURATION_KEY] = None
    clear_results()


def get_dataset_undo_stack() -> DatasetUndoStack:
    initialize_state()
    return st.session_state[DATASET_UNDO_STACK_KEY]


def undo_last_dataset_edit() -> bool:
    initialize_state()
    previous = get_dataset_undo_stack().pop()
    if previous is None:
        return False
    set_dataset(
        previous,
        name=get_dataset_name(),
        dirty=True,
        preserve_undo=True,
    )
    return True


def create_empty_dataset(name: str = "Untitled dataset") -> Dataset:
    dataset = Dataset()
    set_dataset(dataset, name=name, dirty=True)
    return dataset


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
    get_dataset_undo_stack().clear()
