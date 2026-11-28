(() => {
  const scenarios = JSON.parse(document.getElementById("model-data").textContent);
  const $ = (id) => document.getElementById(id);
  const pct = (p) => Math.round(100 * p) + "%";
  const buttons = [...document.querySelectorAll("[data-call]")];
  let action;

  function render() {
    const seconds = Number($("clock").value);
    const timeouts = Number($("tos").value);
    const s = scenarios.find((row) => row.seconds === seconds && row.timeouts === timeouts && row.action === action);
    const actualClock = seconds === 129 && timeouts === 3;
    $("profile").textContent = (actualClock ? "Clock and timeouts from the game" : "Your clock and timeouts") + " · " +
      (action === "go" ? "Touchdown attempt" : "Field-goal attempt");
    $("minute").textContent = $("minute-bar").style.width = pct(s.minute);
    $("any").textContent = $("any-bar").style.width = pct(s.any);
    $("benchmark").textContent = "Using only the clock and Green Bay’s timeouts gives a " + pct(s.clock_minute) + " chance of another drive with a minute left.";
    $("local").textContent = "We found " + s.local_training_n + " such calls in earlier games. On " + s.local_minute_events +
      ", the offense got another drive with a minute left. The teams trailed by one to eight inside the opponent’s 20. Their clocks were within a minute of yours and their timeouts within one.";
    $("context").textContent = (action === "go" ? "A score on this attempt can help Green Bay without another possession. " : "") +
      "Coaches picked their plays. Teams that kicked may have faced different opponents than teams that went for it. Tampa Bay keeps three timeouts here.";
    $("finish").hidden = true;
    $("reveal").setAttribute("aria-expanded", "false");
    $("reveal").textContent = "Reveal the actual game";
    // The historical result belongs only to the real clock/timeout setting.
    $("reveal").hidden = !actualClock;
  }
  buttons.forEach((button) => button.addEventListener("click", () => {
    action = button.dataset.call;
    buttons.forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
    $("forecast").hidden = false;
    render();
  }));
  $("clock").addEventListener("change", render);
  $("tos").addEventListener("change", render);
  $("reveal").addEventListener("click", () => {
    const show = $("finish").hidden;
    $("finish").hidden = !show;
    $("reveal").setAttribute("aria-expanded", String(show));
    $("reveal").textContent = show ? "Hide the actual game" : "Reveal the actual game";
  });
  const menu = $("menu");
  menu.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => { menu.open = false; }));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && menu.open) { menu.open = false; menu.querySelector("summary").focus(); } });
})();
