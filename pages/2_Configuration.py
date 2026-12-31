import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import streamlit as st
from pydantic import ValidationError

from scheduler.data.validator import SemanticValidationError
from scheduler.domain.policies import EnrollmentPolicy
from scheduler.infrastructure import (
    EngineConfiguration,
    RoomSharingPolicyConfiguration,
    RoomSharingPolicyMode,
)
from scheduler.optimization import SimulatedAnnealingConfig
from scheduler.optimization.objective import ObjectiveConfig, ObjectiveWeights
from scheduler.ui.components.page_header import render_page_header
from scheduler.ui.state import (
    get_configuration,
    get_dataset,
    initialize_state,
    save_configuration,
)

initialize_state()

render_page_header(
    eyebrow="Workspace",
    title="Configuration",
    description=(
        "Define hard-constraint settings, room-sharing policy, objective "
        "weights, and algorithm parameters before generating a timetable."
    ),
    help_content=(
        "Start with a scheduling preset, then adjust capacity and room-sharing "
        "rules if needed. Advanced search and objective tuning is optional. "
        "Save your configuration before opening Timetable to run the scheduler."
    ),
)

dataset = get_dataset()
if dataset is None:
    st.warning(
        "Load a dataset before configuring the scheduler.",
        title="Dataset required",
    )
    st.page_link(
        "pages/1_Dataset.py",
        label="Go to Dataset",
        icon=":material/database:",
    )
    st.stop()

existing = get_configuration()
st.subheader("Start with a preset", icon=":material/bolt:")
preset_options = {
    "Quick draft · First-Fit": (
        "FIRST_FIT",
        False,
        "Fast greedy construction for an initial timetable. A failure is not proof that no schedule exists.",
    ),
    "Balanced · DSatur": (
        "DSATUR",
        False,
        "Graph-based construction with bounded backtracking and no optimization pass.",
    ),
    "Optimize · DSatur + Simulated Annealing": (
        "DSATUR",
        True,
        "Build a feasible timetable, then improve its soft-objective score.",
    ),
}
preset_label = (
    st.segmented_control(
        "Configuration preset",
        list(preset_options),
        default="Balanced · DSatur",
        key="configuration_preset",
    )
    or "Balanced · DSatur"
)
st.caption(preset_options[preset_label][2])
if st.button(
    "Apply preset",
    icon=":material/auto_awesome:",
    key="configuration_apply_preset",
):
    algorithm, optimize, _description = preset_options[preset_label]
    preset = EngineConfiguration(
        capacity_factor=existing.capacity_factor if existing else 0.5,
        min_break_minutes=existing.min_break_minutes if existing else 120,
        algorithm=algorithm,
        dsatur_max_search_nodes=(
            existing.dsatur_max_search_nodes if existing else 10_000
        ),
        enable_simulated_annealing=optimize,
        sa_config=existing.sa_config if existing else SimulatedAnnealingConfig(),
        objective_config=existing.objective_config if existing else ObjectiveConfig(),
        room_sharing=(
            existing.room_sharing if existing else RoomSharingPolicyConfiguration()
        ),
        enrollment_policy=existing.enrollment_policy if existing else EnrollmentPolicy(),
    )
    try:
        preset_problem = preset.build_problem(dataset)
        save_configuration(preset, preset_problem)
        st.rerun()
    except SemanticValidationError as error:
        st.error(
            "This preset could not be applied because the dataset needs review.",
            title="Check data quality",
        )
        for issue in error.issues:
            st.write(f"- **{issue.code}**: {issue.message}")
    except (ValidationError, ValueError) as error:
        st.error(f"Unable to apply preset: {error}", title="Preset not applied")

algorithm_labels = ["First-Fit", "DSatur", "DSatur + Simulated Annealing"]
if existing is None:
    algorithm_index = 1
else:
    if existing.algorithm == "FIRST_FIT":
        algorithm_index = 0
    elif existing.enable_simulated_annealing:
        algorithm_index = 2
    else:
        algorithm_index = 1

