"""Write an offline, aggregate-only report from a portable model comparison receipt."""
from html import escape
from math import ceil, isfinite
from pathlib import Path


STYLE = """
:root{color-scheme:light;--ink:#142d3b;--teal:#12665f;--text:#294651;--line:#c9d6d3;--paper:#fcfbf7}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--text);font:1rem/1.54 system-ui, sans-serif}
main,header>div,footer>div{max-width:65rem;margin:auto;padding:0 clamp(1rem,5vw,3.5rem)}
header{background:#1b283a;color:#f5f7fa;padding:2.1rem 0 2.7rem}header p{color:#c9dddd;margin-bottom:.3rem}
h1,h2,h3{font-family:Georgia,serif;line-height:1.14;overflow-wrap:anywhere;font-weight:normal}
h1{font-size:clamp(2rem,4.7vw,3.5rem);max-width:23ch;margin:.5rem 0}
h2{font-size:clamp(1.65rem,3.6vw,2.3rem);color:var(--ink);margin:0 0 .7rem}
header .horizon{font-size:1.1rem;color:white}.intro{max-width:47rem}
section{padding:2.3rem 0;border-bottom:1px solid var(--line)}
.numbers{display:grid;gap:.85rem;grid-template-columns:repeat(auto-fit,minmax(8rem,1fr));margin:1.1rem 0 0}
.numbers div{padding:.7rem 0;border-top:2px solid #83ada4}
.numbers dt{font-size:.88rem}.numbers dd{margin:0;font:2rem Georgia,serif;color:var(--ink)}
.bars{padding:0;list-style:none;max-width:47rem}
.bars li{display:grid;align-items:center;gap:.85rem;grid-template-columns:minmax(9rem,1fr) minmax(6rem,1.3fr) 4.3rem;margin:.7rem 0}
.track{height:.82rem;background:#e4ece8;border-radius:2px}.fill{height:100%;min-width:0;background:var(--teal);border-radius:2px}
.score{font-variant-numeric:tabular-nums;text-align:right;color:var(--ink)}
.note{color:#435f68;font-size:.91rem}table{width:100%;border-collapse:collapse;font-size:.94rem;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:.6rem .48rem;border-bottom:1px solid var(--line)}th:first-child{text-align:left}thead{background:#e8eeeb}caption{text-align:left;color:#435f68;margin:.5rem 0}
.scroll{overflow:auto;max-width:100%}summary{cursor:pointer;padding:.45rem 0;color:var(--ink);font-weight:650}
.details-list{margin:1rem 0 0;display:grid;gap:.65rem}.details-list div{border-left:2px solid #8bb5ad;padding-left:.65rem}
.details-list dt{font-weight:650}.details-list dd{margin:.1rem 0;overflow-wrap:anywhere}
a{color:var(--teal)}:focus-visible{outline:3px solid #a45924;outline-offset:3px}
footer{padding:1.3rem 0 2.2rem}.foot{overflow-wrap:anywhere}
@media(max-width:35rem){.bars li{grid-template-columns:minmax(0,1fr) 3.8rem;gap:.2rem .75rem}.bars .track{grid-column:1;grid-row:auto}.bars .label{grid-column:1/-1}.scroll table{min-width:33rem}}
@media print{body{font-size:10pt}header{background:white;padding:.6rem 0;color:var(--ink)}header p,header .horizon{color:var(--ink)}
section{padding:.8rem 0}details>summary{display:none}.bars li, tr, .numbers{break-inside:avoid}.scroll{overflow:visible}}
"""


def text(value):
    return escape(str(value), quote=True)


def numeric(value):
    value = float(value)
    if not isfinite(value):
        raise ValueError("The comparison report needs finite metrics.")
    return value


def percent(value):
    return f"{100 * numeric(value):.2f}%"


def horizon_text(contract):
    return f"{numeric(contract['horizon']):g} {text(contract['unit'])}"


