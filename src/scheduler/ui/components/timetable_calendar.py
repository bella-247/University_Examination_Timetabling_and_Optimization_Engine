from collections.abc import Sequence
from datetime import date
from typing import Any

import streamlit as st

from scheduler.services import (
    RoomOccupancyEntry,
    TimetableCalendarEvent,
    TimetableCalendarView,
)
from scheduler.ui.calendar_payload import build_timetable_calendar_payload

_CALENDAR_HTML = """
<div class="tt-shell" role="region" aria-label="Examination timetable">
  <div class="tt-toolbar">
    <div class="tt-summary">
      <p class="tt-kicker">Schedule at a glance</p>
      <p class="tt-summary-line" data-role="summary">Preparing the timetable.</p>
    </div>
    <div class="tt-viewswitch" role="group" aria-label="Timetable view">
      <button type="button" data-view="calendar" aria-pressed="true">Calendar</button>
      <button type="button" data-view="agenda" aria-pressed="false">Agenda</button>
      <button type="button" data-view="rooms" aria-pressed="false">Room board</button>
    </div>
  </div>
  <section class="tt-inspector" aria-live="polite" aria-atomic="true">
    <div class="tt-inspector-empty" data-role="inspector-empty">
      <p class="tt-inspector-label">Examination brief</p>
      <p class="tt-inspector-hint">Hover or focus a card to preview. Select a card to pin it. Press Esc to clear.</p>
    </div>
    <div class="tt-inspector-content" data-role="inspector-content" hidden></div>
  </section>
  <div class="tt-panel" data-panel="calendar">
    <div class="tt-calendar-scroll">
      <table class="tt-calendar" data-role="calendar" aria-label="Examination timetable by date and period"></table>
    </div>
    <p class="tt-footnote" data-role="calendar-note"></p>
  </div>
  <div class="tt-panel" data-panel="agenda" hidden>
    <div class="tt-agenda" data-role="agenda"></div>
  </div>
  <div class="tt-panel" data-panel="rooms" hidden>
    <div class="tt-roomboard" data-role="roomboard"></div>
  </div>
  <section class="tt-unscheduled" data-role="unscheduled-wrap" hidden>
    <div class="tt-section-heading">
      <div>
        <p class="tt-kicker">Outside the grid</p>
        <h4 class="tt-section-title">Unscheduled examinations</h4>
      </div>
      <span class="tt-count" data-role="unscheduled-count"></span>
    </div>
    <div class="tt-unscheduled-list" data-role="unscheduled"></div>
  </section>
</div>
"""

