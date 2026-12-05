"""Build the offline field-study pages from measured, human-reviewed exhibits."""
import argparse
from bisect import bisect_right
from html import escape
import json
from math import ceil, floor, isfinite, log10
from pathlib import Path
from portfolio_shell import apply_shell
from urllib.parse import urlsplit

if __package__:
    from .field_study_copy import PAGES
else:
    from field_study_copy import PAGES


ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "docs/showcase"
STUDIES = {"politics": "Politics", "sports": "American football", "baseball": "Baseball",
           "television": "Television", "dexter": "Television"}
COLORS = ("#136961", "#ad563d", "#47578f", "#98551f", "#6b5887")
DASHES = ("", 'stroke-dasharray="8 5"', 'stroke-dasharray="2 4"', 'stroke-dasharray="13 4 2 4"', 'stroke-dasharray="5 3"')


def html(value):
    return escape(str(value), quote=True)


def number(value):
    return f"{value:,.4f}".rstrip("0").rstrip(".")


def checked_url(value):
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError(f"Expected a public HTTPS source URL: {value!r}")
    return html(value)


def study_series(chart):
    result = []
    if not 1 <= len(chart["series"]) <= len(COLORS):
        raise ValueError(f"Expected one through {len(COLORS)} chart series.")
    for original in chart["series"]:
        points = [(float(t), float(s)) for t, s in original["points"]]
        if not points or not all(isfinite(t) and isfinite(s) and t >= 0 and 0 <= s <= 1 for t, s in points):
            raise ValueError("Expected finite, nonnegative times and survival probabilities.")
        if points[0][0] > 0:
            points.insert(0, (0.0, 1.0))
        if points[0] != (0.0, 1.0) or points[-1][0] == 0:
            raise ValueError("The chart must start event-free at elapsed time zero and include follow-up.")
        if any(t <= prev_t or s > prev_s + 1e-12 for (prev_t, prev_s), (t, s) in zip(points, points[1:])):
            raise ValueError("Supply distinct increasing times with a nonincreasing step estimate.")
        result.append({"name": str(original["name"]), "points": points})
    return result


def survival_at(series, t):
    pts = series["points"]
    if t > pts[-1][0]:
        return None
    i = bisect_right([p[0] for p in pts], t) - 1
    return pts[i][1]


def pct(value):
    return "Outside follow-up" if value is None else f"{value:.1%}"


def svg_paths(series, xmax):
    def pos(t, s):
        return f"{1000 * t / xmax:.5f}", f"{220 * (1 - s):.5f}"

    paths = [f'<path d="M0 {y} H1000" stroke="#d6e1dc" stroke-dasharray="3 5" vector-effect="non-scaling-stroke"/>' for y in (0,55,110,165,220)]
    for i, row in enumerate(series):
        commands = ["M0 0"]
        for t, s in row["points"][1:]:
            x, y = pos(t, s)
            commands.append(f"H{x} V{y}")
        paths.append(f'<path d="{" ".join(commands)}" stroke="{COLORS[i]}" stroke-width="2.5" {DASHES[i]} vector-effect="non-scaling-stroke" fill="none"/>')
    return "".join(paths)


def case_timeline(case):
    items = case.get("timeline", [])
    if not items:
        return ""
    return '<ol class="fs-timeline">' + "".join(
        f'<li><strong>{html(item["label"])}</strong><span>{html(item["detail"])}</span></li>' for item in items) + "</ol>"


