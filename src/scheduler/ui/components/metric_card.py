from collections.abc import Sequence
from dataclasses import dataclass

import streamlit as st


@dataclass(frozen=True)
class MetricSpec:
    label: str
    value: str | int | float
    help: str | None = None


def render_metric_grid(
    metrics: Sequence[MetricSpec],
    *,
    columns: int = 4,
) -> None:
    if not metrics:
        return
    with st.grid(min(columns, len(metrics)), gap="small"):
        for metric in metrics:
            st.metric(
                metric.label,
                metric.value,
                help=metric.help,
                border=True,
            )
