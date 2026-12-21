import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

st.set_page_config(
    page_title="Examination scheduler",
    page_icon=":material/school:",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    [data-testid="stSidebarContent"] {
        display: flex;
        flex-direction: column;
    }
    [data-testid="stSidebarHeader"] { order: 0; flex: 0 0 auto; }
    [data-testid="stSidebarUserContent"] { order: 1; flex: 0 0 auto; }
    [data-testid="stSidebarNav"] { order: 2; flex: 0 0 auto; }
    </style>
    """,
    unsafe_allow_html=True,
)

from scheduler.ui.navigation import get_navigation

with st.sidebar:
    st.markdown("### Examination scheduler")
    st.caption("Timetabling & optimization")

navigation = get_navigation()
navigation.run()
