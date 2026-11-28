"""Render the case from the measured receipt and assemble an offline replay download."""
import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1] / "docs/showcase"


def write_study_page():
    result = json.loads((HERE / "result.json").read_bytes())
    groups = result["holdout"]
    all_games = groups["all"]
    late = groups["trailing_late_field_goal"]["endpoints"]["minute_return"]
    minute = all_games["endpoints"]["minute_return"]
    rows = []
    for key, label in (("all", "All fourth downs"), ("trailing_late", "Trailing, final 5 min"),
                       ("trailing_late_field_goal", "Field goals in that group")):
        group = groups[key]
        models = group["endpoints"]["minute_return"]["models"]
        rows.append(f'<tr><th scope="row">{label}<small>{group["decisions"]:,} decisions · {group["games"]:,} games</small></th>'
                    f'<td>{models["clock"]["brier"]:.4f}</td><td>{models["state"]["brier"]:.4f}</td></tr>')
    calibration_rows = []
    for i, band in enumerate(minute["calibration"]):
        calibration_rows.append(f'<tr><th scope="row">{i*20}–{(i+1)*20}%</th><td>{band["n"]:,}</td>'
                                f'<td>{band["predicted"]:.1%}</td><td>{band["actual"]:.1%}</td></tr>')
    calibration_dots = [f'<circle cx="{40 + 273*b["predicted"]:.1f}" cy="{170 - 141*b["actual"]:.1f}" r="4.7"/>'
                        for b in minute["calibration"]]
    ci_low, ci_high = minute["state_minus_clock_ci95"]
    median_sec = int(all_games["observed_returns"]["median_seconds_left"])
    values = {
        "TRAIN": f'{result["train_n"]:,}', "N": f'{all_games["decisions"]:,}', "SCORES": "".join(rows),
        "DIFF": f'{minute["models"]["clock"]["brier"] - minute["models"]["state"]["brier"]:.4f}',
        "DIFFCI": f'{-ci_high:.4f}–{-ci_low:.4f}',
        "LATEP": f'{late["models"]["state"]["mean"]:.0%}', "LATEO": f'{late["observed"]:.0%}',
        "CAL": "".join(calibration_rows), "CALDOTS": "".join(calibration_dots), "ANY": f'{all_games["endpoints"]["any_return"]["events"]:,}',
        "MIN": f'{minute["events"]:,}', "MEDCLOCK": f'{median_sec//60}:{median_sec%60:02}',
        "MEDYARDS": f'{all_games["observed_returns"]["median_yards_to_goal"]:.0f}',
        "GRID": json.dumps(result["scenarios"], separators=(",", ":"), allow_nan=False),
    }
    page = (HERE / "page.html.template").read_text()
    for name, value in values.items():
        page = page.replace(f"@@{name}@@", value)
    if "@@" in page:
        raise ValueError("Unfilled page placeholder")
    (SITE / "fourth-down.html").write_text(page, encoding="utf-8")

    dependencies = (HERE.parents[1] / "requirements-models.txt").read_text().splitlines()
    replay = {name: (HERE / name).read_bytes() for name in (
        "README.md", "build_cohort.py", "forecast.py", "sources.json", "decisions.csv",
        "holdout_predictions.csv", "result.json")}
    replay["requirements.txt"] = ("\n".join(x for x in dependencies if x.split("==")[0] in
                                            {"numpy", "pandas", "scikit-learn"}) + "\n").encode()
    with zipfile.ZipFile(SITE / "fourth-down-replay.zip", "w") as package:
        for name, contents in sorted(replay.items()):
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            package.writestr(info, contents)


if __name__ == "__main__":
    write_study_page()
