import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

st.set_page_config(
    page_title="Examination Scheduler",
    page_icon=":material/school:",
    layout="wide",
    initial_sidebar_state="expanded",
)

from scheduler.ui.navigation import get_navigation

st.markdown(
    """
    <style>
        [data-testid="stSidebarContent"] {
            display: flex;
            flex-direction: column;
        }
        [data-testid="stSidebarUserContent"] {
            order: -1;
            padding-bottom: 0;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("## Examination Scheduler")
    st.caption("UNIVERSITY TIMETABLING SYSTEM")

navigation = get_navigation()
navigation.run()
