/* A buyer can only see releases through the first qualifying rate or their deadline. */
(() => {
  "use strict";
  const get = id => document.getElementById(id);
  const menu = get("mortgage-menu");
  menu.addEventListener("click", event => {
    if (event.target.closest("a")) menu.open = false;
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.open) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
  const data = window.MortgageLockReplay;
  if (!data || data.cases.length !== 2) {
    get("sheet-1").textContent = "Open the study guide below to read the two decisions and the calculation.";
    return;
  }

  const choices = [null, null];
  const weeks = ["one week", "two weeks", "three weeks", "four weeks"];
  const fullDate = new Intl.DateTimeFormat("en-US", {month:"long", day:"numeric", year:"numeric", timeZone:"UTC"});
  const shortDate = new Intl.DateTimeFormat("en-US", {month:"short", day:"numeric", timeZone:"UTC"});
  const money = new Intl.NumberFormat("en-US", {style:"currency", currency:"USD", maximumFractionDigits:0});
  const rate = value => Number(value).toFixed(2) + "%";
  const date = (value, format=shortDate) => format.format(new Date(value + "T12:00:00Z"));
  let deadline = 4;

  function monthly(annual) {
    const m = annual / 1200;
    return data.principal * m / (1 - (1 + m) ** (-12 * data.term_years));
  }

  function textNode(tag, content) {
    const node = document.createElement(tag);
    node.textContent = content;
    return node;
  }

  function moveTo(node) {
    node.focus({preventScroll:true});
    node.scrollIntoView({block:"start"});
  }

  function traceChart(rows, target, label) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 360 148");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", label);
    const add = (tag, attr, content) => {
      const mark = document.createElementNS(ns, tag);
      Object.entries(attr).forEach(([key, value]) => mark.setAttribute(key, String(value)));
      if (content !== undefined) mark.textContent = content;
      svg.append(mark);
    };
    const values = rows.map(record => record.rate);
    const min = Math.floor((Math.min(...values, target) - 0.025) * 10) / 10;
    const max = Math.ceil((Math.max(...values, target) + 0.025) * 10) / 10;
    const x = index => 48 + (index * 243) / (rows.length - 1);
    const y = value => 111 - (91 * (value - min)) / (max - min);
    for (const tick of [max, min]) {
      add("line", {x1:44, x2:296, y1:y(tick), y2:y(tick), stroke:"#d5ded7"});
      add("text", {x:38, y:y(tick)+4, "text-anchor":"end"}, tick.toFixed(1)+"%");
    }
    add("line", {x1:44, x2:300, y1:y(target), y2:y(target), stroke:"#a05d33", "stroke-width":1.5, "stroke-dasharray":"5 3"});
    add("text", {x:305,y:y(target)+4,class:"target-value"}, rate(target));
    add("polyline", {points:rows.map((record, i) => x(i)+","+y(record.rate)).join(" "), fill:"none", stroke:"#28715f", "stroke-width":3});
    rows.forEach((record, i) => add("circle", {cx:x(i), cy:y(record.rate), r:4.6, fill:"#28715f", stroke:"white", "stroke-width":1.6}));
    add("text", {x:x(0), y:136}, date(rows[0].date));
    add("text", {x:x(rows.length-1), y:136, "text-anchor":"end"}, date(rows.at(-1).date));
    return svg;
  }

  function showResult(index) {
    const buyer = data.cases[index];
    const number = index + 1;
    const observations = buyer.releases.slice(0, deadline);
    const hit = observations.findIndex(release => release.rate <= buyer.target);
    const path = hit < 0 ? observations : observations.slice(0, hit + 1);
    const last = path.at(-1);
    const rows = [buyer, ...path];
    const locked = monthly(buyer.rate);
    const waited = monthly(last.rate);
    const isLock = choices[index] === "lock";
    const outcome = get("outcome-" + number);
    const part = get("outcome-template").content.cloneNode(true);
    const select = selector => part.querySelector(selector);
    select(".result-choice").textContent = "Buyer " + number + " · You chose to " + (isLock ? "lock" : "wait");
    const title = select(".result-title");
    title.id = "result-title-" + number;
    const difference = Math.round(Math.abs(waited - locked));
    const savedBelowTarget = hit < 0 && waited < locked && difference > 0;
    if (hit >= 0) {
      title.textContent = "The target arrived " + (hit === 0 ? "one week" : (hit + 1) + " weeks") + " later.";
    } else if (savedBelowTarget) {
      title.textContent = "The rate missed your target. Waiting still saved about " + money.format(difference) + " a month.";
    } else {
      title.textContent = "Time ran out before the target arrived.";
    }
    const observation = hit >= 0
      ? "On " + date(last.date) + ", the published rate reached " + rate(last.rate) + ", crossing the " + rate(buyer.target) + " target."
      : "On " + date(last.date) + ", the last published rate before your deadline was " + rate(last.rate) + ". " + (deadline === 1 ? "That reading stayed above " : "All " + deadline + " readings stayed above ") + rate(buyer.target) + ".";
    select(".result-explanation").textContent = observation + " " + (isLock ? "Your lock kept the starting rate of " + rate(buyer.rate) + "." : "The waiting rule takes the " + rate(last.rate) + " rate.");
    select(".lock-dollars").textContent = money.format(locked);
    select(".wait-dollars").textContent = money.format(waited);
    select(".payment-difference").textContent = difference
      ? "Waiting " + (waited < locked ? "saved " : "cost ") + "about " + money.format(difference) + " a month compared with locking."
      : "The rounded monthly payments are equal.";
    if (savedBelowTarget) {
      select(".payment-difference").textContent = "Both amounts cover monthly principal and interest.";
    }
    const desc = "Weekly averages from " + date(buyer.date) + " to " + date(last.date) + ". Target " + rate(buyer.target) + ". " + rows.map(record => date(record.date) + ", " + rate(record.rate)).join(". ");
    select(".chart-slot").append(traceChart(rows, buyer.target, desc));
    const table = select("table");
    table.id = "rates-" + number;
    table.setAttribute("aria-label", "Weekly mortgage rates for buyer " + number);
    rows.forEach((record, i) => {
      const tr = document.createElement("tr");
      const th = textNode("th", date(record.date));
      th.scope = "row";
      let note = "Keep waiting";
      if (i === 0) note = "Start";
      else if (i === rows.length - 1) note = hit >= 0 ? "First hit" : "Deadline";
      tr.append(th, textNode("td", rate(record.rate)), textNode("td", note));
      table.tBodies[0].append(tr);
    });
    const next = select(".result-next");
    if (index === 0) {
      next.append(textNode("p", hit >= 0
        ? "That first lower rate is the starting point for a different buyer. Make the choice again."
        : "A different buyer starts on September 19. Make the choice using the rate available on that day."));
      const button = textNode("button", "Meet the second buyer");
      button.type = "button";
      button.id = "next-buyer";
      button.setAttribute("aria-controls","buyer-2");
      button.addEventListener("click", () => {
        get("buyer-2").hidden = false;
        moveTo(get("second-title"));
      });
      next.append(button);
    } else {
      const link = textNode("a", "Did the Treasury signal help across other weeks?");
      link.href = "#signal";
      const guide = textNode("a", "Next · Use your own data");
      guide.id = "own-data-next";
      guide.className = "button primary";
      guide.href = "input-guide.html";
      const evidence = textNode("p", "");
      evidence.append(link);
      next.append(guide, evidence);
    }
    const change = textNode("button", "Try a different deadline");
    change.className = "retry-deadline";
    change.type = "button";
    change.addEventListener("click", () => moveTo(get("deadline-" + number)));
    next.append(change);
    outcome.replaceChildren(part);
    outcome.hidden = false;
  }

  function changeDeadline(value) {
    deadline = Number(value);
    document.querySelectorAll(".deadline-row select").forEach(select => { select.value = value; });
    document.querySelectorAll("[data-weeks]").forEach(span => { span.textContent = weeks[deadline - 1]; });
    choices.forEach((choice, index) => { if (choice) showResult(index); });
  }

  data.cases.forEach((buyer, index) => {
    const number = index + 1;
    const sheet = get("buyer-sheet").content.cloneNode(true);
    sheet.querySelector(".rate-date").textContent = date(buyer.date, fullDate) + " · U.S. weekly average";
    sheet.querySelector(".origin-rate").textContent = rate(buyer.rate);
    sheet.querySelector(".origin-payment").textContent = money.format(monthly(buyer.rate));
    sheet.querySelector(".treasury-clue").textContent = "The 10-year Treasury yield fell " + Math.abs(buyer.treasury_change).toFixed(2) + " percentage points over four weeks.";
    sheet.querySelector(".choice-rule").textContent = "If you wait, take the first weekly rate at or below " + rate(buyer.target) + ". If it never gets there in time, take the last rate before closing.";
    const selector = sheet.querySelector("select");
    selector.id = "deadline-" + number;
    selector.setAttribute("aria-label", "Time until closing for buyer " + number);
    selector.addEventListener("change", () => changeDeadline(selector.value));
    if (index === 1) {
      const note = textNode("p", "Changing the deadline updates both buyers.");
      note.className = "shared-setting";
      selector.closest("label").after(note);
    }
    const buttons = Array.from(sheet.querySelectorAll("[data-choice]"));
    buttons.forEach(button => {
      const choice = button.dataset.choice;
      button.id = choice + "-" + number;
      button.setAttribute("aria-controls", "outcome-" + number);
      if (choice === "lock") button.textContent = "Lock at " + rate(buyer.rate);
      button.addEventListener("click", () => {
        choices[index] = choice;
        buttons.forEach(other => other.setAttribute("aria-pressed", String(other === button)));
        showResult(index);
        moveTo(get("result-title-" + number));
      });
    });
    get("sheet-" + number).append(sheet);
  });

  function showPilot(pilot) {
    const panel = document.createElement("div");
    panel.className = "pilot-card";
    panel.append(textNode("h3", "Treasury direction added little in this later test."));
    const {falling, flat_or_rising:steady} = pilot.earlier;
    panel.append(textNode("p", "In 2024–25 the target appeared within four weeks on " + falling.hits + " of " + falling.starts + " starts after Treasury yields fell, and " + steady.hits + " of " + steady.starts + " after they held steady or rose. That gave the extra clue a reason to be tested."));
    const later = pilot.later;
    panel.append(textNode("p", "The later test looked different. In " + later.starts + " starting weeks in 2026, the quarter-point drop came in time just " + (later.hits === 1 ? "once" : later.hits + " times") + ". Using the latest Treasury reading dated before the mortgage release slightly increased the error. With a slightly older reading, the result went the other way."));
    const notes = document.createElement("details");
    notes.className = "pilot-notes";
    notes.append(textNode("summary", "Compare the forecast errors"));
    const table = document.createElement("table");
    table.append(textNode("caption", "Average squared probability error (Brier score). Lower is better."));
    const header = table.createTHead().insertRow();
    ["Information used", "Later error"].forEach(value => { const cell = textNode("th",value);cell.scope = "col";header.append(cell); });
    const body = table.createTBody();
    [["Mortgage direction",later.mortgage_only_brier],["Mortgage and Treasury directions",later.with_treasury_brier]].forEach(([name,value]) => {
      const row = body.insertRow();
      const th = textNode("th",name);th.scope="row";row.append(th,textNode("td",value.toFixed(4)));
    });
    notes.append(table,textNode("p","Moving the Treasury reading back one more trading observation changed the combined score to " + later.lagged_treasury_brier.toFixed(4) + ". That small reversal shows how sensitive the result was to when the clue was measured."),textNode("p","The rules were fixed at the end of 2025 using outcomes already visible. Later starts had four full releases by November 25, 2026. Consecutive starting weeks share later releases, and only one target was reached. That leaves little evidence for choosing between these forecasts."));
    panel.append(notes);
    get("pilot-results").append(panel);
  }
  if (data.pilot?.later) showPilot(data.pilot);
})();
