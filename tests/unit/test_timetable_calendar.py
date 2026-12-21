import re

from scheduler.ui.components.timetable_calendar import (
    _CALENDAR_CSS,
    _CALENDAR_HTML,
    _CALENDAR_JS,
)


def test_timetable_tabs_are_wired_to_matching_panels():
    tab_pairs = re.findall(
        r'<button[^>]*role="tab"[^>]*id="([^"]+)"[^>]*'
        r'aria-controls="([^"]+)"',
        _CALENDAR_HTML,
    )

    assert tab_pairs == [
        ("tt-tab-calendar", "tt-panel-calendar"),
        ("tt-tab-timeline", "tt-panel-timeline"),
        ("tt-tab-loadmap", "tt-panel-loadmap"),
        ("tt-tab-agenda", "tt-panel-agenda"),
        ("tt-tab-rooms", "tt-panel-rooms"),
    ]
    assert 'role="tablist"' in _CALENDAR_HTML
    for tab_id, panel_id in tab_pairs:
        assert (
            f'id="{panel_id}" data-panel="{panel_id.removeprefix("tt-panel-")}" '
            f'role="tabpanel" aria-labelledby="{tab_id}"'
        ) in _CALENDAR_HTML
    assert 'aria-pressed="true"' not in _CALENDAR_HTML


def test_timetable_inspector_is_a_floating_absolute_overlay():
    shell_rule = _CALENDAR_CSS.split(".tt-shell {", 1)[1].split("}", 1)[0]
    inspector_rule = _CALENDAR_CSS.split(".tt-inspector {", 1)[1].split("}", 1)[0]

    assert "position: relative;" in shell_rule
    assert "position: absolute;" in inspector_rule
    assert "pointer-events: none;" in inspector_rule
    assert ".tt-inspector.is-pinned" in _CALENDAR_CSS
    assert "pointer-events: auto;" in _CALENDAR_CSS
    assert ".tt-inspector-empty" not in _CALENDAR_CSS
    assert 'data-role="inspector"' in _CALENDAR_HTML
    assert 'class="tt-inspector"' in _CALENDAR_HTML
    assert "inspectorEmpty" not in _CALENDAR_JS
    assert "positionInspector" in _CALENDAR_JS


def test_timetable_scripts_render_new_views_and_support_tab_keyboard_navigation():
    for fragment in (
        "function renderTimeline()",
        "function renderLoadMap()",
        "function effectiveView()",
        'event.key === "ArrowRight"',
        'event.key === "ArrowLeft"',
        'event.key === "Home"',
        'event.key === "End"',
        'setAttribute("aria-selected"',
        "renderTimeline();",
        "renderLoadMap();",
    ):
        assert fragment in _CALENDAR_JS
    assert ".tt-card-dept" in _CALENDAR_CSS
    assert "tt-card-meta tt-card-dept" in _CALENDAR_JS
    assert "tt-card-code" in _CALENDAR_JS
