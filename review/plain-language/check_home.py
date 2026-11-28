"""Exercise the local portfolio as a reader and compare every displayed decision to its source.

Run: python home_reader.py --candidate /path/to/kit --out /path/to/proof --browser /path/to/chromium
"""
import argparse
import bisect
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import struct
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

arg = argparse.ArgumentParser(description=__doc__)
arg.add_argument("--candidate", required=True, type=Path)
arg.add_argument("--out", required=True, type=Path)
arg.add_argument("--browser", required=True)
opts = arg.parse_args()
kit, out = opts.candidate.resolve(), opts.out.resolve()
out.mkdir(parents=True, exist_ok=True)
home = (kit / "docs/showcase/index.html").as_uri()
questions = json.loads((kit / "labs/msbf_forecast/two_merchants/cases.json").read_bytes())
portfolio = json.loads((kit / "labs/msbf_forecast/receipt_25000.json").read_bytes())["holdout"]["60"]
pilots = json.loads((kit / "labs/retention/reference-result.json").read_bytes())["onboarding"]
ticket_folder = kit / "labs/your_question/input-example"
ticket_cfg = json.loads((ticket_folder / "question.json").read_bytes())
checks, shots, geometry = [], {}, {}

def assert_that(statement, test):
    if not test:
        raise AssertionError(statement)
    checks.append(statement)

