from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from pivot.data_ingestion.etl import build_student_state, load_raw_tables, validate_raw_tables
from pivot.model_runtime.manifest import load_manifest
from pivot.model_runtime.registry import build_engine_from_manifest
from pivot.predictors.types import SectionContext
from pivot.twin.state import StudentTwinState


@dataclass
class CheckResult:
    name: str
    passed: bool
    details: str


def _load_students() -> dict[str, StudentTwinState]:
    fixture_dir = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
    tables = load_raw_tables(fixture_dir)
    validate_raw_tables(tables)
    students: dict[str, StudentTwinState] = {}
    for student_row in tables["students"].itertuples(index=False):
        if str(student_row.current_term) != "2025FA":
            continue
        student_id = str(student_row.student_id)
        transcript_rows = tables["transcripts"][tables["transcripts"]["student_id"] == student_id]
        enrollment_rows = tables["enrollments"][tables["enrollments"]["student_id"] == student_id]
        students[student_id] = build_student_state(pd.Series(student_row._asdict()), transcript_rows, enrollment_rows)
    return students


def _manifest_load_check() -> CheckResult:
    manifest_path = Path(__file__).resolve().parents[1] / "fixtures" / "phase6_manifest.json"
    manifest = load_manifest(manifest_path)
    passed = manifest.grade_predictor.implementation == "fixed_distribution"
    return CheckResult("manifest_load", passed, str(manifest.to_dict()))


def _engine_instantiation_check() -> CheckResult:
    manifest_path = Path(__file__).resolve().parents[1] / "fixtures" / "phase6_manifest.json"
    engine = build_engine_from_manifest(load_manifest(manifest_path))
    students = _load_students()
    student = students["S1001"]
    prediction = engine.grade_outlook(student, "COP 4600")
    passed = prediction.grade_distribution["C"] == 0.4 and "configured" in prediction.rationale[0]
    return CheckResult("engine_instantiation", passed, str(asdict(prediction)))


def _configured_retention_check() -> CheckResult:
    manifest_path = Path(__file__).resolve().parents[1] / "fixtures" / "phase6_manifest.json"
    engine = build_engine_from_manifest(load_manifest(manifest_path))
    students = _load_students()
    high = engine.retention_outlook(students["S1002"])
    low = engine.retention_outlook(students["S1001"])
    passed = high.dropout_risk == 0.6 and low.dropout_risk == 0.1
    return CheckResult("configured_retention", passed, f"S1002={high.dropout_risk}, S1001={low.dropout_risk}")


def _configured_course_policy_check() -> CheckResult:
    manifest_path = Path(__file__).resolve().parents[1] / "fixtures" / "phase6_manifest.json"
    engine = build_engine_from_manifest(load_manifest(manifest_path))
    students = _load_students()
    student = students["S1001"]
    sections = [
        SectionContext("SEC-08", "COP 4600", "2025FA", "MWF", "08:00"),
        SectionContext("SEC-11", "COP 4600", "2025FA", "TR", "11:00", enrolled_peer_ids=["S1002"], friend_count=1),
    ]
    recommendations = engine.course_recommendations(student, sections, max_recommendations=2)
    passed = recommendations[0].section_id == "SEC-11" and recommendations[0].score > recommendations[1].score
    return CheckResult("configured_course_policy", passed, str([asdict(item) for item in recommendations]))


def _invalid_manifest_check() -> CheckResult:
    manifest_path = Path(__file__).resolve().parents[1] / "fixtures" / "phase6_invalid_manifest.json"
    try:
        load_manifest(manifest_path)
    except ValueError as exc:
        return CheckResult("invalid_manifest_validation", True, str(exc))
    return CheckResult("invalid_manifest_validation", False, "invalid manifest loaded without error")


def main() -> None:
    qa_root = Path(__file__).resolve().parents[1]
    results_path = qa_root / "results" / "phase6_results.json"
    results = [
        _manifest_load_check(),
        _engine_instantiation_check(),
        _configured_retention_check(),
        _configured_course_policy_check(),
        _invalid_manifest_check(),
    ]
    payload = {
        "phase": "phase6",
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
