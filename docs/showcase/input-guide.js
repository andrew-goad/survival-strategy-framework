(() => {
  "use strict";
  const menu = document.getElementById("ig-menu");
  menu.addEventListener("click", event => {
    if (event.target.closest("nav a")) menu.open = false;
  });
  document.addEventListener("click", event => { if (!menu.contains(event.target)) menu.open = false; });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.open) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });

  // Each example describes only information observable by the common study cutoff.
  const cases = {
    T01: {start: "Mar 1", stop: "Mar 11", kind: "First resolution", days: 10, event: 1,
      reason: "T01 opened March 1 and reached its first resolution March 11.",
      reading: "Enter 10 days and a 1 because the log shows the ticket closed."},
    T02: {start: "Mar 17", stop: "Mar 31", kind: "Study cutoff", days: 14, event: 0,
      reason: "T02 opened March 17. The service desk verified it was still open March 31.",
      reading: "Enter 14 days and a 0. The desk saw two weeks of waiting and had yet to see the ticket close."},
    T03: {start: "Mar 10", stop: "Mar 16", kind: "Last known open", days: 6, event: 0,
      reason: "T03 opened March 10. Its last update said “open” on March 16.",
      reading: "Enter 6 days and a 0. March 16 was the last day anyone confirmed this ticket was open."},
    T04: {start: "Mar 21", stop: "Mar 31", kind: "Study cutoff", days: 10, event: 0,
      reason: "T04 opened March 21. It was still open on March 31 and closed on April 2.",
      reading: "Enter 10 days and a 0 in the March study. The April update can be used in a later study."}
  };
  const choice = document.getElementById("ig-ticket");
  function showRecord() {
    const key = choice.value, row = cases[key];
    for (const [id, value] of Object.entries({
      id: key, start: row.start, stop: row.stop, "end-kind": row.kind,
      duration: row.days, event: row.event, reason: row.reason, reading: row.reading
    })) document.getElementById("ig-" + id).textContent = String(value);
  }
  choice.addEventListener("change", showRecord);
  showRecord();
})();
