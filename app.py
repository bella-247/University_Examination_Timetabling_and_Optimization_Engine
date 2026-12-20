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

with st.sidebar:
    st.markdown("### :material/school: Examination Scheduler")
    st.caption("University Timetabling System")

navigation = get_navigation()
navigation.run()
