from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from pivot.activation.mapping import apply_column_aliases
from pivot.activation.preflight import run_activation_preflight
from pivot.data_ingestion.schema import load_csv


@dataclass
class CheckResult:
    name: str
    passed: bool
    details: str


def _alias_mapping_check() -> CheckResult:
    fixture_dir = Path(__file__).resolve().parents[2] / "qa" / "fixtures" / "phase5_aliases"
    students = load_csv(fixture_dir / "students.csv")
    mapped, result = apply_column_aliases(students, "students")
    passed = "student_id" in mapped.columns and "current_term" in mapped.columns and bool(result.applied_aliases)
    return CheckResult("alias_mapping", passed, str(result.applied_aliases))


def _preflight_pass_check() -> CheckResult:
    fixture_dir = Path(__file__).resolve().parents[2] / "qa" / "fixtures" / "phase5_aliases"
    report = run_activation_preflight(fixture_dir)
    passed = report.passed and all(report.files_present.values())
    return CheckResult("preflight_pass", passed, str(report.to_dict()))


def _missing_file_check() -> CheckResult:
    fixture_dir = Path(__file__).resolve().parents[2] / "qa" / "fixtures" / "phase5_missing_file"
    report = run_activation_preflight(fixture_dir)
    passed = not report.passed and any("missing required files" in error for error in report.errors)
    return CheckResult("missing_file_detection", passed, str(report.errors))


def main() -> None:
    qa_root = Path(__file__).resolve().parents[1]
    results_path = qa_root / "results" / "phase5_results.json"
    results = [
        _alias_mapping_check(),
        _preflight_pass_check(),
        _missing_file_check(),
    ]
    payload = {
        "phase": "phase5",
        "passed": all(result.passed for result in results),
        "results": [asdict(result) for result in results],
    }
    results_path.write_text(json.dumps(payload, indent=2))
    for result in results:
        prefix = "PASS" if result.passed else "FAIL"
        print(f"[{prefix}] {result.name}: {result.details}")
    print(f"\nOverall status: {'PASS' if payload['passed'] else 'FAIL'}")
    print(f"Results written to: {results_path}")
    if not payload["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
