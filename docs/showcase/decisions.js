/* Each decision uses its saved synthetic study. Choosing a strategy never changes the held-out outcome. */
(() => {
  "use strict";

  const study = window.MSBF_FORECAST?.externalValidation;
  const day60 = study?.byDay.find(row => row.day === 60);
  const pilot = window.SurvivalRetentionLab?.onboarding;
  const count = new Intl.NumberFormat("en-US");
  const money = new Intl.NumberFormat("en-US", {style:"currency",currency:"USD"});
  const pair = window.MSBFTwoMerchants;
  if (pair?.cases?.length === 2) {
    const options = document.querySelectorAll("#pair-choice .pair-option");
    const lookup = new Map(pair.cases.map(row => [row.merchant,row]));
    const largest = Math.max(...pair.cases.map(row => row.day_30.mean_daily));
    for (const option of options) {
      const row = lookup.get(option.querySelector("input").value);
      if (!row) continue;
      option.querySelector(".pair-daily strong").textContent = money.format(row.day_30.mean_daily);
      option.querySelector(".pace-track i").style.width = (100 * row.day_30.mean_daily / largest) + "%";
    }
    const pairEstimate = document.getElementById("pair-estimate");
    const pairVerdict = document.getElementById("pair-verdict");
    const initialPair = {estimate: pairEstimate.textContent, verdict: pairVerdict.textContent};
    function renderPair() {
      const selected = document.querySelector('input[name="pair"]:checked');
      const row = lookup.get(selected?.value);
      if (!row) {
        pairEstimate.textContent = initialPair.estimate;
        pairVerdict.textContent = initialPair.verdict;
        return;
      }
      const days = Math.round(row.day_30.pace_days);
      const label = selected.closest("label").querySelector("b").textContent;
      pairEstimate.textContent = label + " would need about " + days + " more days (" +
        money.format(row.day_30.balance) + " ÷ " + money.format(row.day_30.mean_daily) + " per day). That puts payoff around day " +
        (pair.selection.landmark_day + days) + ".";
      pairVerdict.textContent = "You picked " + label + ". " +
        (row.outcome.payoff_day <= pair.selection.horizon_day ? "It finished before the deadline. " : "") +
        "The construction firm still owed " + money.format(pair.cases[1].outcome.day_60_balance) + " on day " + pair.selection.horizon_day +
        " and finished paying on day " + pair.cases[1].outcome.payoff_day + ".";
    }
    document.getElementById("pair-choice").addEventListener("change", renderPair);
    renderPair();
    const bucket = pair.portfolio?.predicted_full_probability;
    if (bucket) {
      document.getElementById("pace-certainty").textContent = "The payment-pace model assigned a 100% chance of payoff to " +
        count.format(bucket.paths) + " histories. In the simulation, " + count.format(bucket.still_open_at_60) +
        " of them still had a balance on day 60. A forecast can sound more certain than the evidence warrants.";
    }
  }

  if (day60) {
    const forecasts = {
      benchmark: { name: "Past payoff rate", probability: day60.historicalPredicted },
      pace: { name: "Payment pace", probability: day60.calibratedPredicted },
      expanded: { name: "Pace and changes in sales", probability: day60.modelPredicted }
    };
    const payoffEstimate = document.getElementById("payoff-estimate");
    const paceGapText = document.getElementById("pace-gap");
    const payoffVerdict = document.getElementById("payoff-verdict");
    const initialPayoff = {estimate: payoffEstimate.textContent, gap: paceGapText.textContent, verdict: payoffVerdict.textContent};
    function renderPayoff() {
      const id = document.querySelector('input[name="payoff"]:checked')?.value;
      const chosen = Object.prototype.hasOwnProperty.call(forecasts, id);
      const choice = chosen ? forecasts[id] : forecasts.pace;
      const expected = Math.round(study.testN * choice.probability);
      const percentage = (100 * choice.probability).toFixed(1) + "%";
      const chartRow = document.getElementById("selected-forecast-bar");
      chartRow.querySelector("span").textContent = choice.name;
      chartRow.querySelector("i").style.setProperty("--bar", percentage);
      chartRow.querySelector("b").textContent = count.format(expected) + " (" + percentage + ")";
      if (!chosen) {
        payoffEstimate.textContent = initialPayoff.estimate;
        paceGapText.textContent = initialPayoff.gap;
        payoffVerdict.textContent = initialPayoff.verdict;
        return;
      }
      payoffEstimate.textContent =
        choice.name + " projects about " + count.format(expected) + " full payoffs across " + count.format(study.testN) + " histories.";
      const excess = expected - day60.observedPaid;
      const paceExpected = Math.round(study.testN * forecasts.pace.probability);
      const pastExpected = Math.round(study.testN * forecasts.benchmark.probability);
      const paceGap = paceExpected - day60.observedPaid;
      paceGapText.textContent = paceGap === 0
        ? "Payment pace forecast exactly as many payoffs as occurred."
        : "Payment pace forecast " + count.format(Math.abs(paceGap)) +
          (paceGap > 0 ? " more" : " fewer") + " payoffs than occurred.";
      const plan = id === "pace" ? "" : "Your plan was " + count.format(Math.abs(excess)) +
        (excess >= 0 ? " above" : " below") + " the observed total. ";
      payoffVerdict.textContent = plan +
        "Payment pace gave the most accurate individual probabilities in this test. It predicted " + count.format(paceExpected) +
        " full payoffs across the portfolio. The past rate came within " +
        count.format(Math.abs(pastExpected - day60.observedPaid)) + " of the total while giving every business the same chance.";
    }
    document.getElementById("forecast-choice").addEventListener("change", renderPayoff);
    renderPayoff();
  }

  if (pilot) {
    const pilotVerdict = document.getElementById("pilot-verdict");
    const initialPilot = pilotVerdict.textContent;
    function renderPilot() {
      const value = document.querySelector('input[name="retention"]:checked')?.value;
      if (value !== "risk" && value !== "improvement") {
        pilotVerdict.textContent = initialPilot;
        return;
      }
      const risk = value === "risk";
      const selected = pilot.rules[risk ? "risk_first" : "modeled_change_first"];
      const title = risk ? "most likely to leave" : "most likely to benefit";
      pilotVerdict.textContent =
        "You chose " + title + ". Its " + count.format(pilot.capacity) + " customers show an average modeled improvement of " +
        selected.mean_modeled_difference_pp.toFixed(2) + " percentage points in its own selected list, from the same 1,875 eligible customers. The July full-fit projection is not an observed treatment response. Switching rules would replace every customer.";
    }
    document.getElementById("pilot-choice").addEventListener("change", renderPilot);
    renderPilot();
  }

  // Deep links and back/forward should reveal evidence even when its collection started collapsed.
  function openSection(fragment) {
    const id = fragment.replace(/^#/, "");
    const target = document.getElementById(id);
    if (!target) return;
    let drawer = target.closest("details");
    while (drawer) {
      drawer.open = true;
      drawer = drawer.parentElement.closest("details");
    }
  }
  function showFragment() { openSection(location.hash); }
  document.addEventListener("click", event => {
    const link = event.target.closest("a[href^='#']");
    if (!link) return;
    openSection(link.hash);
  });
  window.addEventListener("hashchange", showFragment);
  showFragment();
})();
