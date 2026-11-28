"""Summarize the pilot roster at two sourced observation cutoffs."""
import argparse
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "your_question"))
from run_question import estimate

CONTRACT = {
    "question": "How many episodes pass before a living Dexter pilot regular’s death is first confirmed in the original series?",
    "entry": "Opening of the pilot, among credited pilot series regulars alive in its present-day storyline.",
    "event": "The original-series episode first confirms that the fictional character has died, from any cause.",
    "censor": "The character is seen alive in the cutoff episode and an in-story death has yet to be confirmed.",
    "unit": "episodes", "horizon": 48, "id_col": "character_id", "duration_col": "episodes_observed",
    "event_col": "death_confirmed", "predictors": [],
}


def build_cohort(roster, sources, cutoff):
    if cutoff not in (95, 96):
        raise ValueError("Documented live observations are available for episode 95 and 96 cutoffs.")
    ids = [row["character_id"] for row in roster]
    if len(ids) != 7 or len(set(ids)) != len(ids):
        raise ValueError("Expected all seven distinct characters in the pilot regular credits.")
    rows = []
    for row in roster:
        if row["final_source"] not in sources:
            raise ValueError("Every roster entry requires documentary evidence.")
        if row["entry_status"] == "prior_death" and row["final_status"] == "excluded":
            continue
        if row["entry_status"] != "alive" or row["final_status"] not in ("alive", "death"):
            raise ValueError("Unsupported character state.")
        season, episode = int(row["season"]), int(row["episode"])
        if not (1 <= season <= 8 and 1 <= episode <= 12):
            raise ValueError("Episode falls outside the original series.")
        t = 12 * (season - 1) + episode
        if row["final_status"] == "alive" and t != 96:
            raise ValueError("A finale censor requires a positive observation in the finale.")
        if cutoff == 95 and t > cutoff and row["episode95_source"] != "penultimate":
            raise ValueError("Missing episode 95 observation for an administratively censored character.")
        if row["episode95_source"] not in sources:
            raise ValueError("Missing evidence for the episode 95 outcome.")
        rows.append({"character_id": row["character_id"], "episodes_observed": min(t, cutoff),
                     "death_confirmed": int(row["final_status"] == "death" and t <= cutoff)})
    return rows


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def build(output):
    with (HERE / "roster.csv").open(encoding="utf-8", newline="") as file:
        roster = list(csv.DictReader(file))
    sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    output.mkdir(parents=True, exist_ok=True)
    cohorts = {}
    for cutoff, name in ((96, "cohort.csv"), (95, "cohort-episode-95.csv")):
        records = build_cohort(roster, sources, cutoff)
        cohorts[cutoff] = records
        with (output / name).open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=tuple(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    curve, summary = estimate(cohorts[96], CONTRACT)
    events_at_48 = sum(row["death_confirmed"] and row["episodes_observed"] <= 48 for row in cohorts[96])
    denominator_example = (f"By episode 48, {events_at_48} of the {summary['events']} characters whose deaths the full series confirms "
                           f"had reached the event ({events_at_48/summary['events']:.0%}). That same count among all {summary['records']} "
                           f"eligible at entry is {events_at_48/summary['records']:.0%}. "
                           "The first question describes timing within an eventual-outcome group selected using the finale. "
                           "The second describes the original pilot cohort.")
    exhibit = {
        "title": "Follow the pilot cast of Dexter",
        "question": CONTRACT["question"],
        "intro": "Set the roster when the pilot begins. Then follow those characters through eight seasons. The study uses episode order to show how the starting group, the evidence available to viewers and the choice of ending point shape a survival curve.",
        "entry": CONTRACT["entry"], "event": CONTRACT["event"], "censor": CONTRACT["censor"],
        "unit": "Numbered original-series episodes", "cutoff": "Season 8, episode 12 · September 22, 2013",
        "metrics": [
            {"label": "Pilot series regulars", "value": str(len(roster)), "detail": "Credited in the network’s pilot roster."},
            {"label": "Eligible characters", "value": str(summary["records"]), "detail": "Alive in the pilot’s present-day storyline."},
            {"label": "Original-series episodes", "value": "96", "detail": "Eight seasons, each with 12 numbered episodes."},
        ],
        "chart": {"title": "Share of the pilot cohort without a confirmed death", "x_label": "Episodes observed from the pilot",
                  "y_label": "Share event-free", "series": [{"name": "Original-series pilot cohort",
                    "points": [[0, 1.0]] + [[r["time"], round(r["event_free"], 12)] for r in curve]}]},
        "anonymous_comparison": denominator_example,
        "case": {"title": "What changes between the penultimate episode and the finale?",
                 "text": "Debra Morgan is alive in episode 95. The episode 95 file closes her row there. Episode 96 confirms her death and shows Dexter Morgan and Angel Batista alive. All three are in the risk set at the start of episode 96. One event and two administrative censors leave the event-free share at two of the original six.",
                 "timeline": [{"label": "Pilot · eligibility", "detail": "Seven characters are credited as regulars. Harry Morgan’s death predates the pilot’s present-day action, so six enter the cohort."},
                              {"label": "Episodes 24, 48 and 84", "detail": "The series confirms the deaths of James Doakes, Rita Bennett and Maria LaGuerta, respectively."},
                              {"label": "Episode 95 · penultimate cutoff", "detail": "Debra Morgan, Dexter Morgan and Angel Batista are observed alive. All three are censored if viewing ends here."},
                              {"label": "Episode 96 · original-series cutoff", "detail": "One more death is confirmed. The two characters observed alive contribute the full 96 episodes."}]},
        "limitations": ["Episode numbers measure when a viewer can confirm an event. The clock starts immediately before episode one and advances by one per episode watched.",
                        "The cohort describes six fictional characters in one scripted story. Its curve supports no inference about other characters, real people or future series.",
                        "Later guest appearances and flashbacks need story context. A missing screen appearance supplies no evidence of death. The follow-up ends with the original series."],
        "sources": [sources[key] for key in ("roster", "catalog", "guide", "outcomes", "finale", "penultimate")],
    }
    write_json(output / "question.json", CONTRACT)
    write_json(output / "exhibit.json", exhibit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE)
    build(parser.parse_args().output)