def render(slug, exhibit, horizon, unit=None, reader_title=None):
    if slug not in STUDIES:
        raise ValueError(f"Unknown field-study slug: {slug}")
    category = STUDIES[slug]
    copy = PAGES[slug]
    source_kind = {"dexter": "Scripted character outcomes", "television": "Broadcast dates"}.get(slug, "Observed data")
    title, question = html(exhibit["title"]), html(copy["question"])
    headline = html(reader_title) if reader_title else title if title.endswith("?") else html(exhibit["question"])
    chart = dict(exhibit["chart"])
    if slug == "dexter":
        chart.update(title="How many of the original six still had no confirmed death?", y_label="Share without a confirmed death")
    series = study_series(chart)
    xmax = max(row["points"][-1][0] for row in series)
    divisor = float(chart.get("input_units_per_chart_unit", 1))
    if not isfinite(divisor) or divisor <= 0:
        raise ValueError("The conversion from chart time to input time must be finite and positive.")
    horizon = float(horizon)/divisor
    unit = str(chart.get("unit") or unit or exhibit["unit"])
    if not isfinite(horizon) or horizon < 0 or horizon > xmax:
        raise ValueError("Invalid decision horizon.")
    clock = unit == "game-clock minutes"
    def display(t):
        if not clock:
            return number(t)
        minutes, seconds = divmod(round(60*t),60)
        return f"{minutes}:{seconds:02}"
    elapsed = f"{display(horizon)} elapsed" if clock else f"{display(horizon)} {html(unit)}"
    axis_unit = f'{html(chart["x_label"])} (M:SS)' if clock else html(chart["x_label"])
    # Offer actual observation times, including censor-only times when supplied by source,
    # rather than reinterpreting calendar or game time as equal-width bins.
    times = sorted({0.0, horizon, xmax, *(t for row in series for t, _ in row["points"])})
    current = times.index(horizon)
    # Use readable tick intervals; keep the exact follow-up endpoint and avoid crowding it.
    rough_step = xmax / 5
    magnitude = 10 ** floor(log10(rough_step))
    tick_step = min((magnitude * n for n in (1, 2, 5, 10)), key=lambda n: abs(n - rough_step))
    ticks = [i * tick_step for i in range(ceil(xmax / tick_step)) if xmax - i * tick_step >= tick_step * .55] + [xmax]
    observed_ticks = sorted({0, horizon, xmax, *(times[round((len(times)-1)*i/4)] for i in (1,2,3))})
    axis = "".join(f'<span style="left:{100*t/xmax:.5f}%">{display(t)}</span>' for t in ticks)
    legend = "".join(f'<li><i class="fs-line fs-line-{i}" aria-hidden="true"></i>{html(row["name"])}</li>' for i, row in enumerate(series))
    headers = "".join(f'<th scope="col">{html(row["name"])}</th>' for row in series)
    body = "".join(
        f'<tr><th scope="row">{display(t)}</th>' + "".join(f"<td>{pct(survival_at(row,t))}</td>" for row in series) + "</tr>"
        for t in observed_ticks)
    readouts = "".join(f'<div><dt>{html(row["name"])}</dt><dd class="fs-estimate">{pct(survival_at(row,horizon))}</dd></div>' for row in series)
    metrics = "".join(f'<div><dt>{html(label)}</dt><dd>{html(value)}</dd><dd class="fs-metric-detail">{html(detail)}</dd></div>' for label, value, detail in copy["metrics"])
    definitions = "".join(
        f'<div><dt>{title}</dt><dd>{html(copy[key])}</dd></div>'
        for key, title in (("entry","When the clock starts"),("event","What stops the clock"),("censor","If the record ends first")))
    limitations = "".join(f"<li>{html(x)}</li>" for x in copy["limits"])
    sources = "".join(f'<li><a href="{checked_url(s["url"])}">{html(s["label"])}</a></li>' for s in exhibit["sources"])
    src = f"../../labs/{slug}"
    # Escaping HTML-sensitive characters prevents a source or series label closing the script element.
    data = json.dumps({"series":series, "times":times, "max":xmax, "unit":unit, "clock":clock}, ensure_ascii=True, separators=(",",":"), allow_nan=False)
    data = data.replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    case = exhibit["case"]
    # Lead with the bounded observation window if both the as-of and hindsight curves support the horizon.
    primary = min((row for row in series if row["points"][-1][0] >= horizon), key=lambda row: row["points"][-1][0])
    measured = survival_at(primary, horizon)
    companion = {"sports": ("baseball", "See the World Series scoring clock"), "baseball": ("sports", "See the Thanksgiving football clock")}.get(slug)
    related = f'<p class="fs-related"><a href="{companion[0]}.html">{companion[1]}</a></p>' if companion else ''
    warning = '<p class="fs-prose"><strong>Spoiler warning.</strong> Opening the answer reveals character names and deaths. <a href="#method">Skip the spoilers</a></p>' if slug == "dexter" else ''
    timeline = case_timeline(case)
    if slug != "dexter" and timeline:
        timeline = f'<details><summary>See the dated entries</summary>{timeline}</details>'
    reveal_title = f'<h3>{html(case["title"])}</h3>' if slug == "dexter" else ""
    case_content = (f'<h2>{html(copy["case_title"])}</h2><p class="fs-prose">{html(copy["before"])}</p>{warning}'
                    f'<details class="fs-spoiler"><summary>{html(copy["reveal"])}</summary>'
                    f'{reveal_title}<p class="fs-prose">{html(copy["after"])}</p>{timeline}</details>')
    source_note = ('<p class="fs-source-note">The study CSV uses anonymous character IDs. '
                   'The source references discuss plot outcomes.</p>' if slug == "dexter" else "")
    source_list = f'<ul class="fs-sources">{sources}</ul>'
    if slug in ("dexter", "television"):
        source_list = f'<details class="fs-details"><summary>Read the sources, including outcomes</summary>{source_list}</details>'
    reading = html(copy["reading"])
    full_open, full_close = "", ""
    if slug == "television":
        # A visible later endpoint (even an axis tick) would give away the answer.
        # Keep the September-only plot available without JavaScript and make the later chart opt-in.
        historical = next(row for row in series if "September" in row["name"])
        historical_max = historical["points"][-1][0]
        historical_axis = "".join(f'<span style="left:{100*t/historical_max:.5f}%">{display(t)}</span>'
                                  for t in (0, 50, 100, 150, historical_max))
        historical_figure = f'''<figure class="fs-figure fs-only-historical"><p class="fs-axis-title">Share still waiting in the September 2023 record</p>
<div class="fs-plot-row"><div class="fs-y" aria-hidden="true"><span>100%</span><span>75%</span><span>50%</span><span>25%</span><span>0%</span></div>
<div class="fs-graph"><svg role="img" aria-label="September record. At day 133, two of the 19 waits still lacked a premiere." preserveAspectRatio="none" viewBox="0 0 1000 220">{svg_paths([historical], historical_max)}</svg></div></div>
<div class="fs-x" aria-hidden="true">{historical_axis}</div><figcaption>{axis_unit}</figcaption>
<p>At day 133, two of 19 waits still lacked a premiere. Season 20 was still waiting at day 135.</p></figure>'''
        full_open = '<details class="fs-details" id="fs-hindsight"><summary>Reveal the later chart and compare the two records</summary>'
        full_close = "</details>" + historical_figure
    command = (f"./Run-Showcase.ps1 -Lab YourQuestion `\n  -Config ./labs/{slug}/question.json `\n"
               f"  -Data ./labs/{slug}/cohort.csv `\n  -OutputDirectory ./runs/{slug}-curve")
    reveal_style = "<style>#fs-hindsight[open] ~ .fs-only-historical{display:none}</style>" if slug == "television" else ""
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Survival Strategy Framework</title><meta name="description" content="{question}">
<link rel="stylesheet" href="showcase.css"><link rel="stylesheet" href="field-studies.css">{reveal_style}</head>
<body class="field-study fs-{slug}" id="top">
<a class="skip" href="#study">Skip to the study</a>
<header class="portfolio-bar"><div class="portfolio-row">
<span class="portfolio-identity"><a class="portfolio-brand" href="https://andrew-goad.github.io/"><span class="portfolio-monogram" aria-hidden="true">AG</span>Andrew R. Goad</a><a class="portfolio-project" href="index.html">Survival Strategy Framework</a></span>
<details class="portfolio-contents" id="fs-menu"><summary>Contents</summary><nav aria-label="Study contents">
<a href="#study">Study question</a><a href="#curve">Explore the chart</a><a href="#case">Worked case</a><a href="#method">Study design</a>
<a href="#run">Run the study</a><a href="examples.html">More examples</a><a href="index.html#opening">Framework overview</a>
</nav></details></div></header>
<main id="study"><section class="fs-hero"><div class="wrap"><a class="fs-back" href="examples.html">More examples</a>
<div class="fs-opening"><div><p class="eyebrow">{category} · {source_kind}</p><h1>{headline}</h1>
<p class="fs-lede">{html(copy["intro"])}</p>
<div class="actions"><a class="button primary" href="#case">Try the case</a><a class="button secondary" href="index.html?study={slug}#apply">Open in the workbench</a></div></div>
<div class="fs-horizon"><p>At {elapsed}</p><strong>{pct(measured)}</strong><span>{html(chart["y_label"])}</span>
<div class="fs-level" aria-hidden="true"><i style="width:{100*measured:.5f}%"></i></div><small>{html(primary["name"])}</small></div></div>
</div></section>
<div class="fs-reference"><div class="wrap"><dl class="fs-metrics">{metrics}</dl></div></div>
<section class="fs-section" id="curve"><div class="wrap"><p class="eyebrow">Read the chart</p><h2>{html(chart["title"])}</h2>
<p class="fs-prose">{reading}</p>
{full_open}<figure class="fs-figure"><p class="fs-axis-title">{html(chart["y_label"])}</p>
<div class="fs-plot-row"><div class="fs-y" aria-hidden="true"><span>100%</span><span>75%</span><span>50%</span><span>25%</span><span>0%</span></div>
<div class="fs-graph"><svg role="img" aria-labelledby="fs-svg-title fs-svg-desc" preserveAspectRatio="none" viewBox="0 0 1000 220"><title id="fs-svg-title">{html(chart["title"])}</title>
<desc id="fs-svg-desc">{html(chart["y_label"])} by {html(chart["x_label"])}. Use the time slider or read the percentages in the table below.</desc>
{svg_paths(series,xmax)}<line id="fs-marker" x1="{1000*horizon/xmax:.6f}" x2="{1000*horizon/xmax:.6f}" y1="0" y2="220" stroke="#778b90" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/></svg></div></div>
<div class="fs-x" aria-hidden="true">{axis}</div><figcaption>{axis_unit}</figcaption><ul class="fs-legend">{legend}</ul>
</figure>
<div class="fs-explorer"><div><p id="fs-static">Estimates at {elapsed}</p><div id="fs-slider" hidden><label for="fs-time">Choose a time <output for="fs-time" id="fs-selected">{display(horizon)}</output></label>
<input id="fs-time" type="range" min="0" max="{len(times)-1}" step="1" value="{current}" aria-valuetext="{elapsed}">
<small>Move between marked times. {'The clock shows minutes and seconds.' if clock else 'Values are in '+html(unit)+'.'}</small></div></div>
<dl class="fs-readouts" aria-live="polite" aria-atomic="true">{readouts}</dl></div>
<details class="fs-details"><summary>See the numbers in a table</summary>
<div class="fs-scroll" role="region" aria-label="Survival estimates by time" tabindex="0"><table>
<caption>{html(chart["y_label"])} at selected elapsed times.</caption><thead><tr><th scope="col">{axis_unit}</th>{headers}</tr></thead><tbody>{body}</tbody></table></div></details>{full_close}
</div></section>
<section class="fs-section fs-case" id="case"><div class="wrap"><p class="eyebrow">Try the case</p>{case_content}</div></section>
<section class="fs-section" id="method"><div class="wrap"><p class="eyebrow">How to measure the wait</p><h2>Where does the clock start and stop?</h2>
<dl class="fs-defs">{definitions}</dl><p class="fs-cutoff"><strong>Observation cutoff</strong> · {html(copy["cutoff"])}</p>
<h3>What to keep in mind</h3><ul class="fs-limits">{limitations}</ul></div></section>
<section class="fs-section fs-run" id="run"><div class="wrap"><p class="eyebrow">Run it yourself</p><h2>Rebuild this chart.</h2>
<p class="fs-prose">Download the kit and open PowerShell in its extracted folder. This command reads the study CSV, applies the question’s timing rules and saves a Kaplan–Meier estimate. Pick a new output folder for each run.</p>
<pre><code>{html(command)}</code></pre>
<p class="fs-download"><a href="{src}/cohort.csv" download>Study data (CSV)</a> · <a href="{src}/question.json" download>Timing rules (JSON)</a> · <a href="{src}/README.md">Data and methods</a> · <a href="input-guide.html">CSV field guide</a></p>
<h3>Sources</h3>{source_note}{source_list}{related}
</div></section></main><footer><div class="wrap footer-inner"><span>Andrew R. Goad · Survival Strategy Framework</span><a href="examples.html">More examples</a></div></footer>
<script type="application/json" id="fs-chart-data">{data}</script>
<script>{SCRIPT}</script>
</body></html>
'''


SCRIPT = r'''(() => {
  "use strict";
  const menu = document.getElementById("fs-menu");
  menu.addEventListener("click", e => { if (e.target.closest("nav a")) menu.open = false; });
  document.addEventListener("click", e => { if (!menu.contains(e.target)) menu.open = false; });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && menu.open) { menu.open = false; menu.querySelector("summary").focus(); }
  });
  const data = JSON.parse(document.getElementById("fs-chart-data").textContent);
  const time = document.getElementById("fs-time");
  const marker = document.getElementById("fs-marker");
  const estimates = document.querySelectorAll(".fs-estimate");
  const units = data.unit;
  function update() {
    const t = data.times[Number(time.value)];
    const seconds = Math.round(60*t);
    const displayed = data.clock ? Math.floor(seconds/60)+":"+String(seconds%60).padStart(2,"0") : t.toLocaleString("en-US", {maximumFractionDigits:4});
    time.setAttribute("aria-valuetext", data.clock ? Math.floor(seconds/60)+" minutes "+seconds%60+" seconds" : displayed+" "+units);
    document.getElementById("fs-selected").value = displayed;
    marker.setAttribute("x1", 1000*t/data.max); marker.setAttribute("x2", 1000*t/data.max);
    data.series.forEach((s,i) => {
      const points = s.points;
      let lo=0, hi=points.length-1;
      while (lo<hi) { const mid=Math.ceil((lo+hi)/2); if (points[mid][0]<=t) lo=mid; else hi=mid-1; }
      estimates[i].textContent = t > points[points.length-1][0] ? "Outside follow-up" : (100*points[lo][1]).toFixed(1)+"%";
    });
  }
  time.addEventListener("input", update);
  update();
  document.getElementById("fs-static").hidden = true;
  document.getElementById("fs-slider").hidden = false;
})();'''


def build(slug):
    lab = ROOT / "labs" / slug
    exhibit = json.loads((lab / "exhibit.json").read_text(encoding="utf-8"))
    contract = json.loads((lab / "question.json").read_text(encoding="utf-8"))
    output = DEST / f"{slug}.html"
    output.write_text(apply_shell(render(slug, exhibit, contract["horizon"], contract["unit"], reader_title=PAGES[slug]["question"]), f"docs/showcase/{slug}.html"), encoding="utf-8")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studies", nargs="*", metavar="STUDY", help="study slug; defaults to all available field exhibits")
    args = parser.parse_args()
    available = [slug for slug in STUDIES if (ROOT / "labs" / slug / "exhibit.json").is_file()]
    for slug in args.studies or available:
        if slug not in STUDIES:
            parser.error(f"Unknown study {slug!r}.")
        print(build(slug))
