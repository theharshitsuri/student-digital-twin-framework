from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from pivot.data_ingestion.etl import DataValidationError, build_snapshot
from pivot.data_ingestion.term_utils import academic_year_label, compare_terms, next_term, previous_term


@dataclass
class CheckResult:
    name: str
    passed: bool
    details: str


def _expect_success(name: str, fixture_dir: Path, as_of_term: str) -> CheckResult:
    try:
        snapshot = build_snapshot(fixture_dir, as_of_term=as_of_term)
        details = (
            f"loaded {snapshot['student_count']} students; "
            f"previous_term={snapshot['previous_term']}; next_term={snapshot['next_term']}"
        )
        return CheckResult(name=name, passed=True, details=details)
    except Exception as exc:  # pragma: no cover - intentional QA catch-all
        return CheckResult(name=name, passed=False, details=f"unexpected failure: {exc}")


def _expect_validation_failure(name: str, fixture_dir: Path, as_of_term: str, expected_substring: str) -> CheckResult:
    try:
        build_snapshot(fixture_dir, as_of_term=as_of_term)
    except DataValidationError as exc:
        message = str(exc)
        if expected_substring in message:
            return CheckResult(name=name, passed=True, details=message)
        return CheckResult(
            name=name,
            passed=False,
            details=f"validation failed, but expected substring '{expected_substring}' not found in: {message}",
        )
    except Exception as exc:  # pragma: no cover - intentional QA catch-all
        return CheckResult(name=name, passed=False, details=f"unexpected exception type: {exc}")
    return CheckResult(name=name, passed=False, details="expected validation failure, but snapshot loaded successfully")


def _term_utility_check() -> CheckResult:
    checks = [
        compare_terms("2025SP", "2025FA") == -1,
        compare_terms("2025FA", "2025SP") == 1,
        next_term("2025FA") == "2026SP",
        previous_term("2025SP") == "2024FA",
        academic_year_label("2025FA") == "2025-2026",
        academic_year_label("2025SP") == "2024-2025",
    ]
    if all(checks):
        return CheckResult(name="term_utils", passed=True, details="term comparison and calendar helpers returned expected values")
    return CheckResult(name="term_utils", passed=False, details="one or more term utility checks failed")


def main() -> None:
    qa_root = Path(__file__).resolve().parents[1]
    fixture_root = qa_root / "fixtures" / "phase1_5"
    results_path = qa_root / "results" / "phase1_5_results.json"

    results = [
        _expect_success("valid_snapshot", fixture_root / "valid_snapshot", "2025FA"),
        _term_utility_check(),
        _expect_validation_failure("invalid_term", fixture_root / "invalid_term", "2025FA", "invalid current_term"),
        _expect_validation_failure("unknown_student", fixture_root / "unknown_student", "2025FA", "unknown student_id"),
        _expect_validation_failure("missing_section", fixture_root / "missing_section", "2025FA", "unknown section assignments"),
        _expect_validation_failure("duplicate_transcript", fixture_root / "duplicate_transcript", "2025FA", "duplicate rows found"),
        _expect_validation_failure("impossible_credits", fixture_root / "impossible_credits", "2025FA", "credits_earned cannot exceed credits_attempted"),
    ]

    payload = {
        "phase": "phase1_5",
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