st.subheader("Scheduling algorithm", icon=":material/tune:")
algorithm_label = st.selectbox(
    "Algorithm",
    options=algorithm_labels,
    index=algorithm_index,
    help=(
        "First-Fit is greedy. DSatur uses graph saturation with bounded "
        "backtracking. DSatur + Simulated Annealing optimizes a feasible "
        "DSatur timetable using soft objectives."
    ),
)
algorithm_descriptions = {
    "First-Fit": (
        "Greedy chronological assignment. Fast, but failure is only a "
        "heuristic failure and is not proof of infeasibility."
    ),
    "DSatur": (
        "Graph-coloring heuristic with saturation ordering and bounded "
        "backtracking. Exhaustive failure can prove infeasibility when no "
        "policy or search limit blocks the search."
    ),
    "DSatur + Simulated Annealing": (
        "Constructs a feasible DSatur timetable, then runs Simulated "
        "Annealing while preserving hard constraints."
    ),
}
with st.container(border=True):
    st.markdown(f"**{algorithm_label}**")
    st.write(algorithm_descriptions[algorithm_label])
    st.caption(
        "Runs remain heuristic unless DSatur reports INFEASIBLE after an "
        "exhaustive search without a missing-policy block."
    )

st.subheader("Hard constraints and capacity")
col1, col2 = st.columns(2, gap="large")
with col1:
    capacity_factor = st.number_input(
        "Capacity factor",
        min_value=0.05,
        max_value=1.0,
        value=float(existing.capacity_factor if existing else 0.5),
        step=0.05,
        format="%.2f",
        help=(
            "Usable capacity is floor(physical_capacity * factor), "
            "aggregated across overlapping room usage."
        ),
    )
with col2:
    min_break_minutes = st.number_input(
        "Minimum student break (minutes)",
        min_value=0,
        max_value=480,
        value=int(existing.min_break_minutes if existing else 120),
        step=15,
        help="Minimum gap between a student's consecutive examinations.",
    )

st.subheader("Room-sharing policy")
st.caption(
    "The university's physical separation policy is not assumed. If it is "
    "unconfigured, sharing a room between different examinations is reported "
    "as unverified and cannot establish feasibility or infeasibility."
)
mode_options = {
    "Unconfigured (explicitly unverified)": RoomSharingPolicyMode.UNCONFIGURED,
    "Deny all different-examination sharing": RoomSharingPolicyMode.DENY_ALL,
    "Allow all sharing": RoomSharingPolicyMode.ALLOW_ALL,
    "Allow only listed exam pairs": RoomSharingPolicyMode.ALLOWED_PAIRS,
}
existing_mode = (
    existing.room_sharing.mode
    if existing is not None
    else RoomSharingPolicyMode.UNCONFIGURED
)
mode_index = list(mode_options.values()).index(existing_mode)
selected_mode_label = st.selectbox(
    "Policy mode",
    options=list(mode_options.keys()),
    index=mode_index,
)
selected_mode = mode_options[selected_mode_label]
default_pairs_text = ""
if existing is not None and existing.room_sharing.allowed_pairs:
    default_pairs_text = ", ".join(
        f"{first}:{second}"
        for first, second in existing.room_sharing.allowed_pairs
    )
allowed_pairs_text = default_pairs_text
if selected_mode is RoomSharingPolicyMode.ALLOWED_PAIRS:
    allowed_pairs_text = st.text_input(
        "Allowed exam pairs",
        value=default_pairs_text,
        help="Comma-separated pairs such as D001-EX001:D001-EX002.",
    )
st.caption(
    "Selecting a policy records a user-provided configuration choice; it does "
    "not claim independent university approval."
)
st.info(
    "Cross-cohort enrollment is rejected. A student may be enrolled only in "
    "examinations whose cohort (department, academic year) matches the "
    "student's section-derived cohort. Mismatches are reported as semantic "
    "enrollment-policy violations.",
    title="Enrollment policy",
)

