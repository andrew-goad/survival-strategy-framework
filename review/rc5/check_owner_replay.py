"""Offline Chromium reader gate for the RC5 owner-review edit, adapted from rc5-ui/check_abs_replay.py."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
kit_root = HERE.parents[1]
default_root = kit_root if (kit_root/"docs/showcase/index.html").is_file() else kit_root/"candidate"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--candidate", type=Path, default=default_root)
parser.add_argument("--output", type=Path, default=Path.cwd()/"runs/owner-reader-check")
parser.add_argument("--browser", default=os.environ.get("CHROME_BIN"), help="Chromium executable, or set CHROME_BIN.")
args = parser.parse_args()
if not args.browser:
    parser.error("Supply --browser PATH or set CHROME_BIN to a Chromium executable.")
root = args.candidate.resolve()
site = root / "docs/showcase"
lab = root / "labs/abs_challenges/forecast_study"
out = args.output.resolve()
out.mkdir(parents=True, exist_ok=True)
model = json.loads((lab/"forecast_result.json").read_text())
case = json.loads((lab/"case.json").read_text())
flags, views, screenshots = [], {}, {}


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    flags.append(label)


def fmt(x):
    return f"{100*x:.1f}%"


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def await_scroll(page):
    # Wait for the page's own scrolling to settle. Do not reposition the viewport.
    page.evaluate("""() => new Promise(resolve => {
      let lastY = scrollY, stable = 0, elapsed = 0;
      const observe = () => {
        stable = Math.abs(scrollY-lastY) < 0.05 ? stable+1 : 0;
        lastY=scrollY; elapsed++;
        if ((elapsed>=15 && stable>=8) || elapsed>160) resolve();
        else requestAnimationFrame(observe);
      };
      requestAnimationFrame(observe);
    })""")


def tab_to(page, selector, limit):
    for count in range(limit):
        if page.evaluate("(s) => document.activeElement.matches(s)", selector):
            return count
        page.keyboard.press("Tab")
    raise AssertionError("Tab navigation did not reach " + selector)


def in_frame(page, element):
    return element.evaluate("""el => {
      const r = el.getBoundingClientRect();
      const points = [[r.left+2,r.top+2], [r.right-2,r.top+2], [r.left+2,r.bottom-2], [r.right-2,r.bottom-2]];
      const unobscured = points.every(([x,y]) => {
        const hit=document.elementFromPoint(x,y);
        return hit && (el.contains(hit) || hit.contains(el));
      });
      return {left:r.left, right:r.right, top:r.top, bottom:r.bottom, fullyVisible:
        !!r.width && !!r.height && r.top>=0 && r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight && unobscured};
    }""")


def capture(page, name, w, h):
    data = page.screenshot(path=str(out/(name+".png")), full_page=False, animations="disabled")
    iw,ih=struct.unpack(">II",data[16:24])
    check(name+" is a native-size full viewport capture",(iw,ih)==(w,h))
    screenshots[name+".png"]={"width":iw,"height":ih,"sha256":sha256(data).hexdigest()}


def closed(page, selector):
    return page.locator(selector).evaluate("el=>el instanceof HTMLDetailsElement && !el.open")


def bounded(page):
    return page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def spoiler_free(page):
    text = page.locator("body").inner_text().lower()
    return (not page.locator("#ruling").is_visible()
            and not page.locator("#pitch-zone").is_visible()
            and not page.locator('a[href*="wins-anyway"]').count()
            and all(token not in text for token in ["1.3 inches", "gonzales won", "strike three to ball one"]))


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=args.browser,
        args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu","--disable-back-forward-cache","--renderer-process-limit=2"])
    for width,height in [(390,844),(1440,960),(320,720),(768,1024)]:
        tag=f"{width}x{height}"
        context=browser.new_context(viewport={"width":width,"height":height}, device_scale_factor=1,
                                    is_mobile=width<=390,has_touch=width<=390,offline=True)
        page=context.new_page()
        errors=[]; bad_requests=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("requestfailed",lambda r:bad_requests.append(r.url))
        page.goto((site/"index.html").as_uri(),wait_until="load")
        marks=page.locator('a[href$="abs-replay.html"]').all()
        open_links=[link for link in marks if link.is_visible() and link.evaluate(
            "a=>!a.closest('details:not([open]),[hidden],[aria-hidden=true]')")]
        check(tag+" homepage has a named direct MLB link while readers' menus stay closed",
              bool(open_links) and any(link.inner_text().strip() and link.evaluate("a=>!!a.closest('#field-studies')") for link in open_links))
        open_links[0].click()
        page.wait_for_load_state("load")
        check(tag+" direct homepage link opens the local replay",page.url.startswith((site/"abs-replay.html").as_uri()))
        check(tag+" opening has no horizontal scroll",bounded(page))
        check(tag+" starts with unselected choices and no spoiler",page.locator("[data-call][aria-pressed=true]").count()==0
              and not page.locator("#estimates").is_visible() and spoiler_free(page))
        check(tag+" scoreboard preserves the audited situation",page.locator(".abs-match b").all_inner_texts()==
              [str(case["before"]["score"][k]) for k in ("PIT","CHC")])
        check(tag+" shows both decisions on opening screen",all(in_frame(page,e)["fullyVisible"] for e in page.locator("[data-call]").all()))
        stem="phone-390x844" if width==390 else "desktop-1440x960" if width==1440 else None
        if stem:
            capture(page,stem+"-01-choice",width,height)
        results_by_choice={}
        for selected,key in [("pass","Enter"),("challenge","Space")]:
            if selected=="challenge":
                page.reload(wait_until="load")
            choice=f'[data-call="{selected}"]'
            choice_tabs=tab_to(page,choice,20)
            page.keyboard.press(key)
            page.wait_for_selector("#estimates:visible")
            await_scroll(page)
            label=f"{tag} {selected}"
            check(label+" real keyboard activation and focus handoff",page.locator(choice).get_attribute("aria-pressed")=="true"
                  and page.locator("#decision-heading").evaluate("el=>el===document.activeElement"))
            check(label+" actual ruling still hidden after viewing estimates",spoiler_free(page))
            check(label+" two evidence drawers are collapsed before the reveal",
                  closed(page,"#how-estimated") and closed(page,"#how-counted"))
            normal_text=page.locator("body").inner_text()
            detail=page.locator("#how-estimated")
            detail_copy=detail.text_content()
            result_pairs={}
            for q,node in [("challenge","#prob-current"),("later","#prob-later")]:
                record=model["questions"][q]
                parent = page.locator(node)
                p=fmt(record["case"]["probability"])
                observed=fmt(record["early_validation"]["case_context"]["observed"])
                predicted_text=parent.locator(".abs-value")
                observed_text=parent.locator(".abs-observed-value")
                check(label+f" {q} states exact forecast and comparable observed rate",
                      predicted_text.inner_text()==p and observed_text.inner_text()==observed)
                delta=q=="later"
                expected=("39.3%","29.0%") if delta else ("42.3%","40.0%")
                check(label+f" {q} values match frozen owner candidate",(p,observed)==expected)
                positions={"forecast":in_frame(page,predicted_text),"observed":in_frame(page,observed_text)}
                check(label+f" {q} both numbers fully inside actual results viewport",all(v["fullyVisible"] for v in positions.values()))
                result_pairs[q]={"forecast":p,"observed":observed,"bounds":positions}
                sample = record["case"]
                early_n = f"{sample['context_n']} decisions"
                check(label+f" {q} training row count is exclusive to estimation details",
                      early_n in detail_copy and early_n not in normal_text)
                for val in record["case"]["interval"]:
                    check(label+f" {q} endpoint {fmt(val)} is exclusive to hidden evidence",
                          fmt(val) in detail_copy and fmt(val) not in normal_text)
            now = model["questions"]["challenge"]["early_validation"]["case_context"]
            later = model["questions"]["later"]["early_validation"]["case_context"]
            for tag_name, group, node in [("challenge", now, "#prob-current"), ("later", later, "#prob-later")]:
                check(label+" "+tag_name+" states the later observed fraction",
                      f"{group['events']} of {group['rows']}" in page.locator(node+" .abs-later-check").inner_text())
            check(label+" identifies the waiting overforecast",
                  "10.3 percentage points too high" in page.locator("#prob-later .abs-miss").inner_text())
            check(label+" estimates fit page width",bounded(page))
            if stem and selected=="pass":
                capture(page,stem+"-02-results",width,height)
            results_by_choice[selected]={"tab_presses_to_choice":choice_tabs,"natural_scroll_y":page.evaluate("scrollY"),
                                         "values":result_pairs}
            # Inspect the training evidence only now, after saving the untouched viewport.
            tab_to(page,"#how-estimated summary",15)
            page.keyboard.press("Enter")
            check(label+" Enter opens estimation details",not closed(page,"#how-estimated"))
            detail_text=detail.inner_text()
            for q in ["challenge","later"]:
                c=model["questions"][q]["case"]
                check(label+f" {q} sample sizes and interval survive expansion",
                      str(c["context_n"]) in detail_text and str(c["context_games"]) in detail_text and
                      all(fmt(x) in detail_text for x in c["interval"]))
            page.keyboard.press("Space")
            check(label+" Space collapses estimation details",closed(page,"#how-estimated"))
            tab_to(page,"#how-counted summary",12)
            page.keyboard.press("Space")
            breakdown=page.locator("#later-breakdown").inner_text()
            check(label+" counted pathways reconcile to frozen 57/82 distinct-pitch outcomes",
                  all(re.search(r"(?<!\d)"+str(number)+r"(?!\d)",breakdown) for number in (57,82,99,61,139,479)))
            check(label+" definition opens on keyboard and distinguishes reviewed and inferred outcomes",
                  not closed(page,"#how-counted") and "official ABS overturn" in breakdown and "tracking" in breakdown and
                  "distinct pitches" in breakdown)
            page.keyboard.press("Enter")
            tab_to(page,"#reveal",15)
            page.keyboard.press("Enter")
            check(label+" keyboard independently reveals the actual game",page.locator("#ruling").is_visible()
                  and page.locator("#pitch-zone").is_visible() and "strike three to ball one" in page.locator("#actual-pitch").inner_text())
            check(label+" scoreboard reveal preserves later observed path",
                  list(map(int,page.locator("#later-bars strong").all_inner_texts()))==
                  [case["later"][k] for k in ["pittsburgh_adverse_takes_with_inventory","higher_potential_count","higher_and_correctable_proxy_count"]])
        page.locator("#model-evidence summary").click()
        for vintage in ("early_validation", "late_validation"):
            for question in ("challenge", "later"):
                record=model["questions"][question][vintage]
                check(tag+" "+vintage+" "+question+" retains all three held-out model scores",
                      all(f"{score:.4f}" in page.locator("#backtest").inner_text() for score in [
                          record["benchmark_brier"],record["model_brier"],record["models"]["state_model"]["brier"]]))
        wait = json.loads((lab/"data/waiting.json").read_text())
        check(tag+" retains all three points in the waiting-time chart",
              page.locator("#wait-points strong").all_inner_texts()==[fmt(row["share"]) for row in wait["points"]]
              and page.locator("#wait-points small").all_inner_texts()==[f"{row['found']} of {wait['rows']}" for row in wait["points"]])
        check(tag+" expanded evidence fits page",bounded(page))
        page.locator('[data-call="pass"]').click()
        check(tag+" changing a revealed call closes the historical outcome",spoiler_free(page))
        check(tag+" no page errors or failed offline assets",not errors and not bad_requests)
        views[tag]=results_by_choice; context.close()
    for name, replacement in [("missing",{}),("future",{"estimates":{"current":{"asOf":"2026-05-01","n":50,"probability":.82}}})]:
        context=browser.new_context()
        page=context.new_page()
        page.route("**/abs-replay-data.js",lambda route:route.fulfill(
            status=200,content_type="application/javascript",body="window.ABS_REPLAY_DATA="+json.dumps(replacement)))
        page.goto((site/"abs-replay.html").as_uri())
        page.locator('[data-call="pass"]').click()
        check(name+" case evidence withholds unsupported forecasts",
              page.locator(".abs-value").count()==0 and page.locator(".abs-unavailable").count()==2)
        context.close()
    version=browser.version; browser.close()

files=[site/n for n in ["index.html","abs-replay.html","abs-replay.css","abs-replay.js","abs-replay-data.js","abs-waiting.js"]]
files.extend([lab/"case.json",lab/"forecast_result.json",lab/"data/comparable-waits.json",lab/"data/waiting.json",site/"decisions.css"])
receipt={"browser":version,"environment":"Headless Linux Chromium, file inputs offline, emulated screen sizes",
         "checks":len(flags),"passed":flags,"screens":views,"screenshots":screenshots,"files_sha256":{p.name:digest(p) for p in files}}
(out/"owner-reader-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
print(f"{len(flags)} reader checks passed at {len(views)} widths.")
