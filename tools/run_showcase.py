"""Run one portfolio study from any working directory and publish a completed result."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def artifact_summary(lab, stage):
    if lab == "MSBF":
        result = json.loads((stage / "reference-result.json").read_text(encoding="utf-8"))
        if not result or not (stage / "msbf-data.js").is_file():
            raise ValueError("The payoff reader did not produce its two required artifacts.")
        return "reference-result.json"
    if lab == "ModelComparison":
        for name in ("reference-result.json", "run-evidence.json"):
            if not json.loads((stage / name).read_text(encoding="utf-8")):
                raise ValueError(f"Empty comparison output: {name}")
        if not (stage / "reference-result.js").is_file():
            raise ValueError("Missing comparison viewer data.")
        return "reference-result.json"
    files = list(stage.rglob("run_metadata.json"))
    if len(files) != 1:
        raise ValueError("Expected a single completed retention run.")
    metadata = json.loads(files[0].read_text(encoding="utf-8"))
    if metadata["acceptance_status"] not in {"PASS", "PASS_WITH_REVIEW"}:
        raise ValueError(f"Analytical acceptance: {metadata['acceptance_status']}")
    subprocess.run([sys.executable, str(ROOT / "src/verify_run.py"), str(files[0].parent)], check=True)
    return str(files[0].relative_to(stage))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", choices=("YourQuestion", "MSBF", "Retention", "ModelComparison"), default="YourQuestion")
    parser.add_argument("--output-directory", required=True, type=Path)
    parser.add_argument("--records", type=int)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--config", type=Path, help="YourQuestion study definition (JSON).")
    parser.add_argument("--data", type=Path, help="YourQuestion observations (CSV).")
    fitting = parser.add_mutually_exclusive_group()
    fitting.add_argument("--fit", action="store_true", help="Also fit the native Cox model for YourQuestion.")
    fitting.add_argument("--compare-models", action="store_true", help="Compare KM, Cox, Weibull AFT and a forest at the configured horizon.")
    args = parser.parse_args()
    if args.lab != "YourQuestion" and (args.config is not None or args.data is not None or args.fit or args.compare_models):
        parser.error("--config, --data, --fit and --compare-models apply only to YourQuestion.")
    if (args.config is None) != (args.data is None):
        parser.error("Supply both --config and --data for a custom study.")
    if args.lab != "Retention" and (args.records is not None or args.seed is not None):
        parser.error("--records and --seed apply only to a fresh Retention simulation.")
    if args.records is not None and args.records < 500:
        parser.error("Retention requires at least 500 records.")
    if args.seed is not None and args.seed < 0:
        parser.error("Use a nonnegative generator seed.")
    dest = args.output_directory.expanduser().resolve()
    if dest.exists():
        parser.error(f"Choose a new output folder. Already exists: {dest}")
    if args.lab == "YourQuestion":
        # The custom adapter installs and verifies its own result directory.
        starter = ROOT / "labs/your_question"
        config = args.config.expanduser().resolve() if args.config is not None else starter / "question.json"
        data = args.data.expanduser().resolve() if args.data is not None else starter / "equipment.csv"
        program = "compare_models.py" if args.compare_models else "run_question.py"
        command = [sys.executable, str(starter / program), "--config", str(config),
                   "--data", str(data), "--output", str(dest)]
        if args.fit:
            command.append("--fit")
        # The study adapter already prints its actionable diagnostic.
        return subprocess.run(command).returncode
    dest.parent.mkdir(parents=True, exist_ok=True)
    # A distinct staging leaf allows an atomic directory rename on both Windows and Linux.
    with tempfile.TemporaryDirectory(prefix=".survival-stage-", dir=dest.parent) as temporary:
        stage = Path(temporary) / "result"
        stage.mkdir()
        if args.lab == "MSBF":
            command = [ROOT/"labs/msbf/payoff_lab.py", "--output-dir", stage]
        elif args.lab == "ModelComparison":
            command = [ROOT/"labs/retention/run_retention_lab.py", "--out-dir", stage]
        else:
            command = [ROOT/"src/survival_strategy_framework.py", "--demo", "retention",
                       "--records", str(7500 if args.records is None else args.records),
                       "--seed", str(42 if args.seed is None else args.seed),
                       "--self-test", "--output-root", stage]
        env = os.environ.copy()
        env.setdefault("MPLBACKEND", "Agg")
        for setting in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
            env[setting] = "1"
        subprocess.run([sys.executable, *map(str, command)], cwd=ROOT, env=env, check=True)
        primary = artifact_summary(args.lab, stage)
        if dest.exists():
            parser.error(f"Another run already created {dest}.")
        stage.rename(dest)
    print(f"{args.lab} complete. Inspect {dest / primary}.")


if __name__ == "__main__":
    sys.exit(main())
