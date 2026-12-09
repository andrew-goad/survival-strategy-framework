"use strict";

const get = (id) => document.getElementById(id);
const integer = (number) => number.toLocaleString("en-US");
const percent = (fraction) => (fraction * 100).toFixed(1) + "%";
const points = (value) => (value >= 0 ? "+" : "−") + Math.abs(value).toFixed(2) + " points";

function element(tag, value, className) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  if (className) node.className = className;
  return node;
}
function option(select, value, text) {
  select.add(new Option(text, value));
}
function table(headers, rows) {
  const wrap = element("div", undefined, "table-wrap");
  const tableNode = element("table");
  const head = tableNode.createTHead().insertRow();
  for (const label of headers) {
    const cell = element("th", label);
    cell.scope = "col";
    head.append(cell);
  }
  const body = tableNode.createTBody();
  for (const values of rows) {
    const row = body.insertRow();
    values.forEach((value, index) => {
      const cell = element(index === 0 ? "th" : "td", value);
      if (index === 0) cell.scope = "row";
      row.append(cell);
    });
  }
  wrap.append(tableNode);
  return wrap;
}
function metric(name, value) {
  const card = element("div", undefined, "metric");
  card.append(element("span", name), element("strong", value));
  return card;
}
function initContents() {
  const menu = get("contents");
  menu.addEventListener("click", (event) => {
    if (event.target.closest("nav a")) menu.open = false;
  });
  document.addEventListener("click", (event) => {
    if (!menu.contains(event.target)) menu.open = false;
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menu.open) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
}

// A complete online release includes its own download. A locally served extraction may not.
async function showKitDownload() {
  const link = document.querySelector("[data-kit-download]");
  if (!link || !["http:", "https:"].includes(location.protocol)) return;
  const path = link.dataset.kitDownload;
  try {
    const response = await fetch(path, {method: "HEAD"});
    const type = (response.headers.get("content-type") || "").split(";")[0].trim().toLowerCase();
    const bytes = response.headers.get("content-length");
    const zipTypes = ["application/zip", "application/x-zip", "application/x-zip-compressed", "application/octet-stream", "binary/octet-stream"];
    if (response.ok && zipTypes.includes(type) && (bytes === null || Number(bytes) >= 22)) {
      link.href = path;
      link.hidden = false;
    }
  } catch {
    // File-only use and an unavailable download both leave the local run guide accessible.
  }
}
function initRetention(data) {
  const models = get("model"), horizons = get("horizon"), pair = get("disagreement");
  for (const model of data.models) option(models, model.id, model.label);
  for (const horizon of data.horizons) option(horizons, horizon, horizon + " months");
  models.value = "cox"; horizons.value = "12";
  for (const row of data.disagreements) option(pair, row.id, row.id + (row.change === "cox_only" ? " · Cox selects" : " · forest selects"));
  function renderModel() {
    const selected = data.models.find((row) => row.id === models.value);
    const month = Number(horizons.value);
    const h = selected.by_horizon.find((r) => r.month === month);
    const risk = data.support.find((r) => r.month === month);
    const metrics = element("div", undefined, "metrics");
    metrics.append(metric("Probability error (Brier) at month " + month, h.brier.toFixed(3)), metric("Ranking accuracy (AUC) at month " + month, h.dynamic_auc.toFixed(3)), metric("Predicted minus observed retention (percentage points)", points(100 * h.pred_minus_observed_survival)));
    get("model-results").replaceChildren(element("h3", selected.label), metrics, element("p", "At month " + month + ", " + integer(risk.at_risk) + " of " + integer(data.cohort.accounts) + " customers are still being followed and have yet to leave."));
    const description = selected.flag_count === null ? "The historical-rate model (Kaplan–Meier) gives everyone in a test group the same chance of staying." :
      "The model’s 12-month contact list includes " + percent(selected.event_capture_25pct) + " of departures by month 12 after adjusting for customers whose follow-up ended early. It shares " + integer(selected.overlap_vs_cox) + " of " + integer(data.capacity.selected_total) + " names with the original Cox model’s list.";
    get("lab-cohort").textContent = description + " Each of the " + data.cohort.folds + " test groups contains " + integer(data.cohort.test_per_fold) + " customers who were left out of that model fit.";
  }
  function renderPair() {
    const r = data.disagreements.find((row) => row.id === pair.value);
    const picked = (rank) => rank <= data.capacity.selected_per_fold ? "Selected" : "Outside the list";
    get("disagreement-result").replaceChildren(element("h3",r.id), element("p","Test group " + r.fold + " · " + integer(data.capacity.selected_per_fold) + " review slots for " + integer(r.cohort_size) + " customers."),
      table(["Model","Chance of leaving by month 12","Rank","Review list"], [["Cox",percent(r.cox_risk_12),integer(r.cox_rank),picked(r.cox_rank)],["Forest",percent(r.forest_risk_12),integer(r.forest_rank),picked(r.forest_rank)]]));
  }
  models.addEventListener("change", renderModel);
  horizons.addEventListener("change", renderModel);
  pair.addEventListener("change", renderPair);
  renderModel(); renderPair();
  renderExtensions(data);
}
function renderExtensions(data) {
  const ratio = data.aft.incident_time_ratio_range;
  get("aft-explanation").textContent = "For customers alike on the other measured factors, the five Weibull models predict that one more service incident in the previous 90 days multiplies the time to departure by " + ratio[0].toFixed(2) + "–" + ratio[1].toFixed(2) + ". A value below one means a shorter predicted stay.";
  const scores = get("scorecard");
  const rows = data.models.filter((m) => m.flag_count !== null).map((m) => [
    m.label, m.brier_12.toFixed(3), percent(m.event_capture_25pct), integer(m.overlap_vs_cox)
  ]);
  scores.replaceChildren(table(["Model", "Probability error (Brier)", "Share of departures on the list", "Names also on the Cox list"], rows));
  const stressMonth = get("cross-month");
  function renderStress() {
    const month = Number(stressMonth.value);
    const stress = data.stress;
    const rows = stress.models.filter((model) => ["cox", "forest", "two_phase"].includes(model.id)).map((model) => [
      model.label, percent(model.curves.high_friction.find((row) => row.month === month).survival),
      percent(model.curves.other.find((row) => row.month === month).survival), model.ibs_6_18.toFixed(3)
    ]);
    get("cross-result").replaceChildren(element("p", "Predicted retention at month " + month + " for " + integer(stress.test) + " customers kept separate for testing. The last column measures probability error across months 6–18. Lower is better."),
      table(["Model", "High friction", "Other customers", "Average error (integrated Brier)"], rows));
  }
  stressMonth.addEventListener("change", renderStress);
  renderStress();

}
initContents();
showKitDownload();
if (get("model-results")) {
  if (window.SurvivalRetentionLab) initRetention(window.SurvivalRetentionLab);
  else get("model-results").textContent = "Open the complete extracted kit to inspect the retention model results.";
}

function initForecast(studies) {
  const horizon = get("forecast-day"), study = get("forecast-study"), intro = get("forecast-split");
  function render() {
    const output = get("forecast-results"), data = study.value === "primary" ? studies : study.value === "larger" ? studies.externalValidation : null;
    const r = data?.byDay?.find(row => row.day === Number(horizon.value));
    const keys = ["historicalPredicted","historicalBrier","baselinePredicted","baselineBrier","modelPredicted","modelBrier","calibratedPredicted","calibratedBrier","observedPaid","observed"];
    if (!data || !r || !Number.isFinite(data.testN) || data.testN <= 0 || keys.some(k => !Number.isFinite(r[k]))) {
      intro.textContent = "Selected study: " + (study.selectedOptions[0]?.textContent || study.value) + "; horizon: day " + horizon.value + ".";
      output.replaceChildren(element("p", "Recorded comparison unavailable for this study and horizon. The fixed 25,000/day-60 four-method table and both original receipts remain available.", "note"));
      output.dataset.availability = "unavailable";
      return;
    }
    output.dataset.availability = "recorded";
    intro.textContent = "Training: " + integer(data.trainN) + " paths from " + integer(data.trainMerchants) + " merchants in " + data.trainingStudy + ". Holdout: " + integer(data.testN) + " paths from " + integer(data.testMerchants) + " distinct merchants in " + data.testStudy + ". A merchant can appear in both alternative economies.";
    const definitions = [["Training Kaplan–Meier","historicalPredicted","historicalBrier"],["Pace-only Cox","baselinePredicted","baselineBrier"],["Expanded Cox","modelPredicted","modelBrier"],["Calibrated pace","calibratedPredicted","calibratedBrier"]];
    const rows = definitions.map(([name,mean,brier]) => {const expected=Math.round(data.testN*r[mean]),gap=expected-r.observedPaid; return [name,percent(r[mean]),r[brier].toFixed(4),"≈"+integer(expected),(gap>=0?"+":"−")+integer(Math.abs(gap))];});
    const resultTable=table(["Recorded method","Mean payoff probability","Brier ↓","Expected paths ≈","Expected − recorded ≈"],rows);
    const caption=document.createElement("caption");caption.textContent=data.testStudy+" · payoff by monitoring day "+r.day+" · conditional on being open at day 30";resultTable.querySelector("table").prepend(caption);
    output.replaceChildren(element("p", "By monitoring day " + r.day + ", " + integer(r.observedPaid) + " of " + integer(data.testN) + " eligible financing paths had paid off (" + percent(r.observed) + ")."),resultTable,
      element("p", "Expected counts multiply each retained six-decimal mean probability by the eligible path count, then round half-up; signed gaps compare the rounded expected count with the exact recorded outcome. They are not individually classified people or cash. Both holdouts share the simulator family and calendar.", "note"));
  }
  study.addEventListener("change",render);horizon.addEventListener("change",render);render();
}
if (get("forecast-results")) {
  if (window.MSBF_FORECAST) initForecast(window.MSBF_FORECAST);
  else {
    get("forecast-results").textContent = "Recorded comparison unavailable: the saved comparison payload could not be loaded. The fixed four-method 25,000/day-60 table and both original receipts remain available.";
    get("forecast-day").disabled = true;
    get("forecast-study").disabled = true;
  }
}
