"""Rebuild the descriptive Kaplan–Meier exhibit from the archived retention input."""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "outputs/input_snapshot.csv"
SOURCE_SHA256 = "c3752e201853ee91ecab3411d3ae6bae16e751547851f12aa3836a7ec87549b4"
HORIZONS = (0, 6, 12, 18)


def group_curve(records, enabled):
    """Subjects who exit together all contribute to that time's pre-event risk set."""
    exits = defaultdict(lambda: [0, 0])
    for duration, event in records:
        exits[duration][event] += 1
    at_risk = len(records)
    survival = 1.0
    steps = [[0, 1]]
    for time, (censored, events) in sorted(exits.items()):
        if time > HORIZONS[-1]:
            break
        if events:
            survival *= 1 - events / at_risk
            steps.append([time, round(survival, 10)])
        at_risk -= censored + events
    observations = []
    for month in HORIZONS:
        observations.append({
            "month": month,
            "retained": next(estimate for time, estimate in reversed(steps) if time <= month),
            "atRisk": sum(duration >= month for duration, _ in records),
        })
    return {"label": "Auto-renew on" if enabled else "Auto-renew off",
            "customers": len(records), "observations": observations, "steps": steps}


def build():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("The input does not match the archived July retention study.")
    groups = defaultdict(list)
    with SOURCE.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            groups[int(row["auto_renew_flag"])].append(
                (float(row["months_observed"]), int(row["attrition_event"])))
    return {"sourceSha256": SOURCE_SHA256, "months": HORIZONS,
            "groups": [group_curve(groups[on], on) for on in (1, 0)]}


if __name__ == "__main__":
    payload = json.dumps(build(), separators=(",", ":"), allow_nan=False)
    (ROOT / "docs/showcase/case-curves.js").write_text(
        "window.RetentionObserved = " + payload + ";\n", encoding="utf-8")
