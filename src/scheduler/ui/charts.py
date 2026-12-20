from collections.abc import Sequence
from typing import Any

import pandas as pd


def horizontal_bar_chart_option(
    dataframe: pd.DataFrame,
    *,
    category_column: str,
    value_column: str,
    value_name: str,
    value_formatter: str | None = None,
) -> dict[str, Any]:
    chart_data = dataframe[[category_column, value_column]].reset_index(
        drop=True
    )
    tooltip: dict[str, Any] = {
        "trigger": "axis",
        "axisPointer": {"type": "shadow"},
    }
    if value_formatter is not None:
        tooltip["valueFormatter"] = value_formatter
    return {
        "tooltip": tooltip,
        "grid": {
            "left": 16,
            "right": 28,
            "top": 28,
            "bottom": 56,
            "containLabel": True,
        },
        "dataset": {"source": chart_data},
        "xAxis": {
            "type": "value",
            "name": value_name,
            "nameLocation": "middle",
            "nameGap": 30,
        },
        "yAxis": {
            "type": "category",
            "inverse": True,
            "axisTick": {"show": False},
        },
        "series": [
            {
                "type": "bar",
                "colorBy": "data",
                "barMaxWidth": 32,
                "encode": {
                    "x": value_column,
                    "y": category_column,
                },
            }
        ],
    }


def grouped_horizontal_bar_chart_option(
    dataframe: pd.DataFrame,
    *,
    category_column: str,
    series_columns: Sequence[str],
    value_name: str,
) -> dict[str, Any]:
    chart_data = dataframe[[category_column, *series_columns]].reset_index(
        drop=True
    )
    return {
        "legend": {"top": 0},
        "tooltip": {
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
        },
        "grid": {
            "left": 16,
            "right": 28,
            "top": 44,
            "bottom": 56,
            "containLabel": True,
        },
        "dataset": {"source": chart_data},
        "xAxis": {
            "type": "value",
            "name": value_name,
            "nameLocation": "middle",
            "nameGap": 30,
        },
        "yAxis": {
            "type": "category",
            "inverse": True,
            "axisTick": {"show": False},
        },
        "series": [
            {
                "type": "bar",
                "name": column,
                "barMaxWidth": 24,
                "encode": {
                    "x": column,
                    "y": category_column,
                },
            }
            for column in series_columns
        ],
    }