def write_report(path, receipt):
    """Render only aggregate study information; each held-out subject's row stays in its CSV."""
    q, cohort, design = (receipt[key] for key in ("contract", "cohort", "design"))
    models = receipt["models"]
    folds = receipt["folds"]
    period = horizon_text(q)
    risk = int(cohort["at_risk_before_horizon"])
    total = int(cohort["subjects"])
    nfold = int(design["folds"])
    # IPCW Brier scores need not lie below 1 in a finite evaluation set.
    bound = max(.05, ceil(max(numeric(m["brier"]) for m in models) * 20) / 20)
    bars = []
    scores = []
    for model in models:
        label = text(model["label"])
        brier = numeric(model["brier"])
        if brier < 0:
            raise ValueError("A Brier score cannot be negative.")
        width = (100 * brier) / bound
        bars.append(f'<li><span class="label">{label}</span><div class="track" aria-hidden="true">'
                    f'<div class="fill" style="width:{width:.6f}%"></div></div><span class="score">{brier:.4f}</span></li>')
        auc = "Unavailable" if model["dynamic_auc"] is None else f"{numeric(model['dynamic_auc']):.4f}"
        gap = numeric(model["calibration_gap"]) * 100
        gap_display = f"{gap:+.2f}" if abs(gap) >= .005 else "0.00"
        scores.append(f'<tr><th scope="row">{label}</th><td>{auc}</td><td>{percent(model["mean_predicted_event_free"])}</td>'
                      f'<td>{percent(model["observed_event_free"])}</td><td>{gap_display}</td></tr>')
    fold_rows = []
    for fold in folds:
        cells = "".join(f"<td>{int(fold[key]):,}</td>" for key in (
            "train", "test", "test_cases_by_horizon", "test_controls_past_horizon", "test_censored_by_horizon"))
        fold_rows.append(f'<tr><th scope="row">{int(fold["fold"])}</th>{cells}</tr>')
    study_details = "".join(f"<div><dt>{title}</dt><dd>{text(q[key])}</dd></div>" for title, key in (
        ("Entry", "entry"), ("First event", "event"), ("Censoring rule", "censor")))
    features = ", ".join(text(feature) for feature in q["predictors"])
    missing_auc = any(model["dynamic_auc"] is None for model in models)
    auc_reading = ("AUC is unavailable because at least one test fold lacked both comparison groups needed "
                   "for a meaningful ranking." if missing_auc else
                   "An AUC near 0.50 indicates chance-level ordering at this horizon.")
    html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Model comparison · {text(q['question'])}</title>
<style>{STYLE}</style></head><body>
<header><div><p>Andrew R. Goad · Survival Strategy Framework</p><h1>{text(q['question'])}</h1>
<div class="horizon">Held-out model comparison at <strong>{period}</strong> after entry.</div></div></header>
<main><section><h2>Who entered the comparison?</h2><p class="intro">Each subject supplied one held-out prediction per model.
All models used the same {nfold} folds and the same horizon. The event and censoring totals describe the entire observed follow-up.</p>
<dl class="numbers"><div><dt>Subjects</dt><dd>{total:,}</dd></div>
<div><dt>Observed events</dt><dd>{int(cohort['events']):,}</dd></div>
<div><dt>Right censored</dt><dd>{int(cohort['censored']):,}</dd></div>
<div><dt>At risk just before {period}</dt><dd>{risk:,}</dd></div></dl></section>
<section><h2>Which probabilities were closer?</h2>
<p class="intro">The censoring-adjusted Brier score measures squared probability error for remaining event-free through {period}. Shorter bars indicate lower error on these held-out subjects. Small differences can change with another cohort or decision horizon.</p>
<ul class="bars" aria-label="Censoring-adjusted Brier score by model">{''.join(bars)}</ul>
<p class="note">The bars use a common scale from 0 to {bound:g}. Kaplan–Meier uses the training-fold event history as its population benchmark.</p></section>
<section><h2>How well did the forecasts rank subjects and estimate the average?</h2>
<div class="scroll" role="region" tabindex="0" aria-label="Ranking and calibration at the selected horizon"><table>
<caption>Each figure is a mean across held-out folds weighted by fold size.</caption><thead><tr>
<th scope="col">Model</th><th scope="col">Dynamic AUC</th><th scope="col">Predicted event-free</th><th scope="col">Observed event-free (KM)</th><th scope="col">Gap (pp)</th></tr></thead>
<tbody>{''.join(scores)}</tbody></table></div>
<p class="intro"><strong>Ranking.</strong> Dynamic AUC measures how often an event by the horizon is assigned higher risk than a subject known to remain event-free past it, accounting for censoring. {auc_reading}</p>
<p class="intro"><strong>Calibration.</strong> The gap is mean predicted event-free probability minus the held-out Kaplan–Meier estimate, in percentage points. A positive value means the model expected more subjects to stay event-free than the observed estimate indicates. A small overall gap can conceal errors within subgroups.</p></section>
<section><details><summary>Study definition and evidence in each fold</summary><dl class="details-list">{study_details}
<div><dt>Predictors available at entry</dt><dd>{features}</dd></div></dl><div class="scroll" role="region" tabindex="0" aria-label="Held-out follow-up by fold">
<table><caption>Observed outcome support for each held-out fold at {period}.</caption><thead><tr>
<th>Fold</th><th>Training</th><th>Held out</th><th>Event by horizon</th><th>Followed past horizon</th><th>Censored by horizon</th></tr></thead>
<tbody>{''.join(fold_rows)}</tbody></table></div>
<p class="note">The three outcome columns sum to the held-out count. Each subject enters one test fold. Training-fold censoring estimates supply the probability-error weights.</p>
</details></section></main><footer><div class="foot"><a href="result.json">Open the full comparison receipt (JSON)</a>
<p class="note">Single-event, right-censored study. The results describe this cohort and its study design. A later population requires fresh validation.</p></div></footer></body></html>'''
    Path(path).write_text(html + "\n", encoding="utf-8")
