"""Bundle the observed studies for local browsers and check their projected data."""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "labs/your_question"))
from run_question import estimate, read_cohort, read_contract


STUDIES = {
    "treasury": ("U.S. Treasury inversion spells", "episodes.csv"),
    "politics": ("Supreme Court nominations", "cohort.csv"),
    "sports": ("NFL Thanksgiving games", "cohort.csv"),
    "baseball": ("World Series games", "cohort.csv"),
    "television": ("Grey’s Anatomy season breaks", "cohort.csv"),
    "dexter": ("Dexter pilot regulars", "cohort.csv"),
}


def check_exhibit(folder, summary, snapshot):
    horizon = summary["horizon"]
    if folder.name == "treasury":
        published = json.loads((folder / "reference-result.json").read_text(encoding="utf-8"))[snapshot]
        point = next(row for row in published["horizons"] if row["time"] == horizon)
        if ((published["episodes"], published["events"], point["atRisk"])
                != (summary["records"], summary["events"], summary["at_risk_before_horizon"])):
            raise ValueError("Treasury risk and event counts differ from the case.")
        estimate_at_horizon = point["survival"]
    elif folder.name == "sports":
        # The source cohort uses seconds while the rendered sports chart labels minutes.
        published = json.loads((folder / "receipt.json").read_text(encoding="utf-8"))
        if ((published["n"], published["events"], published["horizon"])
                != (summary["records"], summary["events"], horizon)):
            raise ValueError("Football cohort counts or horizon differ from the case.")
        estimate_at_horizon = published["survival_at_horizon"]
    else:
        published = json.loads((folder / "exhibit.json").read_text(encoding="utf-8"))
        points = published["chart"]["series"][0]["points"]
        if horizon > points[-1][0]:
            raise ValueError(f"{folder.name} exhibit does not reach the question horizon.")
        estimate_at_horizon = next(value for t, value in reversed(points) if t <= horizon)
    if not math.isclose(estimate_at_horizon, summary["event_free_at_horizon"], abs_tol=1e-8):
        raise ValueError(f"{folder.name} exhibit and workbench probability disagree at the horizon.")


def bundle(study, *, historical=False):
    label, source_file = STUDIES[study]
    folder = ROOT / "labs" / study
    config_file = "question.json"
    cutoff = None
    snapshot = "summary"
    if study == "treasury":
        reference = json.loads((folder / "reference-result.json").read_bytes())
        if historical:
            source_file, config_file, snapshot = "episodes_2023.csv", "question_2023.json", "interim"
        cutoff = reference["interim"]["through"] if historical else reference["through"]
        label += f" · As of {cutoff}"
    config_bytes = (folder / config_file).read_bytes()
    original = (folder / source_file).read_bytes()
    contract = read_contract(config_bytes)
    rows = read_cohort(original, contract)
    fields = [contract[role] for role in ("id_col", "duration_col", "event_col")] + contract["predictors"]
    # Project only fields that enter the analytic contract, preserving the source literals.
    stream = io.StringIO(newline="")
    if cutoff:
        fields.append("as_of_date")
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for row in csv.DictReader(io.StringIO(original.decode("utf-8-sig"), newline="")):
        if cutoff:
            if row["last_date"] > cutoff or cutoff not in contract["censor"]:
                raise ValueError("Treasury record or question differs from its selected cutoff.")
            row["as_of_date"] = cutoff
        writer.writerow(row)
    projected = stream.getvalue()
    lean = read_cohort(projected.encode("utf-8"), contract)
    _, source_summary = estimate(rows, contract)
    _, projected_summary = estimate(lean, contract)
    if rows != lean or projected_summary != source_summary or source_summary["event_free_at_horizon"] is None:
        raise ValueError(f"The projected {study} data do not reproduce the source cohort and horizon.")
    check_exhibit(folder, source_summary, snapshot)
    source_type = "Fictional episode outcomes" if study == "dexter" else "Observed"
    study_data = dict(label=label, source_type=source_type, question=json.loads(config_bytes), csv=projected,
                      source_sha256=hashlib.sha256(original).hexdigest(),
                      config_sha256=hashlib.sha256(config_bytes).hexdigest(),
                      summary=source_summary)
    if cutoff:
        study_data["as_of_date"] = cutoff
    if study == "television":
        sources = json.loads((folder / "sources.json").read_text(encoding="utf-8"))
        study_data["attribution"] = {
            "source": sources["source"], "license": sources["license"],
            "description": "Episode airdates from TVmaze were paired to calculate the wait between seasons.",
        }
    return study_data


def build():
    studies = {key: bundle(key) for key in STUDIES}
    studies["treasury"]["historical"] = bundle("treasury", historical=True)
    return "window.SurvivalFieldStudies = " + json.dumps(studies, separators=(",", ":"), allow_nan=False) + ";\n"


if __name__ == "__main__":
    (ROOT / "docs/showcase/field-study-inputs.js").write_text(build(), encoding="utf-8")
