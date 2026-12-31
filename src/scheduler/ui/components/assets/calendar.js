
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
  const timelineEl = shell.querySelector('[data-role="timeline"]');
  const loadmapEl = shell.querySelector('[data-role="loadmap"]');
  const agendaEl = shell.querySelector('[data-role="agenda"]');
  const roomboardEl = shell.querySelector('[data-role="roomboard"]');
  const unscheduledWrap = shell.querySelector('[data-role="unscheduled-wrap"]');
  const unscheduledEl = shell.querySelector('[data-role="unscheduled"]');
  const unscheduledCount = shell.querySelector('[data-role="unscheduled-count"]');
  const inspector = shell.querySelector('[data-role="inspector"]');
  const inspectorContent = shell.querySelector('[data-role="inspector-content"]');
  const viewButtons = Array.from(shell.querySelectorAll("[data-view]"));
  const panels = Array.from(shell.querySelectorAll("[data-panel]"));

  let activeView = "calendar";
  let pinnedId = null;
  let hoveredId = null;
  let pinnedAnchor = null;
  let hoveredAnchor = null;
  let activeAnchor = null;
  let inspectorKey = "";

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

  function preview(eventId, card) {
    hoveredId = eventId ? String(eventId) : null;
    hoveredAnchor = card || null;
    showInspector(
      pinnedId || hoveredId,
      pinnedId ? pinnedAnchor : hoveredAnchor,
    );
  }

  function clearPreview(eventId) {
    if (hoveredId === String(eventId)) {
      hoveredId = null;
      hoveredAnchor = null;
    }
    showInspector(
      pinnedId || hoveredId,
      pinnedId ? pinnedAnchor : hoveredAnchor,
    );
  }

  function togglePinned(eventId, card) {
    const nextId = String(eventId);
    if (pinnedId === nextId) {
      pinnedId = null;
      pinnedAnchor = null;
    } else {
      pinnedId = nextId;
      pinnedAnchor = card || null;
    }
    syncPinned();
    showInspector(
      pinnedId || hoveredId,
      pinnedId ? pinnedAnchor : hoveredAnchor,
    );
  }

  function resetInspectorState() {
    pinnedId = null;
    hoveredId = null;
    pinnedAnchor = null;
    hoveredAnchor = null;
    syncPinned();
    showInspector(null, null);
  }

  function createCard(event, variant) {
    const variantClass =
      variant === "agenda"
        ? " tt-card-agenda"
        : variant === "timeline"
          ? " tt-card-timeline"
          : "";
    const card = makeElement("button", `tt-card${variantClass}`);
    card.type = "button";
    card.dataset.examId = String(event.id);
    card.setAttribute("aria-pressed", "false");
    card.setAttribute("aria-label", eventAriaLabel(event));
    card.style.borderLeftColor = departmentColor(event.department_color_index);

    if (variant === "timeline") {
      card.append(
        makeElement("span", "tt-card-title", event.name),
        makeElement("span", "tt-card-time", timeRange(event)),
        makeElement("span", "tt-card-meta", event.room_summary),
      );
    } else {
      const departmentLine = makeElement("span", "tt-card-meta tt-card-dept");
      departmentLine.append(
        makeElement("span", "tt-card-code", event.department_id),
        document.createTextNode(
          ` · ${event.student_count} ${
            event.student_count === 1 ? "student" : "students"
          }`,
        ),
      );
      card.append(
        makeElement("span", "tt-card-title", event.name),
        makeElement("span", "tt-card-time", timeRange(event)),
        departmentLine,
        makeElement("span", "tt-card-meta", event.room_summary),
      );
    }

    card.onclick = () => togglePinned(event.id, card);
    card.onmouseenter = () => preview(event.id, card);
    card.onmouseleave = () => clearPreview(event.id);
    card.onfocus = () => preview(event.id, card);
    card.onblur = () => clearPreview(event.id);
    return card;
  }

  function clamp(value, minimum, maximum) {
    return Math.max(minimum, Math.min(value, maximum));
  }

  function positionInspector() {
    if (inspector.hidden || !activeAnchor) return;
    const anchorRect = activeAnchor.getBoundingClientRect();
    if (!anchorRect.width && !anchorRect.height) {
      inspector.hidden = true;
      return;
    }
    const shellRect = shell.getBoundingClientRect();
    const width = inspector.offsetWidth;
    const height = inspector.offsetHeight;
    const margin = 8;
    const gap = 10;
    const anchorLeft = anchorRect.left - shellRect.left;
    const anchorRight = anchorRect.right - shellRect.left;
    const anchorTop = anchorRect.top - shellRect.top;
    const anchorBottom = anchorRect.bottom - shellRect.top;
    const maxLeft = Math.max(margin, shellRect.width - width - margin);
    const minTop = margin - shellRect.top;
    const maxTop = Math.max(minTop, window.innerHeight - height - margin - shellRect.top);

    let left = anchorRight + gap;
    let top = anchorTop;
    let placedBeside = left <= maxLeft;
    if (!placedBeside) {
      const opposite = anchorLeft - width - gap;
      if (opposite >= margin) {
        left = opposite;
        placedBeside = true;
      }
    }
    if (!placedBeside) {
      left = clamp(anchorLeft, margin, maxLeft);
      const belowTop = anchorBottom + gap;
      const aboveTop = anchorTop - height - gap;
      if (belowTop + height <= shellRect.height - margin) {
        top = belowTop;
      } else if (aboveTop >= margin) {
        top = aboveTop;
      } else {
        top = belowTop;
      }
    }

    inspector.style.left = `${Math.round(clamp(left, margin, maxLeft))}px`;
    inspector.style.top = `${Math.round(clamp(top, minTop, maxTop))}px`;
  }

  function addDetail(list, label, value) {
    const wrapper = makeElement("div", "tt-detail");
    wrapper.append(
      makeElement("dt", "tt-detail-label", label),
      makeElement("dd", "tt-detail-value", value),
    );
    list.append(wrapper);
  }

  function showInspector(eventId, anchor) {
    const event = eventId ? eventById.get(String(eventId)) : null;
    if (!event) {
      activeAnchor = null;
      inspectorKey = "";
      inspector.hidden = true;
      inspector.classList.remove("is-pinned");
      inspectorContent.replaceChildren();
      return;
    }

    activeAnchor = anchor || null;
    inspector.hidden = false;
    inspector.classList.toggle("is-pinned", Boolean(pinnedId));
    const nextKey = `${String(event.id)}|${pinnedId ? "pinned" : "hover"}`;
    if (inspectorKey === nextKey) {
      positionInspector();
      return;
    }
    inspectorKey = nextKey;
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
        pinnedAnchor = null;
        syncPinned();
        showInspector(hoveredId, hoveredAnchor);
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
    positionInspector();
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

  function parseClock(value) {
    if (typeof value !== "string") return null;
    const match = /^([0-9]{1,2}):([0-9]{2})$/.exec(value.trim());
    if (!match) return null;
    const hours = Number(match[1]);
    const minutes = Number(match[2]);
    if (hours < 0 || hours > 24 || minutes < 0 || minutes > 59) return null;
    if (hours === 24 && minutes !== 0) return null;
    return hours * 60 + minutes;
  }

  function timeLabel(totalMinutes) {
    const value = Math.max(0, Math.min(1440, Math.round(totalMinutes)));
    const hours = Math.floor(value / 60);
    const minutes = value % 60;
    return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
  }

  function timedPlacement(event) {
    if (event.placement !== "scheduled" || !event.date) return null;
    const start = parseClock(event.start);
    if (start === null) return null;
    let end = parseClock(event.end);
    if (end === null || end <= start) {
      const duration = Number(event.duration_minutes);
      const span = Number.isFinite(duration) && duration > 0 ? duration : 30;
      end = Math.min(1440, start + span);
    }
    if (end <= start) return null;
    return { event, start, end };
  }

  function renderTimeline() {
    timelineEl.replaceChildren();
    const byDate = new Map();
    let earliest = Infinity;
    let latest = -Infinity;
    for (const event of events) {
      const timed = timedPlacement(event);
      if (!timed) continue;
      if (!byDate.has(event.date)) byDate.set(event.date, []);
      byDate.get(event.date).push(timed);
      earliest = Math.min(earliest, timed.start);
      latest = Math.max(latest, timed.end);
    }
    if (!Number.isFinite(earliest) || !Number.isFinite(latest) || latest <= earliest) {
      appendEmptyState(
        timelineEl,
        "No timed examinations",
        "Scheduled examinations with resolved start and end times appear on the timeline.",
      );
      return;
    }

    const rawSpan = latest - earliest;
    const step =
      rawSpan <= 240 ? 30 : rawSpan <= 480 ? 60 : rawSpan <= 720 ? 120 : 180;
    const axisStart = Math.max(0, Math.floor(earliest / step) * step);
    const axisEnd = Math.min(1440, Math.ceil(latest / step) * step);
    const span = Math.max(step, axisEnd - axisStart);

    const canvas = makeElement("div", "tt-timeline-canvas");
    const axis = makeElement("div", "tt-timeline-axis");
    axis.setAttribute("aria-hidden", "true");
    const ticks = [];
    for (let minute = axisStart; minute <= axisEnd; minute += step) {
      const pct = clamp(((minute - axisStart) / span) * 100, 0, 100);
      const tick = makeElement("span", "tt-timeline-tick", timeLabel(minute));
      tick.style.left = `${pct}%`;
      axis.append(tick);
      ticks.push(pct);
    }
    canvas.append(axis);

    const laneHeight = 68;
    const barHeight = 58;
    const trackPad = 10;
    for (const item of dates) {
      const dayItems = byDate.get(item.iso);
      if (!dayItems || !dayItems.length) continue;
      const ordered = [...dayItems].sort(
        (first, second) =>
          first.start - second.start ||
          first.end - second.end ||
          String(first.event.id).localeCompare(String(second.event.id)),
      );
      const laneEnds = [];
      const placed = [];
      for (const timed of ordered) {
        let lane = laneEnds.findIndex((end) => end <= timed.start);
        if (lane === -1) {
          lane = laneEnds.length;
          laneEnds.push(0);
        }
        laneEnds[lane] = timed.end;
        placed.push({ ...timed, lane });
      }

      const section = makeElement("section", "tt-timeline-day");
      const heading = makeElement("div", "tt-timeline-day-head");
      heading.append(
        makeElement("h4", "tt-timeline-day-title", item.full),
        makeElement(
          "span",
          "tt-timeline-day-count",
          `${ordered.length} ${
            ordered.length === 1 ? "examination" : "examinations"
          }`,
        ),
      );
      const track = makeElement("div", "tt-timeline-track");
      track.setAttribute("role", "group");
      track.setAttribute("aria-label", `${item.full} examination timeline`);
      track.style.minHeight = `${laneEnds.length * laneHeight + 10}px`;
      for (const pct of ticks) {
        const line = makeElement("span", "tt-timeline-gridline");
        line.style.left = `${pct}%`;
        line.setAttribute("aria-hidden", "true");
        track.append(line);
      }
      for (const timed of placed) {
        const card = createCard(timed.event, "timeline");
        const left = clamp(
          ((timed.start - axisStart) / span) * 100,
          0,
          100,
        );
        const width = clamp(
          ((timed.end - timed.start) / span) * 100,
          4,
          100 - left,
        );
        card.style.left = `${left}%`;
        card.style.width = `${width}%`;
        card.style.top = `${trackPad + timed.lane * laneHeight}px`;
        card.title = `${timeRange(timed.event)} · ${timed.event.name}`;
        track.append(card);
      }
      section.append(heading, track);
      canvas.append(section);
    }
    timelineEl.append(canvas);
  }

  function renderLoadMap() {
    loadmapEl.replaceChildren();
    if (!dates.length || !periods.length) {
      appendEmptyState(
        loadmapEl,
        "No load map scaffold",
        "Configure at least one time period and one timeslot to draw the load map.",
      );
      return;
    }

    const counts = new Map();
    let maxStudents = 0;
    for (const event of events) {
      if (event.placement !== "scheduled" || !event.date || !event.period_id) {
        continue;
      }
      const key = `${event.date}|${event.period_id}`;
      const current = counts.get(key) || { exams: 0, students: 0, names: [] };
      current.exams += 1;
      current.students += Math.max(0, Number(event.student_count) || 0);
      current.names.push(event.name);
      counts.set(key, current);
      maxStudents = Math.max(maxStudents, current.students);
    }
    if (!counts.size) {
      appendEmptyState(
        loadmapEl,
        "No placed examinations",
        "The active filters leave no placed examinations to map.",
      );
      return;
    }

    const legend = makeElement("div", "tt-loadmap-legend");
    legend.append(
      makeElement("span", "tt-load-swatch is-low"),
      makeElement("span", null, "Lower student load"),
      makeElement("span", "tt-load-swatch is-high"),
      makeElement("span", null, "Higher student load"),
    );

    const table = makeElement("table", "tt-load-table");
    table.setAttribute("aria-label", "Examination and student load by date and period");
    const head = makeElement("thead");
    const headRow = makeElement("tr");
    const corner = makeElement("th", null, "Period");
    corner.scope = "col";
    headRow.append(corner);
    for (const item of dates) {
      const header = makeElement("th");
      header.scope = "col";
      header.append(
        makeElement("span", "tt-date-weekday", item.weekday),
        makeElement("span", "tt-date-month", `${item.day} ${item.month}`),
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
      row.append(periodHead);
      for (const item of dates) {
        const cell = makeElement("td", "tt-heat-cell");
        const current = counts.get(`${item.iso}|${period.id}`);
        if (!current) {
          cell.append(makeElement("span", "tt-heat-empty", "—"));
          cell.title = `${item.full} · ${period.name}: no scheduled examinations`;
        } else {
          const intensity =
            maxStudents > 0
              ? 6 + (current.students / maxStudents) * 32
              : 6;
          cell.style.setProperty("--tt-heat", `${intensity.toFixed(1)}%`);
          cell.append(
            makeElement(
              "span",
              "tt-heat-count",
              `${current.exams} ${current.exams === 1 ? "exam" : "exams"}`,
            ),
            makeElement(
              "span",
              "tt-heat-students",
              `${current.students} ${
                current.students === 1 ? "student" : "students"
              }`,
            ),
          );
          cell.title =
            `${item.full} · ${period.name} ${period.start}–${period.end}: ` +
            `${current.exams} ${
              current.exams === 1 ? "examination" : "examinations"
            }, ${current.students} ${
              current.students === 1 ? "student" : "students"
            }. ${current.names.join(", ")}`;
        }
        row.append(cell);
      }
      body.append(row);
    }
    table.append(head, body);

    const note = makeElement(
      "p",
      "tt-load-note",
      `Cells count scheduled examinations and students in each configured day × period slot. Peak slot load: ${maxStudents} ${
        maxStudents === 1 ? "student" : "students"
      }.`,
    );
    loadmapEl.append(legend, table, note);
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

  function effectiveView() {
    return isNarrow() && activeView === "calendar" ? "agenda" : activeView;
  }

  function applyView() {
    const currentView = effectiveView();
    shell.dataset.activeView = activeView;
    for (const panel of panels) {
      panel.hidden = panel.dataset.panel !== currentView;
    }
    for (const button of viewButtons) {
      const isActive = button.dataset.view === currentView;
      button.classList.toggle("is-active", isActive);
      button.setAttribute("aria-selected", isActive ? "true" : "false");
      button.tabIndex = isActive ? 0 : -1;
    }
    positionInspector();
  }

  function setActiveView(nextView, { focus = false } = {}) {
    if (!nextView || nextView === activeView) {
      if (focus) {
        const activeTab = viewButtons.find(
          (button) => button.dataset.view === effectiveView(),
        );
        if (activeTab) activeTab.focus();
      }
      return;
    }
    activeView = nextView;
    resetInspectorState();
    applyView();
    if (focus) {
      const targetTab = viewButtons.find(
        (button) => button.dataset.view === effectiveView(),
      );
      if (targetTab) targetTab.focus();
    }
  }

  function onMediaChange() {
    resetInspectorState();
    applyView();
  }

  function onResize() {
    positionInspector();
  }

  if (typeof media.addEventListener === "function") {
    media.addEventListener("change", onMediaChange);
  } else if (typeof media.addListener === "function") {
    media.addListener(onMediaChange);
  }
  window.addEventListener("resize", onResize);

  const scrollTargets = [
    calendarEl.closest(".tt-calendar-scroll"),
    timelineEl,
    loadmapEl,
    roomboardEl,
  ].filter(Boolean);
  for (const target of scrollTargets) {
    target.addEventListener("scroll", onResize, { passive: true });
  }

  for (const button of viewButtons) {
    button.onclick = () => {
      setActiveView(button.dataset.view || "calendar");
    };
  }

  shell.onkeydown = (event) => {
    if (event.key === "Escape" && pinnedId) {
      pinnedId = null;
      pinnedAnchor = null;
      syncPinned();
      showInspector(hoveredId, hoveredAnchor);
      return;
    }
    const target = event.target;
    const button =
      target && typeof target.closest === "function"
        ? target.closest('[role="tab"]')
        : null;
    if (!button) return;
    const visibleTabs = viewButtons.filter(
      (item) => getComputedStyle(item).display !== "none",
    );
    const index = visibleTabs.indexOf(button);
    if (index === -1) return;
    let nextIndex = null;
    if (event.key === "ArrowRight") {
      nextIndex = (index + 1) % visibleTabs.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex = (index - 1 + visibleTabs.length) % visibleTabs.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = visibleTabs.length - 1;
    }
    if (nextIndex === null) return;
    event.preventDefault();
    setActiveView(visibleTabs[nextIndex].dataset.view || "calendar", {
      focus: true,
    });
  };

  renderSummary();
  renderCalendar();
  renderTimeline();
  renderLoadMap();
  renderAgenda();
  renderRoomBoard();
  renderUnscheduled();
  applyView();
  showInspector(null, null);

  const cleanup = () => {
    if (typeof media.removeEventListener === "function") {
      media.removeEventListener("change", onMediaChange);
    } else if (typeof media.removeListener === "function") {
      media.removeListener(onMediaChange);
    }
    window.removeEventListener("resize", onResize);
    for (const target of scrollTargets) {
      target.removeEventListener("scroll", onResize);
    }
  };
  cleanups.set(parentElement, cleanup);
  return cleanup;
}
