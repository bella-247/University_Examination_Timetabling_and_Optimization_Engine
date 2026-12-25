import streamlit as st


def render_page_header(
    *,
    eyebrow: str,
    title: str,
    description: str | None = None,
) -> None:
    st.caption(eyebrow)
    st.title(title)
    if description:
        st.write(description)
