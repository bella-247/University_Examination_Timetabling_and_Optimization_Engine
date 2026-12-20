import pandas as pd

from scheduler.ui.charts import (
    grouped_horizontal_bar_chart_option,
    horizontal_bar_chart_option,
)


def test_horizontal_bar_chart_uses_dataset_source():
    frame = pd.DataFrame(
        {
            "Algorithm": ["First-Fit", "DSatur"],
            "Objective Total": [4.2, 1.3],
            "Ignored": ["a", "b"],
        },
        index=[10, 11],
    )

    option = horizontal_bar_chart_option(
        frame,
        category_column="Algorithm",
        value_column="Objective Total",
        value_name="Objective total",
    )

    source = option["dataset"]["source"]
    assert list(source.columns) == ["Algorithm", "Objective Total"]
    assert source.index.tolist() == [0, 1]
    assert option["yAxis"]["inverse"] is True
    assert option["series"][0]["type"] == "bar"
    assert option["series"][0]["colorBy"] == "data"
    assert option["series"][0]["encode"] == {
        "x": "Objective Total",
        "y": "Algorithm",
    }


def test_horizontal_bar_chart_applies_value_formatter():
    frame = pd.DataFrame(
        {
            "Algorithm": ["DSatur"],
            "Room utilization": [0.75],
        }
    )

    option = horizontal_bar_chart_option(
        frame,
        category_column="Algorithm",
        value_column="Room utilization",
        value_name="Room utilization",
        value_formatter="percent",
    )

    assert option["tooltip"]["valueFormatter"] == "percent"


def test_grouped_horizontal_bar_chart_builds_one_series_per_column():
    frame = pd.DataFrame(
        {
            "Algorithm": ["First-Fit", "DSatur"],
            "Scheduled": [2, 4],
            "Unscheduled": [2, 0],
        }
    )

    option = grouped_horizontal_bar_chart_option(
        frame,
        category_column="Algorithm",
        series_columns=("Scheduled", "Unscheduled"),
        value_name="Examinations",
    )

    assert option["legend"] == {"top": 0}
    assert [series["name"] for series in option["series"]] == [
        "Scheduled",
        "Unscheduled",
    ]
    assert [series["encode"]["x"] for series in option["series"]] == [
        "Scheduled",
        "Unscheduled",
    ]
    assert list(option["dataset"]["source"].columns) == [
        "Algorithm",
        "Scheduled",
        "Unscheduled",
    ]
