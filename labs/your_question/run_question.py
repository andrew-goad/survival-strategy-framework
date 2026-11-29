"""Run a first-event study on an explicitly mapped CSV and study question."""
import argparse
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parents[2]
TEXT_FIELDS = ("question", "entry", "event", "censor", "unit", "id_col", "duration_col", "event_col")


def finite_number(value, label):
    try:
        if isinstance(value, bool):
            raise ValueError
        result = float(value)
    except (ValueError, TypeError):
        raise ValueError(f"{label} must be a finite number.") from None
    if not math.isfinite(result):
        raise ValueError(f"{label} must be a finite number.")
    return result


def unique_question_fields(pairs):
    # Check each JSON object before conversion to a dict can discard an earlier value.
    fields = {}
    for name, value in pairs:
        if name in fields:
            raise ValueError(f"Duplicate question property {name!r}. Keep one value for this property.")
        fields[name] = value
    return fields


def read_contract(content):
    contract = json.loads(content.decode("utf-8-sig"), object_pairs_hook=unique_question_fields)
    if not isinstance(contract, dict):
        raise ValueError("The question file must contain a JSON object.")
    for key in TEXT_FIELDS:
        if not isinstance(contract.get(key), str) or not contract[key].strip():
            raise ValueError(f"Supply text for {key}.")
        contract[key] = contract[key].strip()
    unknown = set(contract) - {*TEXT_FIELDS, "horizon", "predictors"}
    if unknown:
        raise ValueError(f"Unrecognized question fields: {sorted(unknown)}")
    contract["horizon"] = finite_number(contract.get("horizon"), "horizon")
    if contract["horizon"] <= 0:
        raise ValueError("The horizon must be positive.")
    predictors = contract.setdefault("predictors", [])
    if not isinstance(predictors, list) or not all(isinstance(k, str) and k.strip() for k in predictors):
        raise ValueError("Predictors must be a list of entry-time column names.")
    roles = [contract[k] for k in ("id_col", "duration_col", "event_col")] + predictors
    if len(roles) != len(set(roles)):
        raise ValueError("The identifier, time, event and predictors must have distinct column names.")
    return contract


def read_cohort(content, contract):
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""), strict=True)
    header = reader.fieldnames or []
    if any(not name.strip() for name in header) or len(header) != len(set(header)):
        raise ValueError("CSV column names must be unique and nonblank.")
    identifier, duration, event = (contract[key] for key in ("id_col", "duration_col", "event_col"))
    features = contract["predictors"]
    missing = {identifier, duration, event, *features} - set(header)
    if missing:
        raise ValueError(f"Missing CSV columns: {sorted(missing)}")
    seen = set()
    rows = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"Inconsistent field count at CSV line {reader.line_num}.")
        entity = row[identifier].strip()
        if not entity or entity in seen:
            raise ValueError(f"Blank or duplicate subject ID at CSV line {reader.line_num}.")
        seen.add(entity)
        elapsed = finite_number(row[duration], duration)
        marker = row[event].strip()
        if elapsed <= 0 or marker not in {"0", "1"}:
            raise ValueError(f"Expected positive elapsed time and event 0 or 1 at CSV line {reader.line_num}.")
        record = {identifier: entity, duration: elapsed, event: int(marker)}
        for name in features:
            record[name] = finite_number(row[name], name)
        rows.append(record)
    if not rows:
        raise ValueError("The cohort must include at least one observed record.")
    return rows


def check_predictors(frame, question):
    # Both fit paths enforce the same feature eligibility before training.
    import numpy as np
    import pandas as pd
    features = question["predictors"]
    if not features:
        raise ValueError("Declare at least one numeric predictor known at study entry in question.json.")
    roles = [question[name] for name in ("id_col", "event_col", "duration_col")]

    def uses_target(name):
        if name in roles:
            return True
        if "_x_" in name:
            return any(uses_target(term) for term in name.split("_x_"))
        return name.endswith("_sq") and uses_target(name[:-3])

    for name in features:
        values = frame[name].to_numpy()
        copies_role = any(np.array_equal(values, pd.to_numeric(frame[role], errors="coerce").to_numpy())
                          for role in roles)
        if uses_target(name) or copies_role:
            raise ValueError(f"Predictor {name!r} copies, or is named as a transformation of, an outcome or ID. "
                             "Use only measurements available at entry.")


def median_crossed(curve, survival):
    """Resolve possible rounding at 1/2 using the exact integer risk sets."""
    # Each multiplicative step rounds once on division and once on multiplication.
    # The bound only triggers an exact check; it never changes the median threshold.
    if abs(survival - 0.5) > 2 * len(curve) * sys.float_info.epsilon:
        return survival < 0.5
    exact = Fraction(1)
    for point in curve:
        if point["events"]:
            exact *= Fraction(point["at_risk"] - point["events"], point["at_risk"])
    return 2 * exact.numerator <= exact.denominator


