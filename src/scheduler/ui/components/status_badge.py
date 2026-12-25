from typing import Any, Literal, cast

import streamlit as st

from scheduler.ui.formatting import policy_status_style, scheduling_status_style

BadgeColor = Literal[
    "red",
    "orange",
    "yellow",
    "blue",
    "green",
    "violet",
    "gray",
    "grey",
    "primary",
]


def render_status_badge(
    status: Any,
    *,
    kind: str = "scheduling",
    icon: str | None = None,
) -> None:
    if kind == "policy":
        style = policy_status_style(status)
    elif kind == "scheduling":
        style = scheduling_status_style(status)
    else:
        raise ValueError("kind must be 'scheduling' or 'policy'.")
    st.badge(
        style.label,
        color=cast(BadgeColor, style.tone),
        icon=icon,
    )
