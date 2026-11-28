/* The eight rows are a small, invented teaching cohort, separate from both fitted studies. */
(() => {
  "use strict";
  const records = [
    { id: "A", month: 2, event: true }, { id: "B", month: 3, event: false },
    { id: "C", month: 4, event: true }, { id: "D", month: 4, event: false },
    { id: "E", month: 6, event: true }, { id: "F", month: 8, event: true },
    { id: "G", month: 9, event: false }, { id: "H", month: 10, event: false },
  ];
  const lastMonth = Math.max(...records.map(record => record.month));
  const history = [];
  let probability = 1;
  for (let month = 0; month <= lastMonth; month += 1) {
    const before = probability;
    const atRisk = records.filter(record => record.month >= month).length;
    const exits = records.filter(record => record.month === month);
    const events = exits.filter(record => record.event).length;
    const censored = exits.length - events;
    if (events) probability *= 1 - events / atRisk;
    history.push({ month, atRisk, events, censored, remaining: atRisk - exits.length, before, probability });
  }

  const byId = id => document.getElementById(id);
  const hero = byId("framework-hero-plot");
  const lesson = byId("survival-lesson");
  const benchmark = byId("retention-model-chart");
  const percent = value => (100 * value).toFixed(1).replace(/\.0$/, "") + "%";
  const palette = { teal: "#086c67", copper: "#a95729", ink: "#123741", muted: "#4b656d", grid: "#d4e1df", band: "#e6f2ef" };
  let selectedMonth = 4;
  const redraw = [];
  let announcements;

  function make(tag, text, css) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (css) node.className = css;
    return node;
  }

  function canvasFor(label, css, draw) {
    const canvas = make("canvas", undefined, css);
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", label);
    function paint() {
      const { width, height } = canvas.getBoundingClientRect();
      if (!width || !height) return;
      const scale = Math.min(window.devicePixelRatio || 1, 3);
      canvas.width = Math.round(width * scale);
      canvas.height = Math.round(height * scale);
      const context = canvas.getContext("2d");
      if (!context) return;
      context.setTransform(canvas.width / width, 0, 0, canvas.height / height, 0, 0);
      context.lineJoin = "round";
      context.lineCap = "round";
      draw(context, width, height);
    }
    if (window.ResizeObserver) new ResizeObserver(paint).observe(canvas);
    else window.addEventListener("resize", paint);
    redraw.push(paint);
    return canvas;
  }

  function line(ctx, x1, y1, x2, y2, color, width = 1, pattern = []) {
    ctx.save();
    ctx.beginPath();
    ctx.setLineDash(pattern);
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
    ctx.restore();
  }

  function dot(ctx, x, y, radius, fill, stroke) {
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, 2 * Math.PI);
    ctx.fillStyle = fill;
    ctx.fill();
    if (stroke) { ctx.lineWidth = 1.6; ctx.strokeStyle = stroke; ctx.stroke(); }
  }

  function censorMark(ctx, x, y, size = 4) {
    line(ctx, x - size, y, x + size, y, palette.copper, 2);
    line(ctx, x, y - size, x, y + size, palette.copper, 2);
  }

  function label(ctx, text, x, y, align = "center", color = palette.muted, strong = false) {
    ctx.fillStyle = color;
    ctx.textAlign = align;
    ctx.font = (strong ? "600 " : "") + "12px system-ui, sans-serif";
    ctx.fillText(text, x, y);
  }

  function legend(items) {
    const box = make("div", undefined, "sf-chart-legend");
    for (const [css, text] of items) {
      const entry = make("span");
      const marker = make("i", undefined, css);
      marker.setAttribute("aria-hidden", "true");
      entry.append(marker, document.createTextNode(text));
      box.append(entry);
    }
    return box;
  }

  function drawCurve(ctx, width, height) {
    const left = 39, right = width - 10, top = 9, bottom = height - 35;
    const x = t => left + (right - left) * t / lastMonth;
    const y = s => bottom - (bottom - top) * s;
    [0, .25, .5, .75, 1].forEach(value => {
      line(ctx, left, y(value), right, y(value), palette.grid, 1, value === 0 ? [] : [2, 4]);
      label(ctx, (value * 100) + "%", left - 6, y(value) + 4, "right");
    });
    [0, 2, 4, 6, 8, 10].forEach(value => label(ctx, String(value), x(value), bottom + 15));
    label(ctx, "Months since signup", (left + right) / 2, height - 2);
    const steps = new Path2D();
    steps.moveTo(x(0), y(1));
    for (const row of history.slice(1)) {
      steps.lineTo(x(row.month), y(row.before));
      steps.lineTo(x(row.month), y(row.probability));
    }
    const area = new Path2D(steps);
    area.lineTo(right, bottom);
    area.lineTo(left, bottom);
    area.closePath();
    const fade = ctx.createLinearGradient(0, top, 0, bottom);
    fade.addColorStop(0, "rgba(19,139,126,0.16)");
    fade.addColorStop(1, "rgba(19,139,126,0.025)");
    ctx.fillStyle = fade;
    ctx.fill(area);
    const selection = history[selectedMonth];
    line(ctx, x(selection.month), top, x(selection.month), bottom, "#63878a", 1, [3, 4]);
    ctx.strokeStyle = palette.teal;
    ctx.lineWidth = 3;
    ctx.stroke(steps);
    for (const row of history.filter(item => item.censored)) censorMark(ctx, x(row.month), y(row.probability));
    if (!selection.censored) dot(ctx, x(selection.month), y(selection.probability), 4, palette.teal, "white");
    else {
      ctx.beginPath();
      ctx.arc(x(selection.month), y(selection.probability), 7, 0, 2 * Math.PI);
      ctx.strokeStyle = palette.copper;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }
  }

  function drawTimelines(ctx, width, height) {
    const left = 32, right = width - 15, top = 12, bottom = height - 39;
    const x = t => left + (right - left) * t / lastMonth;
    const rowHeight = (bottom - top) / records.length;
    for (let month = 0; month <= lastMonth; month += 2) {
      line(ctx, x(month), top, x(month), bottom, palette.grid, 1, [2, 4]);
      label(ctx, String(month), x(month), bottom + 16);
    }
    label(ctx, "Months since signup", (left + right) / 2, height - 3);
    line(ctx, x(selectedMonth), top, x(selectedMonth), bottom, "#67868a", 1.5, [3, 4]);
    records.forEach((record, i) => {
      const y = top + (i + .5) * rowHeight;
      const selected = record.month === selectedMonth;
      const rowInk = record.month >= selectedMonth ? palette.teal : "#708c89";
      if (selected) {
        ctx.fillStyle = "rgba(10,105,95,0.08)";
        ctx.fillRect(0, y - rowHeight / 2 + 1, width, rowHeight - 2);
      }
      label(ctx, record.id, left - 12, y + 4, "right", palette.ink, selected);
      line(ctx, x(0), y, x(record.month), y, rowInk, 2);
      if (record.event) dot(ctx, x(record.month), y, 4, palette.teal);
      else censorMark(ctx, x(record.month), y, 4.3);
    });
  }

  function button(text, value) {
    const node = make("button", text);
    node.type = "button";
    node.dataset.lessonMonth = value;
    node.addEventListener("click", () => selectMonth(value));
    return node;
  }

  function heroChart() {
    const title = make("h2", "What’s the chance a subscription stays active?", "sf-hero-title");
    const metric = make("div", undefined, "sf-hero-reading");
    const estimate = make("strong"); estimate.id = "km-estimate";
    const stamp = make("span"); stamp.id = "km-period";
    metric.append(estimate, stamp);
    const actions = make("div", undefined, "sf-presets");
    actions.setAttribute("role", "group");
    actions.setAttribute("aria-label", "Inspect an observation on the curve");
    actions.append(button("A cancels", 2), button("B’s records stop", 3), button("Two records end", 4));
    const takeaway = make("p", undefined, "sf-hero-note"); takeaway.id = "km-takeaway";
    hero.replaceChildren(make("p", "Teaching example · 8 subscriptions", "sf-figure-source"), title, metric, canvasFor("Estimated chance that a subscription is still active. The lesson table gives each month’s numbers.", "sf-curve-canvas", drawCurve),
      legend([["sf-line-key", "Chance still active"], ["sf-plus-key", "Records stopped"]]), actions, takeaway);
  }

  function addTable() {
    const more = make("details", undefined, "sf-table-detail");
    more.append(make("summary", "See the eight records and the monthly calculation"));
    const table = make("table");
    table.createCaption().textContent = "How many subscriptions could we still follow just before each month?";
    const head = table.createTHead().insertRow();
    ["Month", "Still tracked", "Canceled", "Lost track", "Chance active"].forEach(text => {
      const cell = make("th", text); cell.scope = "col"; head.append(cell);
    });
    const body = table.createTBody();
    for (const row of history) {
      const tr = body.insertRow();
      const th = make("th", String(row.month)); th.scope = "row"; tr.append(th);
      [row.atRisk, row.events, row.censored, percent(row.probability)].forEach(value => { tr.insertCell().textContent = value; });
    }
    const wraps = make("div", undefined, "sf-table-scroll"); wraps.append(table);
    const raw = make("table");
    raw.createCaption().textContent = "Last recorded month for each subscription";
    const hr = raw.createTHead().insertRow();
    ["Subscription", "Month", "Last update"].forEach(text => { const cell = make("th", text); cell.scope = "col"; hr.append(cell); });
    const rows = raw.createTBody();
    records.forEach(record => {
      const tr = rows.insertRow();
      const th = make("th", record.id); th.scope = "row"; tr.append(th);
      tr.insertCell().textContent = record.month;
      tr.insertCell().textContent = record.event ? "Canceled" : "Still active";
    });
    wraps.append(raw); more.append(wraps); return more;
  }

  function timelineLesson() {
    const headers = make("div", undefined, "sf-lesson-head");
    headers.append(make("h3", "Follow eight subscriptions"));
    const control = make("div", undefined, "sf-month-choice");
    const title = make("label", "Inspect month"); title.htmlFor = "lesson-month";
    const select = make("select"); select.id = "lesson-month";
    history.forEach(row => select.add(new Option(String(row.month), row.month)));
    select.addEventListener("change", () => selectMonth(Number(select.value)));
    control.append(title, select); headers.append(control);
    const columns = make("div", undefined, "sf-inspect-grid");
    const figure = make("div", undefined, "sf-timelines");
    figure.append(legend([["sf-dot-key", "Canceled"], ["sf-plus-key", "Tracking ended while active"]]),
      canvasFor("Eight subscription histories. A cancels in month 2. We lose track of B in month 3. In month 4 C cancels and D’s records stop while it is still active. The tables give every month.", "sf-timeline-canvas", drawTimelines));
    const evidence = make("div", undefined, "sf-calculation");
    const h = make("h4"); h.id = "km-calculation-month";
    const detail = make("dl", undefined, "sf-risk-numbers");
    [["Active and tracked before", "km-risk"], ["Cancellations", "km-events"], ["Tracking stopped", "km-censors"], ["Still tracked afterward", "km-remaining"]].forEach(([text, id]) => {
      const group = make("div");
      const count = make("dd"); count.id = id;
      group.append(make("dt", text), count); detail.append(group);
    });
    const formula = make("p", undefined, "sf-formula"); formula.id = "km-formula";
    const insight = make("p", undefined, "sf-insight"); insight.id = "km-insight";
    evidence.append(h, detail, formula, insight); columns.append(figure, evidence);
    lesson.replaceChildren(headers, make("p", "Imagine eight subscriptions that all start in month zero. Follow each line until the customer cancels or the records stop. A plus sign means the subscription was still active at its last update.", "sf-lesson-intro"), columns, make("p", "Losing track of a subscription while it is still active is called censoring. If customers about to cancel often disappear from the records first, the curve may overstate how long customers stay.", "sf-censor-assumption"), addTable());
  }

  function selectMonth(month) {
    selectedMonth = month;
    const row = history[month];
    const share = percent(row.probability);
    let insight;
    if (row.events && row.censored) insight = "Six subscriptions were active and still tracked just before month 4. C cancels. D’s last update says active, so D counts among the six this month and drops out of next month’s count.";
    else if (row.censored) {
      const ids = records.filter(record => record.month === month && !record.event).map(record => record.id).join(", ");
      insight = ids + " is still active at the last update. The curve stays level. One fewer subscription will count next month.";
      if (!row.remaining) insight = "H is still active when the last record ends. There are no later observations to estimate how long H stays.";
    } else if (row.events) {
      const ids = records.filter(record => record.month === month && record.event).map(record => record.id).join(", ");
      insight = ids + " cancels. The size of the drop depends on how many subscriptions we could still follow just before the cancellation.";
    } else if (!month) insight = "All eight subscriptions start active.";
    else insight = "Every subscription we can still follow remains active this month. The curve stays level.";
    if (hero) {
      byId("km-estimate").textContent = share;
      byId("km-period").textContent = "estimated chance still subscribed at month " + month;
      byId("km-takeaway").textContent = row.events ? row.events + " cancellation among " + row.atRisk + " tracked subscriptions lowers the estimate to " + share + "." :
        row.censored ? "Tracking stopped while a subscription was active. The estimate stays at " + share + "." : insight;
      hero.querySelectorAll("[data-lesson-month]").forEach(node => node.setAttribute("aria-pressed", String(+node.dataset.lessonMonth === month)));
    }
    if (lesson) {
      byId("lesson-month").value = month;
      byId("km-calculation-month").textContent = "Month " + month + " · What changed?";
      byId("km-risk").textContent = row.atRisk; byId("km-events").textContent = row.events;
      byId("km-censors").textContent = row.censored; byId("km-remaining").textContent = row.remaining;
      byId("km-formula").textContent = !month ? "Starting share active = 100%" :
        percent(row.before) + " × (" + (row.atRisk - row.events) + "/" + row.atRisk + ") ≈ " + share;
      byId("km-insight").textContent = insight;
    }
    if (announcements) announcements.textContent = "Month " + month + ". " + share + " estimated still active. " + row.atRisk + " tracked before the month, " + row.events + " cancellations, " + row.censored + " records ended while active.";
    redraw.forEach(draw => draw());
  }

  function errorChart() {
    const data = window.SurvivalRetentionLab;
    const horizon = byId("horizon");
    if (!data || !horizon) return;
    const title = make("h3", "Which forecast came closest to what happened?");
    const description = make("p", "These are forecasts for customers the model did not train on. Shorter bars mean their predicted chances came closer to actual outcomes on average. This measure of error is called a Brier score.", "sf-model-sub");
    const caption = make("p", undefined, "sf-model-caption");
    const group = make("div", undefined, "sf-model-rows");
    function plot() {
      const month = Number(horizon.value) || 12;
      group.replaceChildren();
      for (const model of data.models) {
        const value = model.by_horizon.find(h => h.month === month).brier;
        const row = make("div", undefined, "sf-brier-row");
        row.dataset.model = model.id;
        const bar = make("span", undefined, "sf-bar-track");
        const ink = make("span", undefined, "sf-bar-ink");
        ink.style.width = (100 * value / .25) + "%"; bar.setAttribute("aria-hidden", "true");
        bar.append(ink);
        row.append(make("span", model.label, "sf-bar-label"), bar, make("strong", value.toFixed(4), "sf-bar-value"));
        group.append(row);
      }
      const risk = data.support.find(row => row.month === month);
      caption.textContent = "Month " + month + " · " + risk.at_risk.toLocaleString("en-US") + " customers still tracked without leaving · Bars share a 0 to 0.25 scale.";
    }
    horizon.addEventListener("change", plot);
    benchmark.replaceChildren(title, description, group, caption);
    plot();
  }

  if (hero) heroChart();
  if (lesson) timelineLesson();
  if (hero || lesson) {
    announcements = make("p", undefined, "sf-sr-only");
    announcements.setAttribute("role", "status");
    (lesson || hero).append(announcements);
    selectMonth(selectedMonth);
  }
  if (benchmark) errorChart();
})();
