(() => {
  "use strict";
  const colors = ["#245e91", "#ae4d21"];
  const pct = value => (100 * value).toFixed(1) + "%";
  const integer = new Intl.NumberFormat("en-US");

  function element(name, text, className) {
    const item = document.createElement(name);
    if (text !== undefined) item.textContent = text;
    if (className) item.className = className;
    return item;
  }

  function svgNode(type, attributes, text) {
    const item = document.createElementNS("http://www.w3.org/2000/svg", type);
    Object.entries(attributes).forEach(([name, value]) => item.setAttribute(name, String(value)));
    if (text !== undefined) item.textContent = text;
    return item;
  }

  function retentionFigure(host, data) {
    let month = 12;
    const figure = element("figure", undefined, "case-figure");
    const heading = element("h3", "Who is still a customer?");
    const caption = element("p", "The lines follow customers who started with auto-renew on or off. Each downward step marks one or more customers leaving.", "case-intro");
    const legend = element("div", undefined, "case-legend");
    data.groups.forEach((group, index) => {
      const label = element("span", group.label + " · " + integer.format(group.customers) + " customers at the start");
      label.className = index === 0 ? "case-key-on" : "case-key-off";
      legend.append(label);
    });
    const graph = element("div", undefined, "case-observed-plot");
    const buttons = element("div", undefined, "case-horizons");
    buttons.setAttribute("role", "group");
    buttons.setAttribute("aria-label", "Inspect retention at a month");
    const readout = element("p", undefined, "case-interpretation");
    readout.setAttribute("aria-live", "polite");
    const table = element("table", undefined, "case-risk");
    const tableCaption = element("caption", "Customers still subscribed and being followed just before each month");
    const head = table.createTHead().insertRow();
    ["Month", ...data.months].forEach(text => {
      const cell = element("th", text);
      cell.scope = "col";
      head.append(cell);
    });
    table.prepend(tableCaption);
    const body = table.createTBody();
    data.groups.forEach(group => {
      const row = body.insertRow();
      const label = element("th", group.label);
      label.scope = "row";
      row.append(label);
      group.observations.forEach(o => row.insertCell().textContent = integer.format(o.atRisk));
    });

    function drawGraph() {
      const width = Math.max(220, Math.round(graph.getBoundingClientRect().width));
      const height = width < 480 ? 218 : 250;
      const left = 46, right = width - 15, top = 15, bottom = height - 34;
      const x = value => left + (right - left) * value / 18;
      const y = value => bottom - (bottom - top) * value;
      const svg = svgNode("svg", {viewBox: "0 0 " + width + " " + height, role: "img",
        "aria-label": "Estimated retention from entry to month 18, by auto-renew setting. " + readout.textContent});
      [0, .25, .5, .75, 1].forEach(value => {
        svg.append(svgNode("line", {x1:left, x2:right, y1:y(value), y2:y(value), class:"case-axis-grid"}));
        svg.append(svgNode("text", {x:left-7, y:y(value)+4, "text-anchor":"end", class:"case-tick"}, (100*value)+"%"));
      });
      [0, 3, 6, 9, 12, 15, 18].forEach(value => {
        svg.append(svgNode("text", {x:x(value),y:bottom+20,"text-anchor":"middle", class:"case-tick"}, value));
      });
      svg.append(svgNode("line", {x1:x(month), x2:x(month), y1:top, y2:bottom, class:"case-guide"}));
      data.groups.forEach((group, i) => {
        let path = "M" + x(0) + " " + y(1);
        group.steps.slice(1).forEach(([t, s]) => {
          path += "H" + x(t).toFixed(2) + "V" + y(s).toFixed(2);
        });
        path += "H" + x(18);
        svg.append(svgNode("path", {d:path, fill:"none", stroke:colors[i], "stroke-width":2.5,
          "stroke-dasharray":i === 1 ? "7 3" : "none", "stroke-linejoin":"round"}));
        const selected = group.observations.find(o => o.month === month);
        svg.append(svgNode("circle", {cx:x(month), cy:y(selected.retained), r:4.7, fill:colors[i], stroke:"white", "stroke-width":1.8}));
      });
      graph.replaceChildren(svg);
    }

    function selectMonth(next) {
      month = next;
      Array.from(buttons.children).forEach(button => button.setAttribute("aria-pressed", String(Number(button.dataset.month) === month)));
      const values = data.groups.map(g => g.observations.find(o => o.month === month).retained);
      readout.textContent = "At month " + month + ", the estimated share still subscribed is " + pct(values[0]) +
        " with auto-renew on and " + pct(values[1]) + " with it off. The two groups differed at the start. To learn what switching auto-renew would do, you would need a separate test.";
      drawGraph();
    }
    data.months.filter(t => t > 0).forEach(t => {
      const button = element("button", "Month " + t);
      button.type = "button";
      button.dataset.month = t;
      button.addEventListener("click", () => selectMonth(t));
      buttons.append(button);
    });
    const axis = element("p", "Months since the study began for each customer", "case-axis-label");
    const note = element("figcaption", "This study follows 7,500 simulated customers. A customer whose record ends while still subscribed counts through their last observation. By month 18, the study is still following 1,550 customers.");
    figure.append(heading, caption, legend, graph, axis, buttons, readout, table, note);
    host.replaceChildren(figure);
    selectMonth(month);
    if ("ResizeObserver" in window) new ResizeObserver(drawGraph).observe(graph);
    else window.addEventListener("resize", drawGraph);
  }

  function calibrationFigure(host, studies) {
    const studyControl = document.getElementById("forecast-study");
    const dayControl = document.getElementById("forecast-day");
    if (!studyControl || !dayControl) return;
    const figure = element("figure", undefined, "case-figure case-calibration");
    const heading = element("h3", "How far did the forecasts miss?");
    const caption = element("p", undefined, "case-intro");
    const legend = element("div", undefined, "case-legend");
    legend.append(element("span", "Actually paid off", "case-key-observed"), element("span", "Average forecast", "case-key-predicted"));
    const chart = element("div", undefined, "case-gap-plot");
    const note = element("figcaption");
    function render() {
      const study = studyControl.value === "primary" ? studies : studies.externalValidation;
      const result = study.byDay.find(row => row.day === Number(dayControl.value));
      caption.textContent = "Among the " + integer.format(study.testN) + " simulated advances that still owed money after 30 days, " +
        pct(result.observed) + " paid off by day " + result.day + ". Each bar shows how far its forecast was from that result.";
      const rows = [[study.baselineLabel,result.baselinePredicted], [study.modelLabel,result.modelPredicted], ["Calibrated pace only",result.calibratedPredicted]];
      chart.replaceChildren();
      rows.forEach(([label, value]) => {
        const row = element("div", undefined, "case-gap-row");
        const names = element("div", undefined, "case-gap-names");
        names.append(element("strong", label), element("span", pct(value) + " predicted"));
        const track = element("div", undefined, "case-gap-track");
        track.setAttribute("aria-hidden", "true");
        track.style.setProperty("--from", (Math.min(value, result.observed) * 100) + "%");
        track.style.setProperty("--length", (Math.abs(value - result.observed) * 100) + "%");
        track.style.setProperty("--actual", (100 * result.observed) + "%");
        track.style.setProperty("--predicted", (100 * value) + "%");
        track.append(element("i", undefined, "case-gap-span"), element("i", undefined, "case-gap-observed"), element("i", undefined, "case-gap-estimate"));
        row.append(names, track);
        chart.append(row);
      });
      const scale = element("div", undefined, "case-gap-scale");
      [0,25,50,75,100].forEach(n => scale.append(element("span", n + "%")));
      chart.append(scale);
      const gap = 100 * (result.calibratedPredicted - result.observed);
      note.textContent = "Payment pace, adjusted using data from other merchants, gave the most accurate probabilities for individual advances here. For the group as a whole, its average was " +
        Math.abs(gap).toFixed(1) + " percentage points " + (gap >= 0 ? "above" : "below") + " the share that actually paid off.";
    }
    figure.append(heading, caption, legend, chart, note);
    host.replaceChildren(figure);
    studyControl.addEventListener("change", render);
    dayControl.addEventListener("change", render);
    render();
  }

  const observed = document.getElementById("retention-observed");
  if (observed && window.RetentionObserved) retentionFigure(observed, window.RetentionObserved);
  const calibration = document.getElementById("payoff-calibration-chart");
  if (calibration && window.MSBF_FORECAST) calibrationFigure(calibration, window.MSBF_FORECAST);
})();
