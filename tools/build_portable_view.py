"""Build the offline device exhibit from the input CSV, question and fitted result."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "labs/your_question"


def build(receipt_path=LAB / "equipment-comparison.json"):
    csv_bytes = (LAB / "equipment.csv").read_bytes()
    question_bytes = (LAB / "question.json").read_bytes()
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    question = json.loads(question_bytes)
    if (receipt["kind"] != "matched_survival_comparison"
            or receipt["input_sha256"] != hashlib.sha256(csv_bytes).hexdigest()
            or receipt["config_sha256"] != hashlib.sha256(question_bytes).hexdigest()):
        raise ValueError("The fitted receipt does not match the bundled device inputs.")
    if receipt["contract"] != question:
        raise ValueError("The reference comparison uses a different study definition.")
    result = {
        "csv": csv_bytes.decode("utf-8"),
        "question": question,
        "source_sha256": receipt["input_sha256"],
        "fit_sha256": hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
        "cohort": receipt["cohort"],
        "models": receipt["models"],
        "fold_count": len(receipt["folds"]),
    }
    return "window.SurvivalPortable = " + json.dumps(result, separators=(",", ":"), allow_nan=False) + ";\n"


if __name__ == "__main__":
    (ROOT / "docs/showcase/portable-reference.js").write_text(build(), encoding="utf-8")