def rows(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def download(page, sel):
    with page.expect_download() as ev:
        page.locator(sel).click()
    return Path(ev.value.path()).read_bytes()

def snap(page, name, dimensions):
    data = page.screenshot(path=str(out / (name + ".png")), full_page=False, animations="disabled")
    size = struct.unpack(">II", data[16:24])
    assert_that(name + " is a raw viewport capture", size == dimensions)
    shots[name+".png"] = {"sha256":sha(data), "width":size[0], "height":size[1], "scroll_y":page.evaluate("scrollY")}

def show(page, locator):
    # Scroll a reader-visible element to the top for a raw post-choice reading view.
    page.locator(locator).evaluate("e=>e.scrollIntoView({block:'start',behavior:'instant'})")
    page.wait_for_timeout(80)

def click_text(page, selector):
    page.locator(selector).first.click()
    page.wait_for_timeout(80)

def inside(page, selector):
    return page.locator(selector).first.inner_text()

def url_fragment(page, wanted):
    return urlsplit(page.url).fragment == wanted

def natural_width(page):
    return page.evaluate("Math.max(document.documentElement.scrollWidth,document.body.scrollWidth)<=innerWidth+1")

def open_details(page, selector):
    if not page.locator(selector).evaluate("e=>e.open"):
        click_text(page, selector + " > summary")

def select_radio(page, sel):
    element = page.locator(sel)
    element.focus()
    page.keyboard.press("Space")
    assert element.is_checked()

def build_lists():
    curve = rows(kit / "outputs/cox_baseline_cumulative_hazard.csv")
    xs = [float(r["index"]) for r in curve]
    idx = bisect.bisect_left(xs, 12)
    lo,hi = curve[idx-1:idx+1]
    a,b = float(lo["baseline cumulative hazard"]),float(hi["baseline cumulative hazard"])
    h = a+(b-a)*(12-xs[idx-1])/(xs[idx]-xs[idx-1])
    source = [r for r in rows(kit / "outputs/scenario_target_scores.csv") if r["Scenario_Name"] == pilots["scenario"]]
    entries=[]
    for r in source:
        old = math.exp(-h*float(r["Baseline_Partial_Hazard"]))
        new = math.exp(-h*float(r["Scenario_Partial_Hazard"]))
        entries.append((r["customer_id"], old, new-old))
    n=pilots["capacity"]
    high=sorted(entries,key=lambda r:(r[1],r[0]))[:n]
    gain=sorted(entries,key=lambda r:(-r[2],r[0]))[:n]
    return {"eligible":len(source),"capacity":n,"overlap":len({x[0] for x in high}&{x[0] for x in gain}),
            "risk":100*sum(x[2] for x in high)/n,"improvement":100*sum(x[2] for x in gain)/n}

ranked = build_lists()
assert_that("Archive reconstructs 1,875 eligible customers, 250 seats and zero shared names",
            (ranked["eligible"],ranked["capacity"],ranked["overlap"])==(1875,250,0))
models={"benchmark":"training_km","pace":"calibrated_pace","expanded":"pace_trend_variability_cox"}
cohort_n=portfolio["fully_observed_n"]
paid=portfolio["observed_paid"]
expected={k:(math.floor(cohort_n*portfolio["models"][f]["mean_predicted_payoff"]+.5),
             f'{100*portfolio["models"][f]["mean_predicted_payoff"]:.1f}%') for k,f in models.items()}

def run(context, width, height):
    page=None
    errors=[]; failed=[]
    tag="phone" if width<600 else "desktop"
    shape=(width,height)
    def ck(label,passed): assert_that(f"{tag} · {label}",passed)
    def goto(suffix=""):
        nonlocal page
        if page is not None:
            page.close()
        page=context.new_page()
        page.on("pageerror", lambda problem:errors.append(str(problem)))
        page.on("requestfailed",lambda request:failed.append(request.url))
        page.goto(home + suffix,wait_until="load")
        ck(f"no horizontal overflow at {suffix or 'opening'}", natural_width(page))
    goto()
    snap(page,tag+"-01-opening",shape)
    geometry[tag]={"opening":{id:page.locator(id).bounding_box() for id in ["#opening","#day30","#pair-choice"]}}
    start = inside(page,"body")
    ck("opening offers both business choices without either payoff date or balance after day 30",
        all(x not in start for x in ("on day 47","on day 87","$2,077.78")) and
        not page.locator("#pair-outcome").is_visible() and page.locator("#pair-choice input:checked").count()==0)
    for i, merchant in enumerate(questions["cases"]):
        if i:
            goto()
        d,actual = merchant["day_30"],merchant["outcome"]
        radio=f'input[name="pair"][value="{merchant["merchant"]}"]'
        label=page.locator("label").filter(has=page.locator(radio))
        ck("entry uses the archived day-30 balance and mean payment for "+merchant["merchant"],
           all(f"${n:,.2f}" in label.inner_text() for n in (d["balance"],d["mean_daily"])))
        select_radio(page,radio)
        pace=math.floor(d["balance"]/d["mean_daily"]+.5)
        ck("selection shows arithmetic without opening the outcome",str(pace)+" more days" in inside(page,"#pair-estimate")
           and f"day {30+pace}" in inside(page,"#pair-estimate") and not page.locator("#pair-outcome").is_visible())
        open_details(page,"#pair-reveal")
        report=inside(page,"#pair-outcome")
        ck("chosen result reconciles A day 47, B day 87, B balance and continuing day-60 observation",
           all(t in report for t in ("day 47","day 87","$2,077.78","longer than 60 days")) and
           ("Business A" if i==0 else "Business B") in inside(page,"#pair-verdict"))
        for j, row in enumerate(questions["cases"]):
            mark=page.locator(".time-rail").nth(j)
            pp,act=mark.evaluate("e=>['--predicted','--actual'].map(x=>parseFloat(e.style.getPropertyValue(x)))")
            # The marker axis covers days 30–95 (its 90 tick is at 60/65 of its width).
            ck("timeline reads straight-line payment time and actual payoff for "+row["merchant"],
               abs(pp-100*math.floor(row["day_30"]["pace_days"]+.5)/65)<.02 and
               abs(act-100*(row["outcome"]["payoff_day"]-30)/65)<.02)
        if i==0:
            show(page,"#pair-reveal > summary")
            snap(page,tag+"-02-first-reveal",shape)
    click_text(page,'#pair-outcome a[href="#portfolio-check"]')
    ck("follow-through opens portfolio",url_fragment(page,"portfolio-check") and page.locator("#forecast-choice").is_visible())
    ck("portfolio denominator distinguishes histories from merchants",
       "3,157" in inside(page,".portfolio-context") and "2,464" in inside(page,".portfolio-context"))
    for key,(projected,pct) in expected.items():
        radio=f'input[name="payoff"][value="{key}"]'
        if page.locator("#payoff-reveal").evaluate("e=>e.open"):
            click_text(page,"#payoff-reveal > summary")
        select_radio(page,radio)
        ck("pre-reveal planning total for "+key,
           f"{projected:,}" in inside(page,"#payoff-estimate") and f"{cohort_n:,}" in inside(page,"#payoff-estimate")
           and not page.locator("#payoff-outcome").is_visible())
        open_details(page,"#payoff-reveal")
        ck("selected bar matches computed count, percentage and geometric width for "+key,
           inside(page,"#selected-forecast-bar b")==f"{projected:,} ({pct})"
           and page.locator("#selected-forecast-bar i").evaluate("e=>e.style.getPropertyValue('--bar')")==pct)
        ck("observed bar is invariant under "+key,
           inside(page,"#payoff-outcome .result-bars div:nth-child(2) b")==f"{paid:,} ({100*paid/cohort_n:.1f}%)" and
           str(projected-paid) in inside(page,"#payoff-verdict"))
        if key=="pace":
            show(page,"#payoff-reveal > summary")
            snap(page,tag+"-03-portfolio-follow-through",shape)
    ck("overconfident payment-pace predictions match source",all(x in inside(page,"#pace-certainty") for x in ("1,389","39","100%")))
    goto("#pilot")
    for key in ("risk","improvement"):
        if page.locator("#pilot-reveal").evaluate("e=>e.open"):
            click_text(page,"#pilot-reveal > summary")
        select_radio(page,f'input[name="retention"][value="{key}"]')
        ck("list outcome stays hidden before reveal for "+key, not page.locator("#pilot-outcome").is_visible())
        open_details(page,"#pilot-reveal")
        verdict=inside(page,"#pilot-verdict")
        ck("targeting, capacity, average change and overlap for "+key,
           f"{ranked[key]:.2f}" in verdict and "250" in verdict and "Zero names in common" in inside(page,"#pilot-outcome") and
           all("250" in v for v in page.locator(".pilot-sets span").all_inner_texts()) and "1,875" in inside(page,"#pilot"))
    show(page,"#pilot-reveal > summary")
    snap(page,tag+"-04-retention",shape)
    goto()
    click_text(page,'.quick-path a[href="#lesson"]')
    ck("learn link opens the curve lesson",url_fragment(page,"lesson") and page.locator("#lesson-month").is_visible())
    page.locator("#lesson-month").select_option("4")
    ck("month-four lesson reconciles risks, events, censoring and survival",
       [inside(page,s) for s in ("#km-risk","#km-events","#km-censors","#km-remaining","#km-estimate")]==["6","1","1","4","72.9%"])
    goto()
    click_text(page,'.quick-path a[href="#apply"]')
    ck("bring your own data lands inside the visible workbench",url_fragment(page,"apply") and page.locator("#qs-run").is_visible())
    page.locator("#qs-file").set_input_files(str(ticket_folder/"tickets.csv"))
    page.wait_for_function("document.querySelector('#qs-source').innerText.includes('tickets.csv')")
    for key in ("id_col","event_col","duration_col"):
        page.locator("#qs-"+key).select_option(ticket_cfg[key])
    for key in ("question","event","entry","censor","unit","horizon"):
        page.locator("#qs-"+key).fill(str(ticket_cfg[key]))
    click_text(page,"#qs-run")
    ck("ticket CSV example gives 66.7% at day 10",inside(page,".qs-value")=="66.7%")
    open_details(page,"details.qs-replay")
    ck("ticket CSV and settings downloads preserve inputs",download(page,"#qs-data")== (ticket_folder/"tickets.csv").read_bytes() and
       json.loads(download(page,"#qs-config"))==ticket_cfg)
    goto("#treasury")
    first_cut=page.get_by_role("button",name="Stop at 2023")
    first_cut.click()
    ck("historical Treasury choice is in address and panel has no future 537-day exit",
       "asof=2023-12-29" in page.url and "537" not in inside(page,".treasury-side"))
    click_text(page,"#treasury [data-workbench-study]")
    ck("historical Treasury preset retains date and workbench anchor",
       parse_qs(urlsplit(page.url).query)=={"study":["treasury"],"asof":["2023-12-29"]} and url_fragment(page,"apply"))
    page.reload(wait_until="load")
    ck("historical workbench retains earlier sample across reload",
       "2023-12-29" in inside(page,"#qs-source") and "23 subject records" in inside(page,"#qs-source"))
    page.locator("#qs-horizon").fill("20")
    click_text(page,"#qs-run")
    ck("historical Treasury curve reproduces four of 23 at interval 20",inside(page,".qs-value")=="17.4%")
    open_details(page,"details.qs-replay")
    historic=list(csv.DictReader(io.StringIO(download(page,"#qs-data").decode())))
    ck("download contains the open 372-interval spell and no future exit",len(historic)==23 and
        any("INV-2022-07-06" in r.values() and "372" in r.values() and "0" in r.values() for r in historic) and
        "537" not in {v for r in historic for v in r.values()})
    for href in ("abs-replay.html","fourth-down.html","sports.html#case","baseball.html#case","politics.html#case","dexter.html#case"):
        goto("#field-studies")
        if href!="abs-replay.html":
            open_details(page,"#field-studies details.research-drawer")
        click_text(page, f'#field-studies a[href="{href}"]')
        ck("case link opens "+href, page.url.endswith(href) and page.locator("main h1").is_visible() and natural_width(page))
    goto("#field-studies")
    open_details(page,"#field-studies details.research-drawer")
    click_text(page,'#field-studies [data-matched="true"]')
    ck("matched-merchant link opens comparable 25k group",url_fragment(page,"cohorts") and page.locator("#cohort").input_value()=="large")
    goto()
    open_details(page,"#contents")
    click_text(page,'#contents a[href="input-guide.html"]')
    ck("input guide reachable via Contents",page.url.endswith("input-guide.html") and page.locator("#ig-ticket").is_visible() and natural_width(page))
    ck("no uncaught JavaScript error",errors==[])
    ck("zero failed local resource requests",failed==[])
    page.close()

with sync_playwright() as playwright:
    browser=playwright.chromium.launch(headless=True, executable_path=opts.browser,
                                       args=["--no-sandbox","--disable-gpu","--disable-dev-shm-usage","--renderer-process-limit=1","--disable-features=BackForwardCache","--js-flags=--max-old-space-size=72"])
    for w,h in ((390,844),(1440,960)):
        context=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=1,offline=True,
                                    has_touch=(w<600),is_mobile=(w<600),accept_downloads=True)
        run(context,w,h)
        context.close()
    version=browser.version
    browser.close()
payload={"browser":version,"execution":"offline Chromium, desktop and emulated phone; actual viewport screenshots",
         "assertions":len(checks),"passed":checks,"portfolio_forecasts":expected,"observed":[paid,cohort_n],
         "retention_rebuilt":ranked,"screenshots":shots,"opening_geometry":geometry,
         "entry_input_sha256":{n:sha((kit/"docs/showcase"/n).read_bytes()) for n in
             ("index.html","decisions.js","decisions.css","showcase.js","question-studio.js","framework-charts.js","portable-studies.js")}}
(out/"integration.json").write_text(json.dumps(payload,indent=2)+"\n")
print(f"{len(checks)} reader assertions passed; {len(shots)} raw viewports saved.")
