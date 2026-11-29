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
    document.getElementById("pair-choice").addEventListener("change", event => {
      const row = lookup.get(event.target.value);
      if (!row) return;
      const days = Math.round(row.day_30.pace_days);
      const label = event.target.closest("label").querySelector("b").textContent;
      document.getElementById("pair-estimate").textContent = label + " would need about " + days + " more days (" +
        money.format(row.day_30.balance) + " ÷ " + money.format(row.day_30.mean_daily) + " per day). That puts payoff around day " +
        (pair.selection.landmark_day + days) + ".";
      document.getElementById("pair-verdict").textContent = "You picked " + label + ". " +
        (row.outcome.payoff_day <= pair.selection.horizon_day ? "It finished before the deadline. " : "") +
        "The construction firm still owed " + money.format(pair.cases[1].outcome.day_60_balance) + " on day " + pair.selection.horizon_day +
        " and finished paying on day " + pair.cases[1].outcome.payoff_day + ".";
    });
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
    function renderPayoff(id, chosen) {
      const choice = forecasts[id];
      if (!choice) return;
      const expected = Math.round(study.testN * choice.probability);
      const percentage = (100 * choice.probability).toFixed(1) + "%";
      const chartRow = document.getElementById("selected-forecast-bar");
      chartRow.querySelector("span").textContent = choice.name;
      chartRow.querySelector("i").style.setProperty("--bar", percentage);
      chartRow.querySelector("b").textContent = count.format(expected) + " (" + percentage + ")";
      if (!chosen) return;
      document.getElementById("payoff-estimate").textContent =
        choice.name + " projects about " + count.format(expected) + " full payoffs across " + count.format(study.testN) + " histories.";
      const excess = expected - day60.observedPaid;
      const paceExpected = Math.round(study.testN * forecasts.pace.probability);
      const pastExpected = Math.round(study.testN * forecasts.benchmark.probability);
      const paceGap = paceExpected - day60.observedPaid;
      document.getElementById("pace-gap").textContent = paceGap === 0
        ? "Payment pace forecast exactly as many payoffs as occurred."
        : "Payment pace forecast " + count.format(Math.abs(paceGap)) +
          (paceGap > 0 ? " more" : " fewer") + " payoffs than occurred.";
      const plan = id === "pace" ? "" : "Your plan was " + count.format(Math.abs(excess)) +
        (excess >= 0 ? " above" : " below") + " the observed total. ";
      document.getElementById("payoff-verdict").textContent = plan +
        "Payment pace gave the most accurate individual probabilities in this test. It predicted " + count.format(paceExpected) +
        " full payoffs across the portfolio. The past rate came within " +
        count.format(Math.abs(pastExpected - day60.observedPaid)) + " of the total while giving every business the same chance.";
    }
    document.getElementById("forecast-choice").addEventListener("change", event => renderPayoff(event.target.value, true));
    renderPayoff("pace",false);
  }

  if (pilot) {
    document.getElementById("pilot-choice").addEventListener("change", event => {
      const risk = event.target.value === "risk";
      const selected = pilot.rules[risk ? "risk_first" : "modeled_change_first"];
      const title = risk ? "most likely to leave" : "most likely to benefit";
      document.getElementById("pilot-verdict").textContent =
        "You chose " + title + ". Its " + count.format(pilot.capacity) + " customers show an average modeled improvement of " +
        selected.mean_modeled_difference_pp.toFixed(2) + " percentage points. Switching rules would replace every customer.";
    });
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