_CALENDAR_CSS = """
:host {
  color: var(--st-text-color);
  font-family: var(--st-font);
}

* {
  box-sizing: border-box;
}

.tt-shell {
  display: flex;
  flex-direction: column;
  gap: 14px;
  color: var(--st-text-color);
  font-family: var(--st-font);
  font-size: var(--st-base-font-size);
}

.tt-toolbar,
.tt-section-heading,
.tt-agenda-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 14px;
  flex-wrap: wrap;
}

.tt-kicker {
  margin: 0 0 4px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.13em;
  line-height: 1.3;
  text-transform: uppercase;
  opacity: 0.58;
}

.tt-summary-line {
  margin: 0;
  font-size: 14px;
  line-height: 1.45;
}

.tt-viewswitch {
  display: inline-flex;
  gap: 2px;
  padding: 3px;
  border: 1px solid var(--st-border-color);
  border-radius: 999px;
  background: var(--st-secondary-background-color);
}

.tt-viewswitch button {
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--st-text-color);
  cursor: pointer;
  font: inherit;
  font-size: 12px;
  font-weight: 600;
  padding: 6px 11px;
  transition: background 120ms ease, color 120ms ease;
}

.tt-viewswitch button:hover {
  background: var(--st-background-color);
}

.tt-viewswitch button.is-active {
  background: var(--st-primary-color);
  color: #fff;
}

.tt-viewswitch button:focus-visible,
.tt-card:focus-visible,
.tt-clear:focus-visible {
  outline: 2px solid var(--st-primary-color);
  outline-offset: 2px;
}

.tt-inspector {
  min-height: 86px;
  padding: 14px 16px;
  border: 1px solid var(--st-border-color);
  border-left: 3px solid var(--st-primary-color);
  border-radius: var(--st-base-radius);
  background: var(--st-secondary-background-color);
}

.tt-inspector-empty {
  display: flex;
  flex-direction: column;
  gap: 2px;
  justify-content: center;
  min-height: 54px;
}

.tt-inspector-label {
  margin: 0;
  font-family: var(--st-heading-font);
  font-size: 1.05rem;
  font-weight: 600;
  line-height: 1.25;
}

.tt-inspector-hint {
  margin: 0;
  max-width: 64ch;
  font-size: 12.5px;
  line-height: 1.5;
  opacity: 0.68;
}

.tt-inspector-content {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.tt-inspector-top {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.tt-inspector-title {
  margin: 0;
  font-family: var(--st-heading-font);
  font-size: 1.3rem;
  font-weight: 600;
  line-height: 1.2;
}

.tt-inspector-actions {
  margin-left: auto;
}

.tt-status-chip,
.tt-chip {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 600;
  letter-spacing: 0.02em;
  line-height: 1.3;
  padding: 3px 8px;
}

.tone-green {
  background: var(--st-green-background-color);
  color: var(--st-green-text-color);
}

.tone-orange {
  background: var(--st-orange-background-color);
  color: var(--st-orange-text-color);
}

.tone-red {
  background: var(--st-red-background-color);
  color: var(--st-red-text-color);
}

.tone-gray {
  background: var(--st-gray-background-color);
  color: var(--st-gray-text-color);
}

.tt-code {
  border-radius: 6px;
  background: var(--st-code-background-color);
  color: var(--st-code-text-color);
  font-family: var(--st-code-font);
  font-size: 10.5px;
  padding: 2px 6px;
}

.tt-clear {
  border: 1px solid var(--st-border-color);
  border-radius: 999px;
  background: transparent;
  color: var(--st-text-color);
  cursor: pointer;
  font: inherit;
  font-size: 11px;
  font-weight: 600;
  padding: 4px 9px;
}

.tt-clear:hover {
  background: var(--st-background-color);
}

.tt-detail-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px 20px;
  margin: 0;
}

.tt-detail {
  min-width: 0;
}

.tt-detail-label {
  margin: 0 0 2px;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.1em;
  line-height: 1.35;
  text-transform: uppercase;
  opacity: 0.55;
}

.tt-detail-value {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.45;
}

.tt-room-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.tt-room-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  list-style: none;
  margin: 0;
  padding: 0;
}

.tt-room-item {
  border: 1px solid var(--st-border-color);
  border-radius: 7px;
  background: var(--st-background-color);
  font-size: 11.5px;
  line-height: 1.35;
  padding: 3px 7px;
}

.tt-panel[hidden] {
  display: none;
}

.tt-calendar-scroll,
.tt-roomboard {
  overflow-x: auto;
  border: 1px solid var(--st-border-color);
  border-radius: var(--st-base-radius);
  background: var(--st-background-color);
}

.tt-calendar,
.tt-room-table {
  width: 100%;
  min-width: 720px;
  border-collapse: separate;
  border-spacing: 0;
}

.tt-calendar thead th,
.tt-room-table thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  border-bottom: 1px solid var(--st-border-color);
  background: var(--st-secondary-background-color);
  color: var(--st-text-color);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.1em;
  line-height: 1.35;
  padding: 8px 10px;
  text-align: left;
  text-transform: uppercase;
}

.tt-calendar thead th:first-child,
.tt-room-table thead th:first-child {
  left: 0;
  z-index: 4;
}

.tt-calendar thead th.tt-corner,
.tt-calendar tbody th,
.tt-room-table thead th:first-child {
  min-width: 138px;
}

.tt-calendar tbody th,
.tt-room-table tbody th {
  position: sticky;
  left: 0;
  z-index: 1;
  border-top: 1px solid var(--st-border-color);
  border-right: 1px solid var(--st-border-color);
  background: var(--st-background-color);
  padding: 10px;
  text-align: left;
  vertical-align: top;
}

.tt-date-head {
  min-width: 210px;
}

.tt-date-head.is-focus {
  box-shadow: inset 0 -3px 0 var(--st-primary-color);
}

.tt-date-weekday,
.tt-date-count {
  display: block;
  font-size: 9.5px;
  font-weight: 600;
  letter-spacing: 0.1em;
  line-height: 1.4;
  opacity: 0.58;
  text-transform: uppercase;
}

.tt-date-day {
  display: inline-block;
  margin-right: 3px;
  font-family: var(--st-heading-font);
  font-size: 1.15rem;
  font-weight: 600;
  letter-spacing: 0;
  line-height: 1.1;
  opacity: 1;
  text-transform: none;
}

.tt-date-month {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
  opacity: 0.78;
  text-transform: uppercase;
}

.tt-date-count {
  margin-top: 3px;
  font-weight: 500;
  letter-spacing: 0.02em;
  text-transform: none;
}

.tt-period-name {
  display: block;
  font-size: 12.5px;
  font-weight: 600;
  line-height: 1.35;
}

.tt-period-time {
  display: block;
  margin-top: 2px;
  color: var(--st-text-color);
  font-family: var(--st-code-font);
  font-size: 10.5px;
  line-height: 1.4;
  opacity: 0.68;
}

.tt-overlap {
  display: inline-block;
  margin-top: 5px;
  border-radius: 999px;
  background: var(--st-orange-background-color);
  color: var(--st-orange-text-color);
  font-size: 9.5px;
  font-weight: 600;
  line-height: 1.3;
  padding: 2px 6px;
}

.tt-slot {
  min-width: 210px;
  border-top: 1px solid var(--st-border-color);
  border-left: 1px solid var(--st-border-color);
  padding: 7px;
  text-align: left;
  vertical-align: top;
}

.tt-slot.is-focus {
  background: color-mix(in srgb, var(--st-primary-color) 4%, var(--st-background-color));
}

.tt-empty {
  display: block;
  padding: 4px 3px;
  font-size: 12px;
  opacity: 0.22;
}

.tt-card {
  display: flex;
  flex-direction: column;
  gap: 3px;
  width: 100%;
  margin: 0 0 6px;
  padding: 8px 9px 8px 10px;
  border: 1px solid var(--st-border-color);
  border-left: 3px solid var(--st-primary-color);
  border-radius: 9px;
  background: var(--st-secondary-background-color);
  color: var(--st-text-color);
  cursor: pointer;
  font: inherit;
  text-align: left;
  transition: background 120ms ease, border-color 120ms ease;
}

.tt-card:last-child {
  margin-bottom: 0;
}

.tt-card:hover,
.tt-card.is-pinned {
  border-color: var(--st-primary-color);
  background: var(--st-background-color);
}

.tt-card.is-pinned {
  box-shadow: inset 0 0 0 1px var(--st-primary-color);
}

.tt-card-title {
  font-size: 12.5px;
  font-weight: 600;
  line-height: 1.3;
  overflow-wrap: anywhere;
}

.tt-card-time {
  color: var(--st-text-color);
  font-family: var(--st-code-font);
  font-size: 10.5px;
  line-height: 1.4;
  opacity: 0.8;
}

.tt-card-meta {
  color: var(--st-text-color);
  font-size: 10.5px;
  line-height: 1.4;
  opacity: 0.62;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tt-card-agenda {
  margin: 0;
  padding: 11px 12px 11px 13px;
}

.tt-card-agenda .tt-card-title {
  font-size: 14px;
}

.tt-card-agenda .tt-card-time,
.tt-card-agenda .tt-card-meta {
  font-size: 12px;
}

.tt-footnote {
  margin: 7px 2px 0;
  color: var(--st-text-color);
  font-size: 11.5px;
  line-height: 1.45;
  opacity: 0.58;
}

.tt-agenda-day {
  padding-bottom: 14px;
}

.tt-agenda-day + .tt-agenda-day {
  border-top: 1px solid var(--st-border-color);
  margin-top: 16px;
  padding-top: 16px;
}

.tt-agenda-date {
  margin: 0;
  font-family: var(--st-heading-font);
  font-size: 1.05rem;
  font-weight: 600;
  line-height: 1.25;
}

.tt-agenda-count {
  color: var(--st-text-color);
  font-size: 11px;
  opacity: 0.6;
}

.tt-agenda-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 9px;
}

.tt-room-table th,
.tt-room-table td {
  padding: 9px 10px;
  text-align: left;
  vertical-align: top;
}

.tt-room-table tbody td {
  border-top: 1px solid var(--st-border-color);
  font-size: 12px;
  line-height: 1.4;
}

.tt-room-table tbody tr:hover td {
  background: color-mix(in srgb, var(--st-primary-color) 3%, var(--st-background-color));
}

.tt-room-table tbody tr.is-over-capacity td {
  background: color-mix(in srgb, var(--st-red-color) 6%, var(--st-background-color));
}

.tt-room-table tbody tr.is-focus td {
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--st-primary-color) 38%, transparent);
}

.tt-cell-strong {
  display: block;
  font-weight: 600;
}

.tt-cell-meta {
  display: block;
  margin-top: 2px;
  font-size: 10.5px;
  opacity: 0.62;
}

.tt-nowrap {
  white-space: nowrap;
}

.tt-room-name {
  font-weight: 600;
}

.tt-count {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  border: 1px solid var(--st-border-color);
  border-radius: 999px;
  background: var(--st-background-color);
  color: var(--st-text-color);
  font-size: 10.5px;
  font-weight: 600;
  padding: 3px 8px;
}

.tt-unscheduled {
  margin-top: 2px;
  padding: 14px;
  border: 1px dashed var(--st-border-color);
  border-radius: var(--st-base-radius);
  background: var(--st-secondary-background-color);
}

.tt-section-title {
  margin: 0;
  font-family: var(--st-heading-font);
  font-size: 1.05rem;
  font-weight: 600;
  line-height: 1.25;
}

.tt-unscheduled-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 7px;
}

.tt-unscheduled-list .tt-card {
  margin: 0;
}

.tt-empty-state {
  padding: 24px 16px;
  border: 1px solid var(--st-border-color);
  border-radius: var(--st-base-radius);
  background: var(--st-background-color);
  text-align: center;
}

.tt-empty-title {
  margin: 0;
  font-family: var(--st-heading-font);
  font-size: 1.05rem;
  font-weight: 600;
}

.tt-empty-copy {
  margin: 4px 0 0;
  font-size: 12px;
  line-height: 1.5;
  opacity: 0.65;
}

.tt-sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

@media (max-width: 780px) {
  .tt-shell {
    gap: 12px;
  }

  .tt-viewswitch button[data-view="calendar"] {
    display: none;
  }

  .tt-inspector {
    padding: 12px;
  }

  .tt-detail-grid {
    grid-template-columns: 1fr;
  }

  .tt-unscheduled-list {
    grid-template-columns: 1fr;
  }
}

@media (prefers-reduced-motion: reduce) {
  .tt-card,
  .tt-viewswitch button {
    transition: none;
  }
}
"""

