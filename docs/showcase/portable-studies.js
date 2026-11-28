/* Derived exhibits read the portable device fit and Treasury study bundled with this page. */
(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const el = (tag, className, text) => {
    const item = document.createElement(tag);
    if (className) item.className = className;
    if (text !== undefined) item.textContent = text;
    return item;
  };
  const link = (title, href) => {
    const item = el("a", "", title);
    item.href = href;
    return item;
  };
  const comma = number => number.toLocaleString("en-US");
  const percent = number => (100 * number).toFixed(1) + "%";
  const day = iso => new Intl.DateTimeFormat("en-US", {month:"short", day:"numeric", year:"numeric", timeZone:"UTC"}).format(new Date(iso + "T00:00:00Z"));
  const signed = number => (number > 0 ? "+" : number < 0 ? "−" : "") + Math.abs(number);
  const svg = (name, attrs, text) => {
    const element = document.createElementNS("http://www.w3.org/2000/svg", name);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, String(value));
    if (text !== undefined) element.textContent = text;
    return element;
  };

  function drawDeviceStudy(data) {
    const card = byId("portable-scorecard");
    if (!card || !data) return;
    const horizon = data.question.horizon, folds = data.fold_count;
    const controls = el("div", "portable-metric-tabs");
    controls.setAttribute("role", "group");
    controls.setAttribute("aria-label", "Device forecast comparison view");
    const scores = el("div", "portable-score-reading");
    scores.setAttribute("aria-live","polite");
    const brierTab = el("button","","Probability error");
    const calibrationTab = el("button","","Average forecast");
    brierTab.type = calibrationTab.type = "button";
    controls.append(brierTab, calibrationTab);
    const intro = el("p","","Would a device still be running on day " + horizon + "? Each model learned from some devices and forecast the others. Rotating through " + folds + " groups gave all " + data.cohort.subjects + " devices a forecast made without using their outcomes.");
    function render(mode) {
      const error = mode === "error";
      brierTab.setAttribute("aria-pressed",String(error));
      calibrationTab.setAttribute("aria-pressed",String(!error));
      const bars = el("ul", "portable-bars");
      bars.setAttribute("aria-label", error ? "Censoring-adjusted Brier score by model" : "Mean estimated event-free probability by model");
      const scale = error ? Math.ceil(Math.max(...data.models.map(model => model.brier)) * 10) / 10 : 1;
      for (const model of data.models) {
        const row = el("li", "portable-row");
        row.append(el("span","portable-label",model.label));
        const value = error ? model.brier : model.mean_predicted_event_free;
        const ruler = el("span","portable-rule");
        ruler.setAttribute("aria-hidden","true");
        const bar = el("i","portable-mark");
        bar.style.width = Math.min(100, 100 * value / scale) + "%";
        ruler.append(bar);
        row.append(ruler, el("span","portable-value",error ? value.toFixed(4) : percent(value)));
        bars.append(row);
      }
      const text = error ? "Forecast error is measured with a Brier score. A shorter bar means the predicted chances came closer to the recorded outcomes. The score adjusts for devices that stopped being tracked. Cox and Weibull AFT were almost tied here. The bars run from 0 to " + scale.toFixed(1) + "."
        : "In the test groups, the estimated share still running on day " + horizon + " averaged " + percent(data.models[0].observed_event_free) + ". Compare each bar with that number. A higher bar means that model expected more devices to keep running.";
      scores.replaceChildren(bars, el("p","note",text));
    }
    const evidence = el("p","evidence-links");
    evidence.append(link("Read the device forecast report", "../../labs/your_question/example-results/comparison.html"),
      document.createTextNode(" · "), link("Forecast for each device (CSV)", "../../labs/your_question/example-results/predictions.csv"),
      document.createTextNode(" · "), link("Comparison results (JSON)", "../../labs/your_question/equipment-comparison.json"));
    const methods = el("details","qs-interpretation");
    methods.append(el("summary","","What do the model names mean?"),
      el("p","","Kaplan–Meier gives every device the same chance, using the group’s interruption history. It is the starting point for comparison."),
      el("p","","Cox uses starting measurements such as age to compare how likely devices are to fail next. Weibull accelerated failure time (AFT) uses those measurements to estimate how much longer or shorter the wait may be."),
      el("p","","A random survival forest grows many decision trees. Each sorts devices into groups with similar measurements, and the forest combines their forecasts."));
    brierTab.addEventListener("click",() => render("error"));
    calibrationTab.addEventListener("click",() => render("calibration"));
    card.replaceChildren(el("p","eyebrow","Worked run · Synthetic devices"), el("h4","","Which devices will still be running on day " + horizon + "?"), intro, controls, scores, methods, evidence);
    render("error");
  }

  function treasuryTrace(study) {
    const host = byId("treasury-history");
    if (!host || !study) return;
    const example = study.example;
    const points = example.points;
    const interim = study.interim;
    const cutoffIdx = points.findIndex(point => point.date === interim.through);
    const article = el("div","treasury-work");
    const figure = el("figure");
    const heading = el("h3","","When did the 10-year rate catch up?");
    const caption = el("figcaption","","Subtract the 2-year rate from the 10-year rate. Below zero, the shorter-term rate is higher. A gap of −10 basis points means the 10-year rate is 0.10 percentage points lower.");
    const note = el("p","treasury-point");
    note.setAttribute("aria-live", "polite");
    const diagram = el("div");
    const periods = el("div","treasury-events");
    periods.setAttribute("role","group");
    periods.setAttribute("aria-label","Choose what was observable by the cutoff");
    const midBtn = el("button","","Stop at " + interim.through.slice(0,4));
    const endBtn = el("button","","Follow to exit");
    midBtn.type = endBtn.type = "button";
    periods.append(midBtn,endBtn);
    const selection = el("div","treasury-controls");
    const range = el("input");
    range.type = "range"; range.min = 0; range.step = 1; range.id = "treasury-quote";
    const label = el("label","","Inspect a published quote");
    label.htmlFor = range.id;
    selection.append(label,range);
    const side = el("div","treasury-side");
    const era = el("p","eyebrow"), interpretation = el("p"), counts = el("p");
    const source = el("p","evidence-links");
    source.append(link(study.sourceLabel,study.sourceUrl));
    const durations = el("div", "treasury-durations");
    side.append(era,el("h3","","What did we know by this date?"),interpretation,counts,durations,source);
    const finding = el("p", "treasury-finding");
    const current = el("p", "treasury-latest");
    host.before(finding, current);
    const section = host.closest("section");
    const workbench = section.querySelector("[data-workbench-study]");
    const csv = section.querySelector("[data-treasury-csv]");
    const config = section.querySelector("[data-treasury-question]");
    figure.append(heading,caption,periods,diagram,selection,note);
    article.append(figure,side);
    host.replaceChildren(article);

    // Values use published observation intervals; unquoted days have no fabricated value.
    let low, high;
    const W = 560, H = 197, x0 = 46, x1 = W - 14, y0 = 10, y1 = H - 32;
    const y = amount => y0 + (high - amount) / (high - low) * (y1-y0);
    let maxIndex, selectedQuestion;
    // Local file links can open JSON in the tab. Keep the same dated file downloadable offline.
    config.addEventListener("click", event => {
      if (location.protocol !== "file:" || !selectedQuestion || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const url = URL.createObjectURL(new Blob([JSON.stringify(selectedQuestion, null, 2) + "\n"], {type: "application/json"}));
      const save = el("a");
      save.href = url;
      save.download = config.download;
      save.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
    function draw() {
      const i = Number(range.value), observed = points[i];
      const x = j => x0 + j / maxIndex * (x1-x0);
      const plot = svg("svg", { viewBox: "0 0 " + W + " " + H, role:"img", "aria-label":"Daily yield spread. On " + day(observed.date) + ", the spread was " + signed(observed.spread) + " basis points. The date inspector gives every quoted value." });
      for (const tick of [high,0,low]) {
        plot.append(svg("line",{x1:x0,x2:x1,y1:y(tick),y2:y(tick),stroke:tick?"#e0e8e5":"#8f6849","stroke-dasharray":tick?"":"4 3"}));
        plot.append(svg("text",{x:x0-6,y:y(tick)+4,"text-anchor":"end"},signed(tick)));
      }
      const line = points.slice(0,maxIndex+1).map((p,n)=>(n?"L":"M")+x(n).toFixed(2)+" "+y(p.spread).toFixed(2)).join(" ");
      plot.append(svg("path",{d:line,fill:"none",stroke:"#126863","stroke-width":2.3,"stroke-linejoin":"round"}));
      plot.append(svg("line",{x1:x(i),x2:x(i),y1:y0,y2:y1,stroke:"#758885","stroke-dasharray":"2 3"}),
        svg("circle",{cx:x(i),cy:y(observed.spread),r:4.6,fill:"#8f4b2c",stroke:"white","stroke-width":1.5}),
        svg("text",{x:x0,y:H-9},day(points[0].date)), svg("text",{x:x1,y:H-9,"text-anchor":"end"},day(points[maxIndex].date)));
      range.setAttribute("aria-valuetext", day(observed.date) + ", " + signed(observed.spread) + " basis points");
      const two = Number(observed.twoYear).toFixed(2) + "%", ten = Number(observed.tenYear).toFixed(2) + "%";
      note.textContent = day(observed.date) + " · 2-year " + two + " · 10-year " + ten + " · spread " + signed(observed.spread) + " bp";
      diagram.replaceChildren(plot);
    }
    function setPeriod(early) {
      const through = early ? interim.through : study.through;
      const cohort = early ? interim : study.summary;
      const tail = cohort.horizons.find(row => row.time === 120);
      finding.replaceChildren(el("strong", "", "The median inversion through this cutoff lasted " + cohort.medianSessions + " quote intervals. "),
        document.createTextNode("Of " + cohort.episodes + " spells at entry, only " + tail.atRisk + " were still under observation just before interval 120. A risk team planning for a long inversion has few past episodes of that length to compare."));
      const latest = early ? points[cutoffIdx] : study.latest;
      const sourceUrl = early ? study.sourceUrl : study.latest.sourceUrl;
      current.replaceChildren(el("strong", "", "Latest quote at this cutoff · " + day(through)),
        el("span", "", "2-year " + Number(latest.twoYear).toFixed(2) + "% · 10-year " + Number(latest.tenYear).toFixed(2) + "% · spread " + signed(latest.spread) + " bp"),
        link("Daily Treasury source", sourceUrl));
      workbench.href = "index.html?study=treasury&asof=" + through + "#apply";
      workbench.textContent = "Open in the workbench · " + through;
      csv.href = "../../labs/treasury/" + (early ? "episodes_2023.csv" : "episodes.csv");
      csv.textContent = "Episode CSV through " + through;
      config.href = "../../labs/treasury/" + (early ? "question_2023.json" : "question.json");
      config.download = early ? "question_2023.json" : "question.json";
      const presets = window.SurvivalFieldStudies?.treasury;
      selectedQuestion = (early ? presets?.historical : presets)?.question;
      config.textContent = "Question through " + through;
      maxIndex = early ? cutoffIdx : points.length - 1;
      const spreads = points.slice(0,maxIndex+1).map(point => point.spread);
      low = Math.floor(Math.min(0,...spreads)/25)*25;
      high = Math.max(25,Math.ceil(Math.max(0,...spreads)/25)*25);
      range.max = String(maxIndex); range.value = String(maxIndex);
      midBtn.setAttribute("aria-pressed", String(early)); endBtn.setAttribute("aria-pressed",String(!early));
      era.textContent = "As of " + day(early ? interim.through : study.through);
      interpretation.textContent = early
        ? "This spell had been open for " + interim.caseElapsed + " quote intervals since " + day(example.start) + ". The final quote was still negative. That establishes how long the spell had lasted by then. Its eventual end was still unknown."
        : "The first nonnegative quote arrived on " + day(example.end) + ", " + example.sessions + " quote intervals after entry. This is the observed end of the same spell.";
      counts.textContent = "Across the study, " + cohort.events + " of " + cohort.episodes + " observed spells had ended by this cutoff. " + (early ? "One was still open." : "The median spell lasted " + study.summary.medianSessions + " quote intervals.");
      const horizons = el("ul","treasury-horizon-list");
      for (const horizon of cohort.horizons) {
        const row = el("li","treasury-horizon-row");
        const ruler = el("span","portable-rule"), bar = el("i","portable-mark");
        ruler.setAttribute("aria-hidden","true");
        bar.style.width = (100 * horizon.survival) + "%"; ruler.append(bar);
        row.append(el("span","","Through " + horizon.time), ruler, el("strong","",percent(horizon.survival)),
          el("small","",horizon.atRisk + " spells still tracked at the start of this interval"));
        horizons.append(row);
      }
      durations.replaceChildren(el("h4","","Estimated chance the 2-year rate is still higher"), horizons,
        el("p","note","One interval is the step from one published quote to the next. Several spells can occur in the same economic cycle, so they may have more in common than spells chosen at random."));
      draw();
    }
    function chooseCutoff(through) {
      const address = new URL(window.location.href);
      address.search = new URLSearchParams({asof: through}).toString();
      address.hash = "treasury";
      // A normal navigation also works when the kit is opened from a local file.
      if (address.href !== window.location.href) window.location.assign(address.href);
    }
    range.addEventListener("input", draw);
    midBtn.addEventListener("click", () => chooseCutoff(interim.through));
    endBtn.addEventListener("click", () => chooseCutoff(study.through));
    const query = new URLSearchParams(location.search);
    const requested = query.get("asof");
    if (query.has("asof") && ![interim.through,study.through].includes(requested)) {
      host.replaceChildren(el("p", "note", "Unknown Treasury cutoff. Choose a dated view to load the source records."), periods);
      for (const item of [workbench,csv,config]) item.hidden = true;
      return;
    }
    setPeriod(requested ? requested === interim.through : query.get("study") !== "treasury");
  }
  drawDeviceStudy(window.SurvivalPortable);
  treasuryTrace(window.TreasuryStudy);
})();
