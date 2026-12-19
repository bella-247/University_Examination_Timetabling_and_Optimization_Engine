
import streamlit as st


# ==================================================
# PAGE HEADER
# ==================================================

st.title("Configuration")
st.caption(
    "Define scheduling constraints and algorithm parameters "
    "before generating an examination timetable."
)

st.divider()


# ==================================================
# ALGORITHM SELECTION
# ==================================================

st.subheader("Scheduling Algorithm")

st.caption(
    "Choose the algorithm that will generate your examination timetable."
)

algorithm = st.selectbox(
    "Algorithm",
    options=[
        "First-Fit",
        "DSatur",
        "Simulated Annealing",
    ],
    index=1,
    help=(
        "First-Fit uses greedy assignment. DSatur uses graph coloring "
        "with bounded backtracking. Simulated Annealing improves "
        "an existing feasible schedule."
    ),
)

algorithm_descriptions = {
    "First-Fit": (
        "A greedy algorithm that assigns each examination to the first "
        "available feasible timeslot and room."
    ),
    "DSatur": (
        "A graph-coloring heuristic that prioritizes examinations "
        "with the highest saturation degree, using bounded backtracking."
    ),
    "Simulated Annealing": (
        "A metaheuristic that searches for a lower-penalty timetable "
        "while preserving hard scheduling constraints."
    ),
}

with st.container(border=True):
    st.markdown(f"**{algorithm}**")
    st.write(algorithm_descriptions[algorithm])


st.write("")


# ==================================================
# SCHEDULING CONSTRAINTS
# ==================================================

st.subheader("Scheduling Constraints")

st.caption(
    "Configure the rules that govern examination assignments."
)

with st.container(border=True):

    st.markdown("**General Constraints**")

    max_exams_per_day = st.number_input(
        "Maximum examinations per student per day",
        min_value=1,
        max_value=10,
        value=3,
        step=1,
        help="Limits how many examinations a student can take in one day.",
    )

    min_break_minutes = st.number_input(
        "Minimum break between examinations (minutes)",
        min_value=0,
        max_value=240,
        value=30,
        step=15,
        help="Minimum required break between a student's examinations.",
    )

    st.divider()

    st.markdown("**Resource Constraints**")

    enforce_room_capacity = st.checkbox(
        "Enforce room capacity",
        value=True,
        help="A room must have enough seats for all students taking an exam.",
    )

    enforce_room_availability = st.checkbox(
        "Enforce room availability",
        value=True,
        help="An examination can only use a room during its available timeslots.",
    )

    enforce_exam_eligibility = st.checkbox(
        "Enforce examination timeslot eligibility",
        value=True,
        help="An examination can only be assigned to an eligible timeslot.",
    )


st.write("")


# ==================================================
# OPTIMIZATION PARAMETERS
# ==================================================

st.subheader("Algorithm Parameters")

st.caption(
    "Additional parameters depend on the selected scheduling algorithm."
)

if algorithm == "First-Fit":

    with st.container(border=True):
        st.markdown("**First-Fit Configuration**")

        st.info(
            "First-Fit follows a fixed greedy assignment strategy. "
            "There are no additional optimization parameters."
        )


elif algorithm == "DSatur":

    with st.container(border=True):
        st.markdown("**DSatur Configuration**")

        max_search_nodes = st.number_input(
            "Maximum search nodes",
            min_value=100,
            max_value=1_000_000,
            value=10_000,
            step=1000,
            help="Maximum number of search states explored during backtracking.",
        )

        st.caption(
            "A larger search limit may improve the chance of finding "
            "a feasible schedule, but increases execution time."
        )


elif algorithm == "Simulated Annealing":

    with st.container(border=True):
        st.markdown("**Simulated Annealing Configuration**")

        initial_temperature = st.number_input(
            "Initial temperature",
            min_value=0.1,
            max_value=1000.0,
            value=100.0,
            step=10.0,
        )

        cooling_rate = st.number_input(
            "Cooling rate",
            min_value=0.001,
            max_value=0.999,
            value=0.95,
            step=0.01,
            format="%.3f",
            help="Geometric cooling factor applied after each temperature update.",
        )

        iterations = st.number_input(
            "Iterations",
            min_value=100,
            max_value=1_000_000,
            value=10_000,
            step=1000,
        )

        random_seed = st.number_input(
            "Random seed",
            min_value=0,
            max_value=2_147_483_647,
            value=42,
            step=1,
            help="Allows reproducible optimization runs.",
        )


st.write("")


# ==================================================
# SOFT CONSTRAINT WEIGHTS
# ==================================================

st.subheader("Optimization Objectives")

st.caption(
    "Weights determine the relative importance of timetable quality penalties."
)

with st.container(border=True):

    consecutive_penalty = st.number_input(
        "Consecutive examination penalty (P1)",
        min_value=0.0,
        max_value=100.0,
        value=5.0,
        step=0.5,
    )

    same_day_penalty = st.number_input(
        "Same-day examination penalty (P2)",
        min_value=0.0,
        max_value=100.0,
        value=1.0,
        step=0.5,
    )

    daily_load_penalty = st.number_input(
        "Daily examination load penalty (P3)",
        min_value=0.0,
        max_value=100.0,
        value=3.0,
        step=0.5,
    )


st.write("")


# ==================================================
# CONFIGURATION SUMMARY
# ==================================================

st.subheader("Configuration Summary")

with st.container(border=True):

    summary_col1, summary_col2 = st.columns(2)

    with summary_col1:
        st.markdown("**Selected Algorithm**")
        st.write(algorithm)

        st.markdown("**Maximum Exams per Day**")
        st.write(max_exams_per_day)

        st.markdown("**Minimum Break**")
        st.write(f"{min_break_minutes} minutes")

    with summary_col2:
        st.markdown("**Optimization Weights**")
        st.write(
            f"P1: {consecutive_penalty} · "
            f"P2: {same_day_penalty} · "
            f"P3: {daily_load_penalty}"
        )

        st.markdown("**Room Capacity Enforcement**")
        st.write("Enabled" if enforce_room_capacity else "Disabled")

        st.markdown("**Room Availability Enforcement**")
        st.write("Enabled" if enforce_room_availability else "Disabled")


st.divider()

st.info(
    "Configuration is currently stored only in the page state. "
    "Saving and passing these settings to the scheduling engine "
    "will be implemented when we build the service layer."
)

st.caption("Examination Scheduler · Scheduling Configuration")