_CALENDAR_JS = """
const FALLBACK_COLORS = [
  "#C2410C",
  "#008A7B",
  "#5B5BD6",
  "#B7791F",
  "#BE185D",
  "#0369A1",
  "#4D8A0C",
  "#7C3AED",
];

const cleanups = new WeakMap();

function makeElement(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

function appendEmptyState(container, title, copy) {
  const box = makeElement("div", "tt-empty-state");
  box.append(
    makeElement("p", "tt-empty-title", title),
    makeElement("p", "tt-empty-copy", copy),
  );
  container.append(box);
}

export default function (component) {
  const { data, parentElement } = component;
  const shell = parentElement.querySelector(".tt-shell");
  if (!shell) return;

  const previousCleanup = cleanups.get(parentElement);
  if (previousCleanup) previousCleanup();

  const dates = Array.isArray(data?.dates) ? data.dates : [];
  const periods = Array.isArray(data?.periods) ? data.periods : [];
  const events = Array.isArray(data?.events) ? data.events : [];
  const unscheduled = Array.isArray(data?.unscheduled) ? data.unscheduled : [];
  const roomEntries = Array.isArray(data?.room_entries) ? data.room_entries : [];
  const focusDate = typeof data?.focus_date === "string" ? data.focus_date : "";
  const focusRoomId = typeof data?.focus_room_id === "string" ? data.focus_room_id : "";
  const dateByIso = new Map(dates.map((item) => [item.iso, item]));
  const eventById = new Map(
    [...events, ...unscheduled].map((event) => [String(event.id), event]),
  );

  const host = parentElement.host || parentElement;
  const paletteRaw = getComputedStyle(host)
    .getPropertyValue("--st-chart-categorical-colors")
    .trim();
  const palette = paletteRaw
    ? paletteRaw.split(",").map((value) => value.trim()).filter(Boolean)
    : [];
  const colors = palette.length ? palette : FALLBACK_COLORS;

  const summaryEl = shell.querySelector('[data-role="summary"]');
  const calendarEl = shell.querySelector('[data-role="calendar"]');
  const calendarNote = shell.querySelector('[data-role="calendar-note"]');
  const agendaEl = shell.querySelector('[data-role="agenda"]');
  const roomboardEl = shell.querySelector('[data-role="roomboard"]');
  const unscheduledWrap = shell.querySelector('[data-role="unscheduled-wrap"]');
  const unscheduledEl = shell.querySelector('[data-role="unscheduled"]');
  const unscheduledCount = shell.querySelector('[data-role="unscheduled-count"]');
  const inspectorEmpty = shell.querySelector('[data-role="inspector-empty"]');
  const inspectorContent = shell.querySelector('[data-role="inspector-content"]');
  const viewButtons = Array.from(shell.querySelectorAll("[data-view]"));
  const panels = Array.from(shell.querySelectorAll("[data-panel]"));

  let activeView = "calendar";
  let pinnedId = null;
  let hoveredId = null;

  const media = window.matchMedia("(max-width: 780px)");
  const isNarrow = () => media.matches;

  function departmentColor(index) {
    const numeric = Number.isFinite(Number(index)) ? Number(index) : 0;
    return colors[((numeric % colors.length) + colors.length) % colors.length];
  }

  function formatDate(iso, full) {
    const item = dateByIso.get(iso);
    if (!item) return iso || "No date";
    return full ? item.full : `${item.weekday} ${item.day} ${item.month}`;
  }

  function timeRange(event) {
    if (event.placement === "scheduled") {
      return `${event.start}–${event.end}`;
    }
    return event.placement_label;
  }

  function eventAriaLabel(event) {
    const when =
      event.placement === "scheduled"
        ? `${formatDate(event.date, true)}, ${event.start} to ${event.end}`
        : event.placement_label;
    const rooms = event.room_summary || "No room information";
    return `${event.name}. ${event.department_name}, year ${event.academic_year}. ${when}. ${event.student_count} students. ${rooms}.`;
  }

  function syncPinned() {
    for (const card of shell.querySelectorAll("[data-exam-id]")) {
      const isPinned = card.getAttribute("data-exam-id") === pinnedId;
      card.classList.toggle("is-pinned", isPinned);
      card.setAttribute("aria-pressed", isPinned ? "true" : "false");
    }
  }

  function preview(eventId) {
    hoveredId = eventId ? String(eventId) : null;
    showInspector(pinnedId || hoveredId);
  }

  function clearPreview(eventId) {
    if (hoveredId === String(eventId)) hoveredId = null;
    showInspector(pinnedId || hoveredId);
  }

  function togglePinned(eventId) {
    const nextId = String(eventId);
    pinnedId = pinnedId === nextId ? null : nextId;
    syncPinned();
    showInspector(pinnedId || hoveredId);
  }

  function createCard(event, variant) {
    const card = makeElement(
      "button",
      variant === "agenda" ? "tt-card tt-card-agenda" : "tt-card",
    );
    card.type = "button";
    card.dataset.examId = String(event.id);
    card.setAttribute("aria-pressed", "false");
    card.setAttribute("aria-label", eventAriaLabel(event));
    card.style.borderLeftColor = departmentColor(event.department_color_index);

    card.append(
      makeElement("span", "tt-card-title", event.name),
      makeElement("span", "tt-card-time", timeRange(event)),
      makeElement(
        "span",
        "tt-card-meta",
        `${event.department_id} · ${event.student_count} ${
          event.student_count === 1 ? "student" : "students"
        }`,
      ),
      makeElement("span", "tt-card-meta", event.room_summary),
    );

    card.onclick = () => togglePinned(event.id);
    card.onmouseenter = () => preview(event.id);
    card.onmouseleave = () => clearPreview(event.id);
    card.onfocus = () => preview(event.id);
    card.onblur = () => clearPreview(event.id);
    return card;
  }

  function addDetail(list, label, value) {
    const wrapper = makeElement("div", "tt-detail");
    wrapper.append(
      makeElement("dt", "tt-detail-label", label),
      makeElement("dd", "tt-detail-value", value),
    );
    list.append(wrapper);
  }

  function showInspector(eventId) {
    const event = eventId ? eventById.get(String(eventId)) : null;
    if (!event) {
      inspectorEmpty.hidden = false;
      inspectorContent.hidden = true;
      inspectorContent.replaceChildren();
      return;
    }

    inspectorEmpty.hidden = true;
    inspectorContent.hidden = false;
    inspectorContent.replaceChildren();

    const top = makeElement("div", "tt-inspector-top");
    const status = makeElement(
      "span",
      "tt-status-chip",
      event.zero_enrollment
        ? `${event.placement_label} · No rooms required`
        : event.placement_label,
    );
    status.classList.add(
      event.placement === "scheduled" ? "tone-green" : "tone-orange",
    );
    top.append(status, makeElement("code", "tt-code", event.id));

    if (pinnedId) {
      const actions = makeElement("div", "tt-inspector-actions");
      const clear = makeElement("button", "tt-clear", "Clear");
      clear.type = "button";
      clear.setAttribute("aria-label", "Clear pinned examination");
      clear.onclick = () => {
        pinnedId = null;
        syncPinned();
        showInspector(hoveredId);
      };
      actions.append(clear);
      top.append(actions);
    }

    inspectorContent.append(
      top,
      makeElement("h4", "tt-inspector-title", event.name),
    );

    const details = makeElement("dl", "tt-detail-grid");
    addDetail(
      details,
      "Cohort",
      `${event.department_name} · Year ${event.academic_year}`,
    );
    addDetail(
      details,
      "Sections",
      event.section_labels.length
        ? event.section_labels.join(", ")
        : "No enrolled sections",
    );
    addDetail(details, "Students", String(event.student_count));
    addDetail(
      details,
      "Time",
      event.placement === "scheduled"
        ? `${formatDate(event.date, true)} · ${event.start}–${event.end}`
        : "No assigned time",
    );
    addDetail(details, "Duration", `${event.duration_minutes} minutes`);
    addDetail(details, "Period", event.period_name || "No period");
    inspectorContent.append(details);

    const roomsBlock = makeElement("div", "tt-room-block");
    roomsBlock.append(makeElement("p", "tt-detail-label", "Rooms"));
    if (event.rooms.length) {
      const roomList = makeElement("ul", "tt-room-list");
      for (const room of event.rooms) {
        roomList.append(
          makeElement(
            "li",
            "tt-room-item",
            `${room.name} · ${room.student_count} ${
              room.student_count === 1 ? "student" : "students"
            }`,
          ),
        );
      }
      roomsBlock.append(roomList);
    } else {
      roomsBlock.append(
        makeElement(
          "p",
          "tt-detail-value",
          event.zero_enrollment
            ? "No room allocation is required for this zero-enrollment examination."
            : "No room allocation is recorded for this examination.",
        ),
      );
    }
    inspectorContent.append(roomsBlock);
  }

  function renderSummary() {
    const activeDays = new Set(
      events.map((event) => event.date).filter(Boolean),
    ).size;
    if (summaryEl) {
      summaryEl.textContent = `${events.length} scheduled · ${unscheduled.length} unscheduled · ${activeDays} ${
        activeDays === 1 ? "active day" : "active days"
      } across ${dates.length} ${dates.length === 1 ? "day" : "days"} and ${
        periods.length
      } ${periods.length === 1 ? "period" : "periods"}.`;
    }
  }

  function renderCalendar() {
    calendarEl.replaceChildren();
    if (!dates.length || !periods.length) {
      const row = makeElement("tr");
      const cell = makeElement("td");
      cell.colSpan = Math.max(1, dates.length + 1);
      appendEmptyState(
        cell,
        "No calendar scaffold",
        "Configure at least one time period and one timeslot to draw the timetable.",
      );
      row.append(cell);
      const body = makeElement("tbody");
      body.append(row);
      calendarEl.append(body);
      calendarNote.textContent = "";
      return;
    }

    const eventsBySlot = new Map();
    const eventsByDate = new Map();
    for (const event of events) {
      if (!event.date || !event.period_id) continue;
      const slotKey = `${event.date}|${event.period_id}`;
      if (!eventsBySlot.has(slotKey)) eventsBySlot.set(slotKey, []);
      eventsBySlot.get(slotKey).push(event);
      if (!eventsByDate.has(event.date)) eventsByDate.set(event.date, []);
      eventsByDate.get(event.date).push(event);
    }

    const head = makeElement("thead");
    const headRow = makeElement("tr");
    const corner = makeElement("th", "tt-corner", "Period");
    corner.scope = "col";
    headRow.append(corner);

    for (const item of dates) {
      const header = makeElement("th", "tt-date-head");
      header.scope = "col";
      if (item.iso === focusDate) header.classList.add("is-focus");
      header.append(makeElement("span", "tt-date-weekday", item.weekday));
      const dateLine = makeElement("span");
      dateLine.append(
        makeElement("span", "tt-date-day", item.day),
        makeElement("span", "tt-date-month", item.month),
      );
      header.append(dateLine);
      const count = (eventsByDate.get(item.iso) || []).length;
      header.append(
        makeElement(
          "span",
          "tt-date-count",
          `${count} ${count === 1 ? "exam" : "exams"}`,
        ),
      );
      headRow.append(header);
    }
    head.append(headRow);

    const body = makeElement("tbody");
    for (const period of periods) {
      const row = makeElement("tr");
      const periodHead = makeElement("th");
      periodHead.scope = "row";
      periodHead.append(
        makeElement("span", "tt-period-name", period.name),
        makeElement(
          "span",
          "tt-period-time",
          `${period.start}–${period.end}`,
        ),
      );
      if (period.overlap_names && period.overlap_names.length) {
        const overlap = makeElement(
          "span",
          "tt-overlap",
          `Overlaps ${period.overlap_names.join(", ")}`,
        );
        overlap.title = "This configured period overlaps another period window.";
        periodHead.append(overlap);
      }
      row.append(periodHead);

      for (const item of dates) {
        const cell = makeElement("td", "tt-slot");
        if (item.iso === focusDate) cell.classList.add("is-focus");
        const slotEvents = eventsBySlot.get(`${item.iso}|${period.id}`) || [];
        if (slotEvents.length) {
          for (const event of slotEvents) {
            cell.append(createCard(event, "calendar"));
          }
        } else {
          cell.setAttribute("aria-label", "No examinations");
          const empty = makeElement("span", "tt-empty", "—");
          empty.setAttribute("aria-hidden", "true");
          cell.append(empty);
        }
        row.append(cell);
      }
      body.append(row);
    }

    calendarEl.append(head, body);
    calendarNote.textContent = `${dates.length} configured ${
      dates.length === 1 ? "day" : "days"
    } × ${periods.length} ${
      periods.length === 1 ? "period" : "periods"
    }. Overlapping period rows remain separate.${
      dates.length > 3 ? " Scroll sideways to see every day." : ""
    }`;
  }

  function renderAgenda() {
    agendaEl.replaceChildren();
    if (!events.length) {
      appendEmptyState(
        agendaEl,
        "No scheduled examinations",
        "The active filters leave no scheduled examinations to list.",
      );
      return;
    }
    const byDate = new Map();
    for (const event of events) {
      if (!event.date) continue;
      if (!byDate.has(event.date)) byDate.set(event.date, []);
      byDate.get(event.date).push(event);
    }

    for (const item of dates) {
      const dayEvents = byDate.get(item.iso);
      if (!dayEvents || !dayEvents.length) continue;
      const section = makeElement("section", "tt-agenda-day");
      const heading = makeElement("div", "tt-agenda-heading");
      heading.append(
        makeElement("h4", "tt-agenda-date", item.full),
        makeElement(
          "span",
          "tt-agenda-count",
          `${dayEvents.length} ${
            dayEvents.length === 1 ? "examination" : "examinations"
          }`,
        ),
      );
      const list = makeElement("div", "tt-agenda-list");
      const ordered = [...dayEvents].sort((first, second) => {
        const firstKey = `${first.start}|${first.name}|${first.id}`;
        const secondKey = `${second.start}|${second.name}|${second.id}`;
        return firstKey.localeCompare(secondKey);
      });
      for (const event of ordered) {
        list.append(createCard(event, "agenda"));
      }
      section.append(heading, list);
      agendaEl.append(section);
    }

    if (!agendaEl.childElementCount) {
      appendEmptyState(
        agendaEl,
        "No scheduled examinations",
        "The active filters leave no scheduled examinations to list.",
      );
    }
  }

  function renderRoomBoard() {
    roomboardEl.replaceChildren();
    if (!roomEntries.length) {
      appendEmptyState(
        roomboardEl,
        "No room allocations",
        "No room occupancy matches the current timetable filters.",
      );
      return;
    }

    const table = makeElement("table", "tt-room-table");
    table.setAttribute("aria-label", "Room occupancy by examination");
    const head = makeElement("thead");
    const headRow = makeElement("tr");
    for (const label of [
      "Room",
      "Date",
      "Time",
      "Examination",
      "Students",
      "Peak / capacity",
      "Status",
    ]) {
      const header = makeElement("th", null, label);
      header.scope = "col";
      headRow.append(header);
    }
    head.append(headRow);

    const body = makeElement("tbody");
    const ordered = [...roomEntries].sort((first, second) => {
      const firstKey = `${first.room_name}|${first.date}|${first.start}|${first.exam_id}`;
      const secondKey = `${second.room_name}|${second.date}|${second.start}|${second.exam_id}`;
      return firstKey.localeCompare(secondKey);
    });
    for (const entry of ordered) {
      const row = makeElement("tr");
      if (!entry.within_capacity) row.classList.add("is-over-capacity");
      if (focusRoomId && entry.room_id === focusRoomId) {
        row.classList.add("is-focus");
      }
      const roomCell = makeElement("td");
      roomCell.append(
        makeElement("span", "tt-room-name", entry.room_name),
        makeElement("span", "tt-cell-meta", entry.room_id),
      );
      const dateCell = makeElement("td", "tt-nowrap", formatDate(entry.date, false));
      const timeCell = makeElement(
        "td",
        "tt-nowrap",
        `${entry.start}–${entry.end}`,
      );
      const examCell = makeElement("td");
      examCell.append(
        makeElement("span", "tt-cell-strong", entry.exam_name),
        makeElement("span", "tt-cell-meta", entry.exam_id),
      );
      if (entry.overlapping && entry.overlapping.length) {
        examCell.append(
          makeElement(
            "span",
            "tt-cell-meta",
            `Overlaps ${entry.overlapping.join(", ")}`,
          ),
        );
      }
      const studentCell = makeElement(
        "td",
        "tt-nowrap",
        `${entry.students}`,
      );
      const capacityCell = makeElement(
        "td",
        "tt-nowrap",
        `${entry.room_peak} / ${entry.usable_capacity}`,
      );
      const statusCell = makeElement("td");
      const chip = makeElement(
        "span",
        "tt-chip",
        entry.within_capacity ? "Within capacity" : "Over capacity",
      );
      chip.classList.add(entry.within_capacity ? "tone-green" : "tone-red");
      statusCell.append(chip);
      row.append(
        roomCell,
        dateCell,
        timeCell,
        examCell,
        studentCell,
        capacityCell,
        statusCell,
      );
      body.append(row);
    }
    table.append(head, body);
    roomboardEl.append(table);
  }

  function renderUnscheduled() {
    unscheduledEl.replaceChildren();
    unscheduledWrap.hidden = unscheduled.length === 0;
    if (!unscheduled.length) return;
    unscheduledCount.textContent = `${unscheduled.length} ${
      unscheduled.length === 1 ? "examination" : "examinations"
    }`;
    for (const event of unscheduled) {
      unscheduledEl.append(createCard(event, "unscheduled"));
    }
  }

  function applyView() {
    const effectiveView =
      isNarrow() && activeView === "calendar" ? "agenda" : activeView;
    shell.dataset.activeView = activeView;
    for (const panel of panels) {
      panel.hidden = panel.dataset.panel !== effectiveView;
    }
    for (const button of viewButtons) {
      const isActive = button.dataset.view === effectiveView;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-pressed", isActive ? "true" : "false");
    }
  }

  function onMediaChange() {
    applyView();
  }

  if (typeof media.addEventListener === "function") {
    media.addEventListener("change", onMediaChange);
  } else if (typeof media.addListener === "function") {
    media.addListener(onMediaChange);
  }

  for (const button of viewButtons) {
    button.onclick = () => {
      activeView = button.dataset.view || "calendar";
      applyView();
    };
  }

  shell.onkeydown = (event) => {
    if (event.key === "Escape" && pinnedId) {
      pinnedId = null;
      syncPinned();
      showInspector(hoveredId);
    }
  };

  renderSummary();
  renderCalendar();
  renderAgenda();
  renderRoomBoard();
  renderUnscheduled();
  applyView();
  showInspector(null);

  const cleanup = () => {
    if (typeof media.removeEventListener === "function") {
      media.removeEventListener("change", onMediaChange);
    } else if (typeof media.removeListener === "function") {
      media.removeListener(onMediaChange);
    }
  };
  cleanups.set(parentElement, cleanup);
  return cleanup;
}
"""

_TIMETABLE_CALENDAR = st.components.v2.component(
    "timetable_calendar",
    html=_CALENDAR_HTML,
    css=_CALENDAR_CSS,
    js=_CALENDAR_JS,
)


def render_timetable_calendar(
    view: TimetableCalendarView,
    *,
    events: Sequence[TimetableCalendarEvent] | None = None,
    unscheduled: Sequence[TimetableCalendarEvent] | None = None,
    room_entries: Sequence[RoomOccupancyEntry] | None = None,
    focus_date: date | None = None,
    focus_room_id: str | None = None,
    key: str = "timetable_calendar",
) -> Any:
    payload = build_timetable_calendar_payload(
        view,
        events=events,
        unscheduled=unscheduled,
        room_entries=room_entries,
        focus_date=focus_date,
        focus_room_id=focus_room_id,
    )
    return _TIMETABLE_CALENDAR(key=key, data=payload)