with st.expander("Advanced tuning", icon=":material/tune:"):
    st.subheader("Algorithm parameters")
    dsatur_max_search_nodes = st.number_input(
        "DSatur maximum search nodes",
        min_value=1,
        max_value=1_000_000,
        value=int(
            existing.dsatur_max_search_nodes if existing is not None else 10_000
        ),
        step=100,
        help="Bounded search limit; reaching it yields SEARCH_LIMIT_REACHED.",
    )
    sa_defaults = (
        existing.sa_config
        if existing is not None
        else SimulatedAnnealingConfig()
    )
    with st.container(border=True):
        st.markdown("**Simulated Annealing parameters**")
        st.caption(
            "Engine defaults: initial temperature 100, minimum 0.1, cooling 0.95, "
            "500 iterations per temperature, 50,000 maximum iterations, seed 0. "
            "For a faster interactive demo, reduce the iteration limits."
        )
        col1, col2, col3 = st.columns(3)
        with col1:
            initial_temperature = st.number_input(
                "Initial temperature",
                min_value=0.001,
                max_value=1_000_000.0,
                value=float(sa_defaults.initial_temperature),
                step=1.0,
                format="%.3f",
            )
            minimum_temperature = st.number_input(
                "Minimum temperature",
                min_value=0.001,
                max_value=1_000_000.0,
                value=float(sa_defaults.minimum_temperature),
                step=0.1,
                format="%.3f",
            )
        with col2:
            cooling_rate = st.number_input(
                "Cooling rate",
                min_value=0.001,
                max_value=0.999,
                value=float(sa_defaults.cooling_rate),
                step=0.01,
                format="%.3f",
            )
            iterations_per_temperature = st.number_input(
                "Iterations per temperature",
                min_value=1,
                max_value=1_000_000,
                value=int(sa_defaults.iterations_per_temperature),
                step=10,
            )
        with col3:
            max_iterations = st.number_input(
                "Maximum iterations",
                min_value=1,
                max_value=10_000_000,
                value=int(sa_defaults.max_iterations),
                step=100,
            )
            seed = st.number_input(
                "Random seed",
                min_value=0,
                max_value=2_147_483_647,
                value=int(sa_defaults.seed),
                step=1,
            )

    st.subheader("Soft objective weights")
    st.caption(
        "Weights apply to the five normalized soft objective components; lower "
        "weighted total cost is better."
    )
    weights = (
        existing.objective_config.weights if existing is not None else ObjectiveWeights()
    )
    objective_config_existing = (
        existing.objective_config if existing is not None else ObjectiveConfig()
    )
    weight_columns = st.columns(5)
    weight_inputs = {}
    for column, (name, label, value) in zip(
        weight_columns,
        [
            ("fairness", "Fairness", weights.fairness),
            ("utilization", "Utilization", weights.utilization),
            ("fragmentation", "Fragmentation", weights.fragmentation),
            ("convenience", "Convenience", weights.convenience),
            ("compactness", "Compactness", weights.compactness),
        ],
    ):
        with column:
            weight_inputs[name] = st.number_input(
                label,
                min_value=0.0,
                max_value=100.0,
                value=float(value),
                step=0.1,
            )
    st.subheader("Objective thresholds")
    col1, col2 = st.columns(2, gap="large")
    with col1:
        fairness_round_unit = st.selectbox(
            "Fairness round unit",
            options=["timeslot", "day"],
            index=(
                0
                if objective_config_existing.fairness_round_unit == "timeslot"
                else 1
            ),
        )
        max_exams_per_student_per_day = st.number_input(
            "Soft target: max exams per student per day",
            min_value=1,
            max_value=10,
            value=int(
                objective_config_existing.max_exams_per_student_per_day
            ),
            step=1,
        )
        same_day_gap_threshold_minutes = st.number_input(
            "Soft same-day gap threshold (minutes)",
            min_value=0,
            max_value=720,
            value=int(
                objective_config_existing.same_day_gap_threshold_minutes
            ),
            step=15,
        )
    with col2:
        convenience_load_weight = st.number_input(
            "Convenience load weight",
            min_value=0.0,
            max_value=100.0,
            value=float(objective_config_existing.convenience_load_weight),
            step=0.1,
        )
        convenience_gap_weight = st.number_input(
            "Convenience gap weight",
            min_value=0.0,
            max_value=100.0,
            value=float(objective_config_existing.convenience_gap_weight),
            step=0.1,
        )
        compactness_day_weight = st.number_input(
            "Compactness day weight",
            min_value=0.0,
            max_value=100.0,
            value=float(objective_config_existing.compactness_day_weight),
            step=0.1,
        )
        compactness_span_weight = st.number_input(
            "Compactness span weight",
            min_value=0.0,
            max_value=100.0,
            value=float(objective_config_existing.compactness_span_weight),
            step=0.1,
        )