def estimate(rows, contract):
    duration, event = contract["duration_col"], contract["event_col"]
    horizon = contract["horizon"]
    exits = Counter(row[duration] for row in rows)
    events = Counter(row[duration] for row in rows if row[event])
    at_risk = len(rows)
    survival = 1.0
    curve = []
    median = None
    by_horizon = 1.0 if horizon <= max(exits) else None
    for time, removed in sorted(exits.items()):
        # Everyone exiting at this time is in the risk set just before its events.
        occurred = events[time]
        survival *= (at_risk - occurred) / at_risk
        if time <= horizon and by_horizon is not None:
            by_horizon = survival
        curve.append(dict(time=time, at_risk=at_risk, events=occurred,
                          censored=removed-occurred, event_free=survival))
        if median is None and occurred and median_crossed(curve, survival):
            median = time
        at_risk -= removed
    summary = dict(records=len(rows), events=sum(events.values()), censored=len(rows)-sum(events.values()),
                   horizon=horizon, unit=contract["unit"], max_observed_time=max(exits),
                   at_risk_before_horizon=sum(n for t, n in exits.items() if t >= horizon),
                   event_free_at_horizon=by_horizon, median_event_time=median,
                   event_probability_by_horizon=None if by_horizon is None else 1-by_horizon)
    return curve, summary


def write_chart(path, curve, unit):
    xmax = curve[-1]["time"]
    left, top, width, height = 78, 54, 600, 220
    drawing = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="335" viewBox="0 0 720 335" role="img" aria-labelledby="title desc">',
               '<title id="title">Estimated event-free probability</title>',
               '<desc id="desc">Kaplan–Meier estimate, from entry through the final observation. The accompanying CSV supplies every plotted risk set.</desc>',
               '<rect width="720" height="335" fill="#fcfbf7"/><g font-family="Arial,sans-serif" fill="#163c40">',
               '<text x="22" y="29" font-size="19" font-weight="bold">Estimated event-free probability</text>']
    for p in (0, .25, .5, .75, 1):
        y = top + height*(1-p)
        drawing.append(f'<path d="M {left} {y} h {width}" stroke="#cedbd7"/><text x="65" y="{y+4}" text-anchor="end">{p:.0%}</text>')
    for fraction in (0, .25, .5, .75, 1):
        drawing.append(f'<text x="{left+width*fraction:.1f}" y="295" text-anchor="middle">{(xmax*fraction):.4g}</text>')
    line = [f'M {left} {top}']
    for row in curve:
        line.append(f'H {left+width*(row["time"]/xmax):.2f} V {top+height*(1-row["event_free"]):.2f}')
    drawing.append(f'<path d="{" ".join(line)}" fill="none" stroke="#097568" stroke-width="3"/>')
    drawing.append(f'<text x="378" y="323" text-anchor="middle">Elapsed time ({escape(unit)})</text></g></svg>')
    path.write_text("\n".join(drawing), encoding="utf-8")


def fit_framework(stage, rows, contract):
    if not contract["predictors"]:
        raise ValueError("Declare numeric predictors known at entry before using --fit.")
    import pandas as pd
    sys.path.insert(0, str(ROOT / "src"))
    from survival_strategy_framework import FrameworkConfig, ScenarioDefinition, run_survival_strategy_framework
    from verify_run import verify_run

    frame = pd.DataFrame.from_records(rows)
    check_predictors(frame, contract)
    features = tuple(contract["predictors"])
    horizon = contract["horizon"]
    config = FrameworkConfig(
        project_name="Custom first-event study", data_source_label=contract["question"],
        id_col=contract["id_col"], duration_col=contract["duration_col"], event_col=contract["event_col"],
        time_unit_label=contract["unit"], model_features=features, segmentation_features=features,
        evaluation_horizon=horizon, calibration_horizons=(horizon/2, horizon),
        n_clusters=2, output_root=stage/"model"
    )
    control = ScenarioDefinition(name="No-change control", description="Rescore the same subjects with their entry values.",
                                 scenario_type="CONTROL", expected_direction="NEUTRAL")
    run = run_survival_strategy_framework(frame, config, (control,))
    return {"directory": run.run_directory.relative_to(stage).as_posix(), "verification": verify_run(run.run_directory)}


def run(config_path, data_path, output, fit=False):
    output = output.expanduser().resolve()
    if output.exists():
        raise ValueError(f"Choose a new output directory: {output}")
    contract_bytes, csv_bytes = config_path.read_bytes(), data_path.read_bytes()
    contract = read_contract(contract_bytes)
    rows = read_cohort(csv_bytes, contract)
    curve, summary = estimate(rows, contract)
    if fit and summary["event_free_at_horizon"] is None:
        raise ValueError("Model horizon exceeds this cohort's observed follow-up. Choose a supported horizon.")
    receipt = {"contract": contract, "input_sha256": hashlib.sha256(csv_bytes).hexdigest(),
               "config_sha256": hashlib.sha256(contract_bytes).hexdigest(), "kaplan_meier": summary}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".question-") as workspace:
        stage = Path(workspace)/"study"
        stage.mkdir()
        with (stage/"curve.csv").open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=tuple(curve[0]))
            writer.writeheader()
            writer.writerows(curve)
        write_chart(stage/"curve.svg", curve, contract["unit"])
        if fit:
            receipt["native_model"] = fit_framework(stage, rows, contract)
        (stage/"result.json").write_text(json.dumps(receipt, indent=2, allow_nan=False)+"\n", encoding="utf-8")
        stage.rename(output)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="A new output directory")
    parser.add_argument("--fit", action="store_true", help="Also run and verify the native Cox framework.")
    args = parser.parse_args()
    if args.fit:
        os.environ.setdefault("MPLBACKEND", "Agg")
        os.environ.setdefault("OMP_NUM_THREADS", "1")
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    try:
        receipt = run(args.config, args.data, args.output, args.fit)
    except (ValueError, OSError, csv.Error, ImportError) as exc:
        parser.exit(1, f"Study failed: {exc}\n")
    print(json.dumps(receipt["kaplan_meier"], indent=2))
    print(f"Results: {args.output.resolve()}")
