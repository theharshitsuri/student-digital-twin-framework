from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from pivot.data_ingestion.etl import build_snapshot, build_student_state, load_raw_tables, validate_raw_tables
from pivot.model_runtime.manifest import load_manifest
from pivot.model_runtime.registry import build_engine_from_manifest
from pivot.predictors.types import SectionContext
from pivot.social.context import build_section_contexts_for_student
from pivot.social.graph import build_section_entities, build_student_relationships
from pivot.twin.state import StudentTwinState


@dataclass
class CheckResult:
    name: str
    passed: bool
    details: str


def _load_students() -> list[StudentTwinState]:
    fixture_dir = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
    tables = load_raw_tables(fixture_dir)
    validate_raw_tables(tables)
    students: list[StudentTwinState] = []
    for student_row in tables["students"].itertuples(index=False):
        if str(student_row.current_term) != "2025FA":
            continue
        student_id = str(student_row.student_id)
        transcript_rows = tables["transcripts"][tables["transcripts"]["student_id"] == student_id]
        enrollment_rows = tables["enrollments"][tables["enrollments"]["student_id"] == student_id]
        students.append(build_student_state(pd.Series(student_row._asdict()), transcript_rows, enrollment_rows))
    return students


def _snapshot_ordering_check() -> CheckResult:
    fixture_dir = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
    snapshot = build_snapshot(fixture_dir, "2025FA")
    s1001 = next(student for student in snapshot["students"] if student["student_id"] == "S1001")
    term_sequence = [attempt["term_code"] for attempt in s1001["transcript"]]
    passed = term_sequence == sorted(term_sequence, key=lambda value: (int(value[:4]), {"SP": 1, "SU": 2, "FA": 3}[value[4:]]))
    return CheckResult("snapshot_term_ordering", passed, str(term_sequence))


def _end_to_end_recommendation_check() -> CheckResult:
    students = _load_students()
    student_map = {student.student_id: student for student in students}
    relationships = build_student_relationships(students)
    raw_sections = [
        SectionContext("2025FA-PHY2048-01", "PHY 2048", "2025FA", "MWF", "08:00"),
        SectionContext("2025FA-PHY2048-02", "PHY 2048", "2025FA", "TR", "11:00"),
        SectionContext("SEC-NEW-OS", "COP 4600", "2025FA", "TR", "11:00", credits=4.0),
    ]
    section_entities = build_section_entities(students, raw_sections=raw_sections)
    enriched = build_section_contexts_for_student(student_map["S1001"], raw_sections, relationships, section_entities)
    engine = build_engine_from_manifest(
        load_manifest(Path(__file__).resolve().parents[1] / "fixtures" / "phase6_manifest.json")
    )
    recommendations = engine.course_recommendations(student_map["S1001"], enriched, max_recommendations=3)
    passed = bool(recommendations) and recommendations[0].course_code == "COP 4600"
    return CheckResult("end_to_end_recommendation_flow", passed, str([asdict(item) for item in recommendations]))


def main() -> None:
    qa_root = Path(__file__).resolve().parents[1]
    results_path = qa_root / "results" / "integration_results.json"
    results = [
        _snapshot_ordering_check(),
        _end_to_end_recommendation_check(),
    ]
    payload = {
        "phase": "integration",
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