if st.button(
    "Save configuration and build problem",
    type="primary",
    icon=":material/save:",
    key="configuration_save",
):
    try:
        allowed_pairs: list[tuple[str, str]] = []
        if selected_mode is RoomSharingPolicyMode.ALLOWED_PAIRS:
            for raw_token in allowed_pairs_text.split(","):
                token = raw_token.strip()
                if not token:
                    continue
                parts = [part.strip() for part in token.split(":")]
                if len(parts) != 2 or not all(parts):
                    raise ValueError(
                        "Allowed pairs must use EXAM_A:EXAM_B comma-separated "
                        f"syntax; invalid token: '{token}'."
                    )
                allowed_pairs.append((parts[0], parts[1]))
            if not allowed_pairs:
                raise ValueError(
                    "Allowed-pairs policy mode requires at least one "
                    "EXAM_A:EXAM_B pair."
                )
        sharing_config = RoomSharingPolicyConfiguration(
            mode=selected_mode,
            allowed_pairs=tuple(allowed_pairs),
            verification_status=(
                "USER_PROVIDED_NOT_INDEPENDENTLY_VERIFIED"
                if selected_mode is not RoomSharingPolicyMode.UNCONFIGURED
                else "UNCONFIGURED"
            ),
        )
        if algorithm_label == "First-Fit":
            configured_algorithm = "FIRST_FIT"
            enable_optimization = False
        elif algorithm_label == "DSatur":
            configured_algorithm = "DSATUR"
            enable_optimization = False
        else:
            configured_algorithm = "DSATUR"
            enable_optimization = True
        configuration = EngineConfiguration(
            capacity_factor=float(capacity_factor),
            min_break_minutes=int(min_break_minutes),
            algorithm=configured_algorithm,
            dsatur_max_search_nodes=int(dsatur_max_search_nodes),
            enable_simulated_annealing=enable_optimization,
            sa_config=SimulatedAnnealingConfig(
                initial_temperature=float(initial_temperature),
                minimum_temperature=float(minimum_temperature),
                cooling_rate=float(cooling_rate),
                iterations_per_temperature=int(iterations_per_temperature),
                max_iterations=int(max_iterations),
                seed=int(seed),
            ),
            objective_config=ObjectiveConfig(
                weights=ObjectiveWeights(
                    fairness=float(weight_inputs["fairness"]),
                    utilization=float(weight_inputs["utilization"]),
                    fragmentation=float(weight_inputs["fragmentation"]),
                    convenience=float(weight_inputs["convenience"]),
                    compactness=float(weight_inputs["compactness"]),
                ),
                fairness_round_unit=fairness_round_unit,
                max_exams_per_student_per_day=int(
                    max_exams_per_student_per_day
                ),
                same_day_gap_threshold_minutes=int(
                    same_day_gap_threshold_minutes
                ),
                convenience_load_weight=float(convenience_load_weight),
                convenience_gap_weight=float(convenience_gap_weight),
                compactness_day_weight=float(compactness_day_weight),
                compactness_span_weight=float(compactness_span_weight),
            ),
            room_sharing=sharing_config,
            enrollment_policy=EnrollmentPolicy(),
        )
        problem = configuration.build_problem(dataset)
        save_configuration(configuration, problem)
        st.success(
            "Configuration saved and scheduling problem built. Previous run "
            "results were cleared.",
            title="Configuration saved",
        )
    except SemanticValidationError as error:
        st.error(
            "Semantic validation failed; configuration was not saved.",
            title="Semantic validation failed",
        )
        for issue in error.issues:
            st.write(f"- **{issue.code}**: {issue.message}")
    except (ValidationError, ValueError) as error:
        st.error(
            f"Configuration is invalid: {error}",
            title="Invalid configuration",
        )

saved = get_configuration()
if saved is not None:
    st.subheader("Saved configuration", icon=":material/history:")
    with st.container(border=True):
        metadata = saved.to_dict()
        policy_name = metadata["room_sharing"]["policy_name"]
        policy_label = (
            str(policy_name).replace("_", " ").capitalize()
            if policy_name
            else "Unconfigured"
        )
        with st.container(horizontal=True):
            st.badge(saved.algorithm, color="blue")
            st.badge(
                (
                    "Simulated Annealing enabled"
                    if saved.enable_simulated_annealing
                    else "Simulated Annealing disabled"
                ),
                color="green" if saved.enable_simulated_annealing else "gray",
            )
            st.badge(
                policy_label,
                color=(
                    "gray"
                    if saved.room_sharing.mode
                    is RoomSharingPolicyMode.UNCONFIGURED
                    else "orange"
                ),
            )
        st.caption(
            f"Capacity factor: **{saved.capacity_factor}** · "
            f"Minimum break: **{saved.min_break_minutes} minutes**"
        )
        st.caption(
            "Results are stored only for this running Streamlit session."
        )
        st.page_link(
            "pages/3_Results.py",
            label="Open timetable",
            icon=":material/calendar_view_week:",
        )
