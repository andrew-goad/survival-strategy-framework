/* Offline adapter for one row per subject, one first event and right censoring. */
(() => {
  "use strict";
  const host = document.getElementById("question-studio");
  if (!host) return;

  const defaults = {
    question: "How long do machines run before their first service interruption?",
    entry: "Commissioning", event: "First service interruption",
    censor: "Monitoring ends while the machine is still running",
    unit: "days", horizon: 30, id_col: "device_id",
    duration_col: "days_observed", event_col: "interrupted", predictors: []
  };
  const sampleTimes = [[7,1],[10,0],[14,1],[18,1],[18,0],[24,0],[30,1],[30,0],[36,1],[40,1],[45,0],[50,0]];
  const sample = "device_id,days_observed,interrupted\n" +
    sampleTimes.map(([t, e], i) => ["D" + String(i + 1).padStart(2, "0"), t, e].join(",")).join("\n") + "\n";
  const $ = (name) => host.querySelector("#qs-" + name);
  const csvFields = ["id_col", "duration_col", "event_col"];
  const labels = ["question", "entry", "event", "censor", "unit"];
  const fmt = new Intl.NumberFormat("en-US", {maximumFractionDigits: 4});
  const percent = new Intl.NumberFormat("en-US", {style:"percent", maximumFractionDigits:1});
  const count = (n, singular, plural = singular + "s") => fmt.format(n) + " " + (n === 1 ? singular : plural);
  const node = (tag, cls, content) => {
    const element = document.createElement(tag);
    if (cls) element.className = cls;
    if (content !== undefined) element.textContent = content;
    return element;
  };
  const field = (id, label, tag, attrs = {}) => {
    const holder = node("div", "qs-field");
    const caption = node("label", "", label);
    caption.htmlFor = "qs-" + id;
    const input = node(tag);
    input.id = "qs-" + id;
    Object.assign(input, attrs);
    holder.append(caption, input);
    return holder;
  };
  const action = (id, label, type = "button") => {
    const button = node("button", "qs-btn", label);
    button.id = "qs-" + id;
    button.type = type;
    return button;
  };
  const form = node("form", "qs-form");
  form.noValidate = true;
  const dataHead = node("div", "qs-data-head");
  dataHead.append(node("h3", "", "Choose the records to follow"));
  const sourceLabel = node("div", "qs-source");
  sourceLabel.id = "qs-source";
  sourceLabel.setAttribute("role", "status");
  const sourceCredit = node("p", "qs-hint");
  sourceCredit.id = "qs-source-credit"; sourceCredit.hidden = true;
  const fileButton = node("label", "qs-file-button", "Choose a CSV");
  fileButton.htmlFor = "qs-file";
  const file = node("input", "qs-file");
  file.id = "qs-file";
  file.type = "file";
  file.accept = ".csv,text/csv";
  const reset = action("reset", "Use the 12-device example");
  const modelSample = action("model-sample", "Try 180 devices with starting measurements");
  const equipment = window.SurvivalPortable;
  const uploads = node("div", "qs-actions");
  uploads.append(file, fileButton, reset);
  if (equipment) uploads.append(modelSample);
  dataHead.append(sourceLabel, sourceCredit, uploads, node("p", "qs-hint", "Your CSV stays in this tab. Use one row for each ticket, device or other thing you follow. For a ticket, count days from the date it opened."));
  const mapping = node("details", "qs-mapping");
  const summary = node("summary", "", "Describe your question and choose the matching columns");
  const config = node("div", "qs-config");
  config.append(field("question", "What do you want to know?", "input", {type:"text",placeholder:"How long does a ticket stay open?"}));
  const fields = node("div", "qs-fields");
  fields.append(field("entry", "When the clock starts", "input", {type:"text",placeholder:"e.g. ticket opens"}),
    field("event", "Event you are waiting for", "input", {type:"text",placeholder:"e.g. ticket closes for the first time"}),
    field("censor", "When observation ends without an event", "input", {type:"text",placeholder:"e.g. last update still says open"}),
    field("unit", "Time unit", "input", {type:"text",placeholder:"e.g. days"}));
  const maps = node("div", "qs-maps");
  maps.append(field("id_col", "ID column", "select"), field("duration_col", "Elapsed time column", "select"), field("event_col", "Did it happen? (0 or 1)", "select"));
  config.append(fields, maps, node("p","qs-hint","Elapsed time must be greater than zero. Enter 1 if you saw the event happen. Enter 0 if tracking stopped first. A ticket still open at the last update gets a 0."));
  const predictors = node("fieldset", "qs-predictors");
  predictors.append(node("legend","","Measurements known at the start"));
  predictors.append(node("p","qs-hint","You can draw a curve with just the three columns above. To compare forecasts, choose numeric inputs (predictors) known on day one, such as a machine’s age at installation. Leave out anything learned later."));
  const predictorChoices = node("div","qs-choices");
  predictors.append(predictorChoices);
  config.append(predictors);
  mapping.append(summary, config);
  const control = node("div", "qs-controls");
  const run = action("run", "Draw the curve", "submit");
  control.append(field("horizon", "Time to check", "input", {type:"number", min:"0", step:"any", inputMode:"decimal"}), run);
  const feedback = node("p", "qs-feedback");
  feedback.id = "qs-feedback";
  feedback.setAttribute("role", "status");
  form.append(dataHead, mapping, control, feedback);
  const result = node("div", "qs-result");
  result.id = "qs-result";
  result.setAttribute("aria-live","polite");
  const work = node("div", "qs-work");
  work.append(form, result);
  const replay = node("details", "qs-replay");
  const replayBody = node("div");
  replayBody.append(node("p","","Save both files in the extracted framework folder, then run the command below there. The CSV contains your rows. The question file tells Python which columns to read and which time to check."));
  const downloads = node("div", "qs-actions");
  const getConfig = action("config","Download question.json"), getData = action("data","Download cohort.csv");
  downloads.append(getConfig, getData);
  replayBody.append(downloads);
  const command = node("pre");
  command.append(node("code","","python labs/your_question/run_question.py --config question.json --data cohort.csv --output runs/my-question"));
  replayBody.append(command);
  const modelHint = node("p","qs-hint");
  modelHint.id = "qs-model-hint";
  const compareCommand = node("pre");
  compareCommand.append(node("code", "", "./Run-Showcase.ps1 -Lab YourQuestion -Config ./question.json -Data ./cohort.csv -CompareModels -OutputDirectory ./runs/my-models"));
  replayBody.append(node("h4","","Compare forecasts at your chosen time"), modelHint, compareCommand);
  const lesson = node("a","","How to prepare your rows and choose starting measurements");
  lesson.href = "input-guide.html#columns";
  replayBody.append(lesson);
  replay.append(node("summary","","Save your files and repeat this result in Python"), replayBody);
  host.replaceChildren(work, replay);

  // Keep quoted fields, escaped quotes and quoted newlines intact when importing CSV.
  function parseCSV(raw) {
    const text = raw.replace(/^\uFEFF/, "");
    const records = [];
    let row = [], value = "", quoted = false, closed = false, hasContent = false;
    const endRow = () => {
      row.push(value);
      if (hasContent || row.length > 1 || value.length) records.push(row);
      row = []; value = ""; closed = false; hasContent = false;
    };
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (quoted) {
        if (ch !== '"') value += ch;
        else if (text[i + 1] === '"') { value += '"'; i++; }
        else { quoted = false; closed = true; }
      } else if (ch === ",") {
        row.push(value); value = ""; closed = false; hasContent = true;
      } else if (ch === "\r" || ch === "\n") {
        if (ch === "\r" && text[i + 1] === "\n") i++;
        endRow();
      } else if (closed || (ch === '"' && value.length)) {
        throw Error("A CSV field has an unexpected quote or text after its closing quote.");
      } else if (ch === '"') { quoted = true; hasContent = true; }
      else { value += ch; }
    }
    if (quoted) throw Error("A quoted CSV field is missing its closing quote.");
    endRow();
    if (records.length < 2) throw Error("Include a header and at least one observation.");
    const headers = records.shift();
    if (headers.some(h => !h.trim() || h !== h.trim()) || new Set(headers).size !== headers.length) {
      throw Error("Use distinct, nonempty column names with no surrounding spaces.");
    }
    records.forEach((r, i) => {
      if (r.length !== headers.length) throw Error("Record " + (i + 1) + " has a different number of fields from the header.");
    });
    return {headers, records};
  }
  const positive = (text) => {
    const literal = String(text).trim();
    const number = Number(literal);
    return /^[+]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(literal) && Number.isFinite(number) && number > 0 ? number : null;
  };
  let input = null, source = "", accepted = null, generation = 0;
  function selectedPredictors() {
    return Array.from(predictorChoices.querySelectorAll("input:checked"), checkbox => checkbox.value);
  }
  function refreshPredictors(chosen) {
    const roleNames = new Set(csvFields.map(key => $(key).value).filter(Boolean));
    const roleIndices = Array.from(roleNames, name => input.headers.indexOf(name));
    function usesRole(name) {
      if (roleNames.has(name)) return true;
      if (name.includes("_x_")) return name.split("_x_").some(usesRole);
      return name.endsWith("_sq") && usesRole(name.slice(0, -3));
    }
    predictorChoices.replaceChildren();
    for (let index = 0; index < input.headers.length; index++) {
      const name = input.headers[index];
      if (usesRole(name)) continue;
      const numeric = input.records.every(row => {
        const value = row[index].trim();
        return /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(value) && Number.isFinite(Number(value));
      });
      const varies = numeric && input.records.some(row => Number(row[index]) !== Number(input.records[0][index]));
      if (!varies) continue;
      const copiesRole = roleIndices.some(role => input.records.every(row =>
        row[role].trim() && Number(row[role]) === Number(row[index])));
      if (copiesRole) continue;
      const choice = node("label","qs-choice");
      const checkbox = node("input");
      checkbox.type = "checkbox"; checkbox.value = name; checkbox.checked = chosen.includes(name);
      choice.append(checkbox, node("span","",name)); predictorChoices.append(choice);
    }
    if (!predictorChoices.childElementCount) {
      predictorChoices.append(node("p","qs-hint","You can draw the curve now. To compare models, add a numeric starting measurement that varies across rows."));
    }
  }
  function clearResult(message) {
    accepted = null;
    getConfig.disabled = getData.disabled = true;
    compareCommand.hidden = true;
    modelHint.textContent = "Draw the curve to apply your choices.";
    result.replaceChildren(node("h3", "", "Your curve"), node("p", "qs-hint", message));
  }
  function dirty() {
    feedback.textContent = "";
    clearResult("Draw the curve to see the chance of reaching your chosen time without the event.");
  }
  function populate(raw, name, initial, credit) {
    const parsed = parseCSV(raw);
    input = parsed; source = raw;
    sourceLabel.textContent = name + " · " + count(parsed.records.length, "subject record");
    sourceCredit.hidden = !credit;
    sourceCredit.replaceChildren();
    if (credit) {
      const sourceLink = node("a","","TVmaze data");
      const licenseLink = node("a","","CC BY-SA 4.0");
      sourceLink.href = credit.source; licenseLink.href = credit.license;
      sourceCredit.append(credit.description + " The derived data are licensed under ", licenseLink, ". ", sourceLink);
    }
    csvFields.forEach(key => {
      const select = $(key);
      select.replaceChildren(new Option("Choose a column", ""));
      parsed.headers.forEach(h => select.add(new Option(h, h)));
      select.value = (initial && initial[key]) || "";
    });
    labels.forEach(key => { $(key).value = initial ? initial[key] : ""; });
    $("horizon").value = initial ? initial.horizon : "";
    refreshPredictors(initial ? initial.predictors : []);
    if (initial) calculate();
    else {
      dirty(); mapping.open = true;
      feedback.textContent = "Match the ID, time and event columns. Then describe what starts and stops the clock and enter a time to check.";
    }
  }
  function collect() {
    if (!input) throw Error("Choose a CSV or use the teaching sample to begin.");
    const q = {};
    for (const key of labels) {
      q[key] = $(key).value.trim();
      if (!q[key]) { mapping.open = true; $(key).focus(); throw Error("Fill in the question, the starting point, the event, when tracking stops and the time unit."); }
    }
    q.horizon = positive($("horizon").value);
    if (!q.horizon) { $("horizon").focus(); throw Error("Enter a time greater than zero in the unit you chose, such as 10 days."); }
    csvFields.forEach(key => { q[key] = $(key).value; });
    if (csvFields.some(k => !q[k]) || new Set(csvFields.map(k => q[k])).size !== 3) {
      mapping.open = true; throw Error("Choose three different columns for ID, elapsed time and event.");
    }
    q.predictors = selectedPredictors();
    return q;
  }
  function reachedMedian(table, index, survival) {
    // Rounding can put an exact half just above 0.5. Only ambiguous steps need integer arithmetic.
    if (Math.abs(survival - 0.5) > 3 * (index + 1) * Number.EPSILON) return survival < 0.5;
    let numerator = 1n, denominator = 1n, blockStart = 0;
    for (let i = 0; i <= index; i++) {
      const {risk, events, censored} = table[i];
      if (!blockStart) blockStart = risk;
      // Consecutive event-only steps telescope to one ratio; a censor starts a new block.
      if (censored || i === index) {
        numerator *= BigInt(risk - events);
        denominator *= BigInt(blockStart);
        blockStart = 0;
      }
    }
    return 2n * numerator <= denominator;
  }
  function estimate(dataset, q) {
    const ids = new Set(), grouped = new Map();
    const [idIndex, timeIndex, eventIndex] = csvFields.map(k => dataset.headers.indexOf(q[k]));
    for (const [i,row] of dataset.records.entries()) {
      const id = row[idIndex].trim();
      const time = positive(row[timeIndex]);
      const flag = row[eventIndex].trim();
      if (!id || ids.has(id)) throw Error("Record " + (i + 1) + " has a missing or repeated subject ID.");
      if (time === null) throw Error("Record " + (i + 1) + " needs finite positive elapsed time.");
      if (!["0","1"].includes(flag)) throw Error("Record " + (i + 1) + " needs an event indicator of 0 or 1.");
      ids.add(id);
      const group = grouped.get(time) || {time, events:0, censored:0};
      group[flag === "1" ? "events":"censored"]++;
      grouped.set(time, group);
    }
    const table = Array.from(grouped.values()).sort((a,b) => a.time - b.time);
    let risk = ids.size, survival = 1, sH = 1, atRisk = ids.size, events = 0, censored = 0;
    let median = null;
    for (const [index, t] of table.entries()) {
      t.risk = risk;
      survival *= (risk - t.events) / risk;
      t.survival = survival;
      if (median === null && t.events && reachedMedian(table, index, survival)) median = t.time;
      risk -= t.events + t.censored;
      if (t.time < q.horizon) atRisk -= t.events + t.censored;
      if (t.time <= q.horizon) { sH = survival; events += t.events; censored += t.censored; }
    }
    const end = table[table.length - 1].time;
    return {table, end, total:ids.size, sH, atRisk, events, censored, median, supported:q.horizon <= end};
  }

  const ns = "http://www.w3.org/2000/svg";
  function svgElement(tag, attrs, text) {
    const el = document.createElementNS(ns, tag);
    Object.entries(attrs).forEach(([key,value]) => el.setAttribute(key, String(value)));
    if (text !== undefined) el.textContent = text;
    return el;
  }
  function chart(study, q) {
    const W = 480, H = 210, left = 46, right = 22, top = 16, bottom = 36, height = H - top - bottom;
    const plotWidth = W - left - right;
    const x = t => left + (t / study.end) * plotWidth, y = s => top + (1 - s) * height;
    const s = svgElement("svg", {viewBox:"0 0 " + W + " " + H, role:"img", "aria-label":
      "Estimated chance of reaching each time without the event. Time is measured in " + q.unit + ". The event table provides numeric values."});
    for (const level of [0,.5,1]) {
      s.append(svgElement("line", {x1:left,x2:W-right,y1:y(level),y2:y(level),class:"qs-grid"}),
        svgElement("text",{x:left-5,y:y(level)+4,"text-anchor":"end"},percent.format(level)));
    }
    for (const ratio of [0,.5,1]) {
      s.append(svgElement("text",{x:x(study.end*ratio),y:H-14,"text-anchor":"middle"},fmt.format(study.end*ratio)));
    }
    // Preserve the step at every distinct event time; simultaneous censors exit after that step.
    let path = "M " + left + " " + y(1);
    for (const t of study.table) if (t.events) path += " H " + x(t.time).toFixed(3) + " V " + y(t.survival).toFixed(3);
    path += " H " + x(study.end);
    s.append(svgElement("path", {d:path,class:"qs-curve"}));
    if (study.supported) {
      s.append(svgElement("line", {x1:x(q.horizon),x2:x(q.horizon),y1:top,y2:y(0),class:"qs-horizon"}),
        svgElement("circle",{cx:x(q.horizon),cy:y(study.sH),r:4.5,class:"qs-point"}));
    }
    return s;
  }
  function render(study, q) {
    const heading = node("h3", "", q.question);
    const eyebrow = node("p", "qs-subhead", "Survival curve · Kaplan–Meier estimate");
    const mark = node("strong","qs-value",study.supported ? percent.format(study.sH) : "Beyond follow-up");
    const explanation = study.supported ?
      "estimated chance of reaching " + fmt.format(q.horizon) + " " + q.unit + " without the event." :
      "Last observed time is " + fmt.format(study.end) + " " + q.unit + ". Choose a time within the records for an estimate.";
    const score = node("p", "qs-score");
    score.append(mark, node("span","",explanation));
    const figure = node("figure","qs-figure");
    figure.append(chart(study, q), node("figcaption","","Time in " + q.unit + ". Each drop marks a time when the study recorded an event."));
    const numbers = node("p", "qs-reading", study.supported ?
      "Just before " + fmt.format(q.horizon) + " " + q.unit + ", the study was still following " + count(study.atRisk,"case") + " without the event. Through that time it recorded " + count(study.events,"event") + ". Tracking stopped before an event for " + count(study.censored,"case") + "." :
      count(study.total,"case") + " contributed to this curve.");
    const limits = node("details", "qs-interpretation");
    limits.append(node("summary","","What does this probability mean?"));
    const definition = node("dl","qs-def");
    for (const [name,value] of [["Clock starts", q.entry], ["Event we are waiting for",q.event], ["Tracking stops early when",q.censor]]) {
      definition.append(node("dt","",name),node("dd","",value));
    }
    limits.append(definition);
    limits.append(node("p","qs-hint",study.median === null ?
      "The estimated event-free curve stays above 50% throughout observed follow-up." :
      "The estimated median time to the event is " + fmt.format(study.median) + " " + q.unit + ", when the event-free curve first reaches 50% or less."));
    if (study.supported) limits.append(node("p","qs-hint","The estimated probability of having experienced the event by " +
      fmt.format(q.horizon) + " " + q.unit + " is " + percent.format(1 - study.sH) + "."));
    limits.append(node("p","qs-hint","The curve assumes the cases you lose track of would have a similar chance of the event as the cases you can still follow at that time. For example, if the hardest tickets disappear from the log, the curve can make the wait look too short."));
    const detail = node("details", "qs-life");
    detail.append(node("summary","","See the counts behind the curve"));
    detail.append(node("p","qs-hint","At risk counts the cases still tracked without an event just before that time. Censored counts the cases whose records end at that time while they are still event-free."));
    const pivot = study.table.findIndex(row => row.time >= q.horizon);
    const start = Math.max(0,Math.min(study.table.length-12,(pivot === -1 ? study.table.length : pivot)-5));
    const selected = study.table.slice(start,start+12);
    const table = node("table");
    const tableCaption = node("caption","", (selected.length === study.table.length ? "All observed times" : "Up to twelve recorded times near the time you chose") + " · " + q.unit);
    const head = node("thead"), row = node("tr");
    ["Time","At risk","Events","Censored","Event-free"].forEach(t => {const th = node("th","",t); th.scope="col"; row.append(th);});
    head.append(row); table.append(tableCaption,head);
    const body = node("tbody");
    selected.forEach(t => {const tr = node("tr"); [fmt.format(t.time),fmt.format(t.risk),fmt.format(t.events),fmt.format(t.censored),percent.format(t.survival)].forEach(v => tr.append(node("td","",v)));body.append(tr);});
    table.append(body);
    const tableWrap = node("div","qs-life-scroll");
    tableWrap.append(table);
    detail.append(tableWrap);
    result.replaceChildren(eyebrow, heading, score, figure, numbers, limits, detail);
  }
  function calculate() {
    feedback.textContent = "";
    try {
      const q = collect(), study = estimate(input, q);
      render(study, q);
      accepted = q;
      getData.disabled = getConfig.disabled = false;
      compareCommand.hidden = !q.predictors.length || !study.supported;
      if (!q.predictors.length) {
        modelHint.textContent = "To compare forecasts, choose at least one numeric starting measurement. The 180-device file includes each machine’s age and load at installation.";
      } else if (!study.supported) {
        modelHint.textContent = "Choose a time your records cover, then draw the curve again before comparing forecasts.";
      } else {
        modelHint.textContent = "The exported definition uses " + q.predictors.join(", ") + ". Install requirements-models.txt in the extracted kit and run the PowerShell command. It compares three predictive models with the group curve. Each method forecasts the same cases while their outcomes are hidden from it.";
      }
    } catch (error) {
      clearResult("Check your settings and run the estimate again.");
      feedback.textContent = error.message;
    }
  }
  function clearStudyAddress() {
    // A shared study URL identifies published evidence. Local inputs exist only in this tab.
    const address = new URL(location.href);
    address.searchParams.delete("study");
    address.searchParams.delete("asof");
    address.hash = "apply";
    if (address.href !== location.href) history.replaceState(history.state, "", address.href);
  }
  async function loadFile() {
    const selected = file.files[0];
    if (!selected) return;
    clearStudyAddress();
    const request = ++generation;
    sourceCredit.hidden = true; sourceCredit.replaceChildren();
    input = null; source = ""; clearResult("Reading the selected CSV…");
    feedback.textContent = "";
    sourceLabel.textContent = selected.name;
    try {
      const raw = new TextDecoder("utf-8", {fatal:true}).decode(await selected.arrayBuffer());
      if (request !== generation) return;
      populate(raw,selected.name,null);
    } catch (error) {
      if (request !== generation) return;
      clearResult("Choose a valid CSV or return to the teaching sample.");
      feedback.textContent = error.message;
    }
  }
  function download(name, data, mime) {
    const url = URL.createObjectURL(new Blob([data],{type:mime}));
    const anchor = node("a");
    anchor.href = url; anchor.download = name; document.body.append(anchor); anchor.click(); anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  }
  getConfig.addEventListener("click",() => {if (accepted) download("question.json",JSON.stringify(accepted,null,2)+"\n","application/json");});
  getData.addEventListener("click",() => {if (accepted) download("cohort.csv",source,"text/csv;charset=utf-8");});
  maps.addEventListener("change", () => { if (input) refreshPredictors(selectedPredictors()); });
  config.addEventListener("input",dirty);
  config.addEventListener("change",dirty);
  $("horizon").addEventListener("input",dirty);
  form.addEventListener("submit",e => {e.preventDefault(); calculate();});
  file.addEventListener("change",loadFile);
  reset.addEventListener("click",() => {
    clearStudyAddress();
    generation++; file.value = ""; mapping.open = false;
    populate(sample,"Illustrative 12-device cohort",defaults);
  });
  modelSample.addEventListener("click", () => {
    if (!equipment) return;
    clearStudyAddress();
    generation++; file.value = ""; mapping.open = true;
    populate(equipment.csv, "Synthetic 180-device modeling cohort", equipment.question);
  });
  const query = new URLSearchParams(location.search);
  const studyKey = query.get("study");
  const studies = window.SurvivalFieldStudies || {};
  if (studyKey && Object.hasOwn(studies, studyKey)) {
    let study = studies[studyKey];
    if (studyKey === "treasury" && query.has("asof")) {
      const cutoff = query.get("asof");
      study = [study, study.historical].find(snapshot => snapshot.as_of_date === cutoff);
      if (!study) {
        sourceLabel.textContent = "Unknown Treasury cutoff";
        clearResult("Choose a dated Treasury view or upload your own cohort.");
        return;
      }
    }
    function openStudy() {
      generation++; file.value = ""; mapping.open = false;
      populate(study.csv, study.label + " · " + (study.source_type || "Observed"), study.question, study.attribution);
    }
    openStudy();
    for (const link of document.querySelectorAll("[data-workbench-study]")) {
      if (link.dataset.workbenchStudy === studyKey) link.addEventListener("click",openStudy);
    }
  } else {
    populate(sample,"Illustrative 12-device cohort",defaults);
  }
})();
