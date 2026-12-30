import streamlit as st


@st.dialog(
    "Page guide",
    width="medium",
    position="right",
    icon=":material/help:",
)
def _show_page_guide(title: str, description: str, guidance: str) -> None:
    st.subheader(title)
    st.write(description)
    st.write(guidance)


def render_page_header(
    *,
    eyebrow: str,
    title: str,
    description: str | None = None,
    help_content: str | None = None,
) -> None:
    description_text = description or (
        f"Use this page to work with {title.lower()}."
    )
    left, right = st.columns([8, 1], vertical_alignment="center")
    with left:
        st.caption(eyebrow)
        st.title(title)
    with right:
        if st.button(
            "",
            icon=":material/help:",
            help="Open this page's guide",
            key=f"page_guide_{title.lower().replace(' ', '_')}",
        ):
            _show_page_guide(
                title,
                description_text,
                help_content or "Follow the main action shown on this page.",
            )
    if description:
        st.write(description)
