"""Verify an exported survival-strategy run using only the Python standard library."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_json(root: Path, name: str):
    return json.loads((root / name).read_text(encoding="utf-8"))


def read_csv(root: Path, name: str):
    with (root / name).open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def verify_run(root: Path, expected_manifest_sha256: str | None = None) -> dict:
    """Verify bytes and cross-file cardinality. A trusted external digest also pins identity."""
    manifest_path = root / "artifact_manifest.json"
    digest = sha256(manifest_path)
    if expected_manifest_sha256 is not None and digest != expected_manifest_sha256.lower():
        raise ValueError("The manifest differs from the supplied SHA-256.")
    manifest = read_json(root, "artifact_manifest.json")
    if manifest.get("format") != "survival-run-manifest-v2" or not isinstance(manifest.get("files"), dict):
        raise ValueError("This release requires a v2 byte-hash manifest. A legacy path inventory cannot verify bytes.")
    paths = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link: {path.name}")
        if path.is_file() and path != manifest_path:
            paths[path.relative_to(root).as_posix()] = path
    if set(paths) != set(manifest["files"]):
        raise ValueError("The manifest and physical file inventory differ.")
    for name, path in paths.items():
        entry = manifest["files"][name]
        if path.stat().st_size != entry["size_bytes"] or sha256(path) != entry["sha256"]:
            raise ValueError(f"Evidence hash or size differs: {name}")

    meta = read_json(root, "run_metadata.json")
    state = read_json(root, "run_state.json")
    if state.get("state") != "COMPLETE" or state.get("run_id") != meta["run_id"]:
        raise ValueError("Run is incomplete, failed, or has inconsistent identity.")
    checks = list(read_csv(root, "acceptance_checks.csv"))
    statuses = {row["Status"] for row in checks}
    if not statuses or not statuses.issubset({"PASS", "REVIEW"}):
        raise ValueError("Acceptance checks contain a failure or unexpected state.")
    expected_status = "PASS_WITH_REVIEW" if "REVIEW" in statuses else "PASS"
    if (meta["acceptance_status"] != expected_status or state["acceptance_status"] != expected_status
        or meta["failed_check_count"] != 0 or meta["review_check_count"] != sum(r["Status"] == "REVIEW" for r in checks)):
        raise ValueError("The acceptance receipt disagrees with its checks.")
    for field, name in (("configuration_sha256", "framework_config.json"), ("scenario_definitions_sha256", "scenario_definitions.json")):
        if meta[field] != manifest["files"][name]["sha256"]:
            raise ValueError(f"Metadata and manifest disagree on {name}")
    cfg = read_json(root, "framework_config.json")
    required = {
        "Survival_Strategy_Deck.pptx", "Technical_Model_Evidence.pdf",
        "model_summary.csv", "cross_validated_predictions.csv", "cross_validation_results.csv",
        "calibration_metrics.csv", "input_validation.csv", "reproducibility_checks.csv",
        "charts/persona_kaplan_meier.png", "charts/risk_tier_kaplan_meier.png",
        "charts/baseline_vs_scenario_survival.png", "charts/scenario_hazard_reduction.png",
        "charts/calibration_at_horizons.png", "charts/ph_assumption_diagnostics.png",
    }
    if cfg["save_input_snapshot"]:
        required.add("input_snapshot.csv")
    if not required.issubset(paths):
        raise ValueError(f"Required evidence is missing: {sorted(required.difference(paths))}")
    id_col = cfg["id_col"]
    scenario_order = [row["name"] for row in read_json(root, "scenario_definitions.json")]
    names = set(scenario_order)
    summary = list(read_csv(root, "scenario_results.csv"))
    summary_names = [row["Scenario_Name"] for row in summary]
    if (not names or len(names) != len(scenario_order) or len(names) != len(summary_names)
        or names != set(summary_names) or meta["scenario_names"] != scenario_order):
        raise ValueError("Configured scenarios, summary and receipt do not match.")
    target_rows = [row[id_col] for row in read_csv(root, "target_cohort.csv")]
    targets = set(target_rows)
    if (not targets or "" in targets or len(targets) != len(target_rows)
        or len(targets) != meta["target_cohort_count"] or len(targets) != meta["capacity_realized"]
        or any(int(row["Target_Cohort_Count"]) != len(targets) for row in summary)):
        raise ValueError("Target IDs or recorded cohort counts do not reconcile.")
    if meta["row_count"] < len(targets) or not math.isclose(meta["realized_target_share"], len(targets) / meta["row_count"]):
        raise ValueError("Recorded target coverage does not reconcile.")
    seen = set()
    for row in read_csv(root, "scenario_target_scores.csv"):
        key = (row["Scenario_Name"], row[id_col])
        if key in seen or key[0] not in names or key[1] not in targets:
            raise ValueError("Duplicate or unexpected (scenario, target) score.")
        seen.add(key)
    if len(seen) != len(names) * len(targets):
        raise ValueError("Missing (scenario, target) score rows.")
    return {"verified": True, "acceptance_status": expected_status, "manifest_sha256": digest,
            "file_count": len(paths), "scenario_count": len(names), "target_count": len(targets),
            "scenario_target_rows": len(seen)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("--manifest-sha256", help="Optional trusted digest from a separate receipt.")
    args = parser.parse_args()
    try:
        result = verify_run(args.run_directory, args.manifest_sha256)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Verification failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
