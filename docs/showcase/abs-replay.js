/* The only case-day estimates come from a receipt built with games completed before the batter’s decision. */
(() => {
  "use strict";
  const get = id => document.getElementById(id);
  const source = window.ABS_REPLAY_DATA || {};
  const choiceButtons = Array.from(document.querySelectorAll("[data-call]"));
  const fmt = new Intl.NumberFormat("en-US");
  const percent = value => Number.isFinite(value) ? (100 * value).toFixed(1) + "%" : null;
  const validProbability = value => Number.isFinite(value) && value >= 0 && value <= 1;
  const make = (tag, text, className) => {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    if (className) element.className = className;
    return element;
  };
  const block = (host, text, style) => {
    if (text) host.append(make("p", text, style));
  };
  function link(host, label, url) {
    if (!url || !label) return;
    const a = make("a", label);
    a.href = url;
    host.append(a);
  }
  const shortDate = new Intl.DateTimeFormat("en-US", {month:"short",day:"numeric",timeZone:"UTC"});
  function metricRow(list, caption, probability, className) {
    const group = make("div", undefined, "abs-metric");
    group.append(make("dt", caption));
    const value = make("dd", percent(probability), className);
    const track = make("span", undefined, "abs-track");
    track.setAttribute("aria-hidden", "true");
    const fill = make("i");
    fill.style.width = (100 * probability) + "%";
    track.append(fill);
    value.append(track);
    group.append(value);
    list.append(group);
  }
  function populateEstimate(hostId, detailId, item, later) {
    const host = get(hostId), detail = get(detailId);
    host.replaceChildren(); detail.replaceChildren();
    if (!item || !validProbability(item.probability) || !item.asOf ||
        item.asOf >= "2026-04-10" || !Number.isInteger(item.n) || item.n < 1) {
      host.append(make("strong", "Earlier-game forecast unavailable", "abs-unavailable"));
      block(host, item?.reason || "This copy has no verified forecast from before April 10.");
      return;
    }
    const pair = make("dl", undefined, "abs-pair");
    metricRow(pair, "April 10 forecast", item.probability, "abs-value");
    const h = item.heldout;
    host.append(pair);
    if (h && validProbability(h.rate) && Number.isInteger(h.decisions) && h.decisions > 0) {
      metricRow(pair, "Later games", h.rate, "abs-observed-value");
      const detailText = later ?
        fmt.format(h.events) + " of " + fmt.format(h.decisions) + " times teams let a similar pitch go, they later had a better call to challenge." :
        fmt.format(h.events) + " of " + fmt.format(h.decisions) + " similar challenges by hitters changed the call.";
      block(host, detailText, "abs-later-check");
      if (later) {
        const gap = 100 * (item.probability - h.rate);
        const direction = gap >= 0 ? "high" : "low";
        const msg = Math.abs(gap) < .05 ? "The forecast matched the later rate to one decimal place." :
          "The forecast was " + Math.abs(gap).toFixed(1) + " percentage points too " + direction + ".";
        block(host, msg, "abs-miss");
      }
      if (h.testStart && h.testEnd) {
        const from = shortDate.format(new Date(h.testStart + "T00:00:00Z"));
        const to = shortDate.format(new Date(h.testEnd + "T00:00:00Z"));
        block(detail, "We checked " + fmt.format(h.decisions) + " decisions in " + fmt.format(h.games) +
          " games, " + from + " through " + to + ".", "abs-data");
      }
    } else {
      block(host, "No later games matched this situation.", "abs-later-check");
    }
    block(detail, item.meaning);
    block(detail, item.support, "abs-data");
    block(detail, item.uncertainty, "abs-data");
    block(detail, item.limitation, "abs-data");
    block(detail, item.laterCheck, "abs-data");
  }
  function renderBreakdown(w) {
    if (!w) return;
    const host = get("later-breakdown");
    host.replaceChildren();
    block(host, "Of " + fmt.format(w.waits) + " passes, " + fmt.format(w.events) +
      " led to a better call before the wait ended. On " + fmt.format(w.official) + " occasions, an official ABS overturn showed the later call was wrong. " +
      "On the other " + fmt.format(w.inferred) + ", the team let the later call stand. Pitch tracking suggests a review would have changed it.");
    block(host, "The " + fmt.format(w.events) + " waits led to " + fmt.format(w.uniquePitches) +
      " distinct pitches because several earlier passes can lead to the same pitch. On " + fmt.format(w.defense) +
      " waits, the first better call came when the team was pitching.");
    get("how-counted").hidden = false;
  }
  function backtest() {
    const host = get("backtest");
    if (!source.validation || source.validation.length === 0) {
      block(host, "This copy has no verified test results for later games.");
      return;
    }
    for (const group of source.validation) {
      host.append(make("h3", group.title));
      block(host, group.description);
      if (group.rows?.length) {
        const table = make("table");
        const caption = make("caption", group.caption);
        table.append(caption);
        const head = table.createTHead().insertRow();
        group.headers.forEach(label => { const cell = make("th", label); cell.scope = "col"; head.append(cell); });
        const body = table.createTBody();
        group.rows.forEach(values => {
          const row = body.insertRow();
          values.forEach((v,i) => {const td = make(i ? "td" : "th", v); if (!i) td.scope = "row"; row.append(td);});
        });
        host.append(table);
      }
      block(host, group.note, "abs-data");
    }
    if (source.researchLinks?.length) {
      const links = make("div", undefined, "abs-source-links");
      for (const item of source.researchLinks) link(links, item.label, item.url);
      host.append(links);
    }
  }
  function waitingEvidence(w) {
    if (!w || !Number.isInteger(w.rows) || w.rows < 1 || w.points?.length !== 3) return;
    if (!w.points.every((p,i) => p.inning === i+7 && validProbability(p.share) &&
        Number.isInteger(p.found) && Math.abs(p.share - p.found/w.rows)<0.00001)) return;
    get("wait-population").textContent = fmt.format(w.rows) + " observed passes across " + fmt.format(w.games) +
      " later games (" + w.start_date + " through " + w.end_date + "). These hitters let a seventh-inning call stand when a reversal was worth at least 0.10 but less than 0.20 runs. Each percentage counts all " + fmt.format(w.rows) + " decisions.";
    const points=get("wait-points");
    for (const p of w.points) {
      const row=make("div"),track=make("i"),fill=make("b");
      track.setAttribute("aria-hidden","true");fill.style.width=(100*p.share)+"%";
      track.append(fill);
      row.append(make("span","By end of inning "+p.inning), track, make("strong",percent(p.share)),make("small",fmt.format(p.found)+" of "+fmt.format(w.rows)));
      points.append(row);
    }
    get("wait-ending").textContent = fmt.format(w.first_defense)+" of "+fmt.format(w.total_found)+
      " first better calls came while the team was on defense. "+fmt.format(w.until_final_loss)+
      " waits ended when the team lost its last challenge. On "+fmt.format(w.until_end)+
      ", regulation ended first. "+(w.excluded_uncertain ? "Tracking was incomplete for "+fmt.format(w.excluded_uncertain)+" other decisions." : "Tracking covered every decision in this comparison.")+
      " Multiple passes can lead to the same later pitch.";
    get("waiting-evidence").hidden = false;
  }
  function closeRuling() {
    get("ruling").hidden = true;
    get("reveal").setAttribute("aria-expanded","false");
    get("reveal").querySelector("span").textContent = "+";
    get("ruling-links").replaceChildren();
  }
  function drawZone(t) {
    if (!t || ![t.xFeet,t.zFeet,t.lowFeet,t.highFeet,t.radiusInches,t.halfWidthInches,t.clearanceInches].every(Number.isFinite)) return;
    const canvas = get("zone-drawing"), ctx = canvas.getContext("2d");
    if (!ctx) return;
    const unit = 8, x = inches => 256 + unit * inches, y = inches => 313 - unit * (inches - 7);
    const w = t.halfWidthInches, high = 12 * t.highFeet, low = 12 * t.lowFeet;
    ctx.fillStyle = "#edf0e5"; ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.fillStyle = "#fffdf3"; ctx.strokeStyle = "#55765f"; ctx.lineWidth = 3;
    ctx.fillRect(x(-w),y(high), 2*w*unit,(high-low)*unit);
    ctx.strokeRect(x(-w),y(high), 2*w*unit,(high-low)*unit);
    ctx.lineWidth=1;ctx.strokeStyle="#becdba";ctx.beginPath();
    for (let i=1;i<=2;i++) {
      ctx.moveTo(x(-w+2*w*i/3),y(low));ctx.lineTo(x(-w+2*w*i/3),y(high));
      ctx.moveTo(x(-w),y(low+(high-low)*i/3));ctx.lineTo(x(w),y(low+(high-low)*i/3));
    }
    ctx.stroke();
    const cx=x(12*t.xFeet),cy=y(12*t.zFeet);
    ctx.beginPath();ctx.arc(cx,cy,unit*t.radiusInches,0,2*Math.PI);
    ctx.fillStyle="#a95730";ctx.fill();ctx.strokeStyle="#744323";ctx.lineWidth=2;ctx.stroke();
    ctx.fillStyle="#365542";ctx.font="500 17px system-ui,sans-serif";
    ctx.fillText("Strike zone",x(-w),y(low)+26);
    ctx.fillText("Tracked ball",cx+unit*t.radiusInches+9,cy+6);
    get("zone-caption").textContent =
      "Catcher’s view at the middle of the plate. Statcast places the ball’s nearest edge about " +
      t.clearanceInches.toFixed(1) + " inches beyond the side of the zone.";
    get("pitch-zone").hidden=false;
  }
  function reveal() {
    if (!get("ruling").hidden) { closeRuling(); return; }
    get("actual-title").textContent = "Pittsburgh kept its last challenge.";
    get("actual-pitch").textContent = "Gonzales began to signal, then tried to pull back. Umpire Roberto Ortiz proceeded with the challenge. The pitch missed outside by 1.3 inches. ABS changed strike three to ball one. Four pitches later Gonzales flied out.";
    drawZone(source.tracking);
    const path = get("later-path"), bars = get("later-bars");
    bars.replaceChildren();
    if (source.laterCounts?.length) {
      const max = Math.max(1, ...source.laterCounts.map(item => item.count));
      for (const item of source.laterCounts) {
        const row = make("div"), track = make("i"), fill = make("b");
        track.setAttribute("aria-hidden","true");
        fill.style.width = (100 * item.count / max) + "%";
        track.append(fill);
        row.append(make("span",item.label), track, make("strong",fmt.format(item.count))); bars.append(row);
      }
      path.hidden = false;
    } else { path.hidden = true; }
    get("actual-later").textContent = source.laterReplay || "Pittsburgh made no further challenge in regulation. The played sequence followed the overturn. What would have happened had the original strikeout stood remains unknown.";
    const links = get("ruling-links");
    link(links, "MLB’s account of Gonzales’s at-bat", "https://www.mlb.com/news/nick-gonzales-tries-to-take-back-abs-challenge-but-wins-anyway");
    link(links, "Official MLB game feed", "https://statsapi.mlb.com/api/v1.1/game/824695/feed/live");
    if (source.caseEvidence) link(links, "Reconstructed pitch and later plays", source.caseEvidence);
    get("ruling").hidden = false;
    get("reveal").setAttribute("aria-expanded","true");
    get("reveal").querySelector("span").textContent = "−";
    get("actual-title").focus({preventScroll:true});get("ruling").scrollIntoView({block:"start"});
  }
  function choose(button) {
    closeRuling();
    for (const b of choiceButtons) b.setAttribute("aria-pressed", String(b === button));
    const pass = button.dataset.call === "pass";
    get("decision-heading").textContent = pass ? "You let the strike stand." : "You challenge the strike.";
    get("decision-explanation").textContent = pass ?
      "You take the strikeout. Pittsburgh can use its last challenge later." :
      "If the call changes to a ball, you keep batting and Pittsburgh keeps its last challenge.";
    populateEstimate("prob-current", "current-details", source.estimates?.current, false);
    populateEstimate("prob-later", "later-details", source.estimates?.later, true);
    get("how-estimated").open = false;
    get("how-counted").open = false;
    get("estimates").hidden = false;
    get("decision-heading").focus({preventScroll:true});
    get("estimates").scrollIntoView({block:"start"});
  }
  choiceButtons.forEach(button => button.addEventListener("click", () => choose(button)));
  get("reveal").addEventListener("click", reveal);
  get("change-choice").addEventListener("click", event => {
    event.preventDefault();
    const button = choiceButtons.find(b => b.getAttribute("aria-pressed") === "true") || choiceButtons[0];
    button.focus({preventScroll:true});
    button.scrollIntoView({block:"center"});
  });
  renderBreakdown(source.waitBreakdown);
  backtest();
  waitingEvidence(window.AbsWaitingEvidence);
  const menu = get("abs-menu");
  menu.addEventListener("click", e => {if(e.target.closest("a")) menu.open = false;});
  document.addEventListener("keydown", e => {if(e.key === "Escape" && menu.open) {menu.open=false;menu.querySelector("summary").focus();}});
  document.addEventListener("click", e => { if(!menu.contains(e.target)) menu.open = false; });
})();
