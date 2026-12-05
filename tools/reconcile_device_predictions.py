"""Reconcile the retained 180-device scores from public held-out predictions.

Standard-library evidence replay, not a model refit. Uses the retained training-fold
IPCW weights; does not independently estimate those weights or repeat training.
Run: python tools/reconcile_device_predictions.py --output runs/device-reconciliation
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = {"km": "event_free_km", "cox": "event_free_cox", "aft": "event_free_aft", "forest": "event_free_forest"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reconcile():
    source = ROOT / "labs/your_question/example-results/predictions.csv"
    reference_path = ROOT / "labs/your_question/equipment-comparison.json"
    inputs = ROOT / "labs/your_question/equipment.csv"
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    with source.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with inputs.open(encoding="utf-8", newline="") as f:
        input_rows = {r["device_id"]: r for r in csv.DictReader(f)}
    horizon = float(reference["contract"]["horizon"])
    if sha(source) != reference["predictions_sha256"] or sha(inputs) != reference["input_sha256"]:
        raise ValueError("The retained inputs do not match their published reference identities.")
    ids = [r["subject_id"] for r in rows]
    if len(ids) != len(set(ids)) or set(ids) != set(input_rows):
        raise ValueError("Predictions must contain each input subject exactly once.")
    if len(rows) != reference["cohort"]["subjects"]:
        raise ValueError("Retained cohort count differs from the reference.")
    folds = {}
    for row in rows:
        duration, event, weight = float(row["duration"]), int(row["event"]), float(row["ipcw_weight"])
        original = input_rows[row["subject_id"]]
        if event not in (0, 1) or not math.isfinite(duration) or duration <= 0 or not math.isfinite(weight) or weight < 0:
            raise ValueError("Invalid outcome or censoring weight.")
        if duration != float(original["days_observed"]) or event != int(original["interrupted"]):
            raise ValueError("A retained prediction has an outcome inconsistent with its input row.")
        if event == 0 and duration <= horizon and weight != 0:
            raise ValueError("Early censoring must contribute zero Brier loss.")
        for column in MODELS.values():
            value = float(row[column])
            if not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError("Probabilities must be finite and between zero and one.")
        folds[row["fold"]] = folds.get(row["fold"], 0) + 1
    if sorted(map(int, folds)) != list(range(1, reference["design"]["folds"] + 1)):
        raise ValueError("Unexpected held-out fold identities.")
    observed = {model["id"]: model for model in reference["models"]}
    comparisons = []
    for model, column in MODELS.items():
        # Event-free target is known through h for events by h and follow-up beyond h.
        # Early-censored rows retain denominator membership but have weight zero.
        brier = sum(float(r["ipcw_weight"]) * ((1.0 if float(r["duration"]) > horizon else 0.0) - float(r[column])) ** 2 for r in rows) / len(rows)
        mean = sum(float(r[column]) for r in rows) / len(rows)
        expected = observed[model]
        comparisons.append({"model": model, "recomputed_brier": brier, "retained_brier": expected["brier"], "recomputed_mean_event_free": mean, "retained_mean_event_free": expected["mean_predicted_event_free"], "matches": math.isclose(brier, expected["brier"], abs_tol=1e-12) and math.isclose(mean, expected["mean_predicted_event_free"], abs_tol=1e-12)})
    if not all(x["matches"] for x in comparisons):
        raise ValueError("Retained predictions do not reconcile with the reported metrics.")
    return {"scope": "Recomputed from retained public held-out predictions and their stored training-fold IPCW weights. No fresh model fit, fold assignment, censoring-weight estimation or native engine run.", "subjects": len(rows), "horizon": horizon, "prediction": "P(T > horizon)", "fold_counts": folds, "models": comparisons, "source_sha256": {str(p.relative_to(ROOT)): sha(p) for p in (source, reference_path, inputs, Path(__file__).resolve())}, "pass": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="A new output directory for the reconciliation receipt.")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output directory; existing output is preserved.")
    result = reconcile()
    args.output.mkdir(parents=True)
    target = args.output / "result.json"
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Reconciled {result['subjects']} retained predictions and all four Brier/mean estimates. Inspect {target}.")


if __name__ == "__main__":
    main()
