from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from pivot.data_ingestion.etl import build_student_state, load_raw_tables, validate_raw_tables
from pivot.predictors.types import SectionContext
from pivot.social.context import build_section_contexts_for_student
from pivot.social.graph import build_section_entities, build_student_relationships, enrich_section_signals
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


def _relationship_build_check() -> CheckResult:
    students = _load_students()
    relationships = build_student_relationships(students)
    relation = relationships.get(tuple(sorted(("S1001", "S1002"))))
    passed = relation is not None and relation.declared_friend and relation.weight > 1.0
    return CheckResult(
        name="relationship_weighting",
        passed=passed,
        details=str(asdict(relation)) if relation else "missing relation",
    )


def _section_entity_check() -> CheckResult:
    students = _load_students()
    sections = build_section_entities(students)
    section = sections.get("2025FA-PHY2048-02")
    passed = section is not None and "S1002" in section.enrolled_student_ids
    return CheckResult(
        name="section_entity_membership",
        passed=passed,
        details=str(asdict(section)) if section else "missing section",
    )


def _social_signal_check() -> CheckResult:
    students = _load_students()
    relationships = build_student_relationships(students)
    sections = build_section_entities(students)
    s1001 = next(student for student in students if student.student_id == "S1001")
    signals = enrich_section_signals(s1001, relationships, sections)
    signal = signals.get("2025FA-PHY2048-02")
    passed = signal is not None and "S1002" in signal.friend_ids and signal.shared_pathway_score > 0
    return CheckResult(
        name="social_signal_enrichment",
        passed=passed,
        details=str(asdict(signal)) if signal else "missing signal",
    )


def _section_context_enrichment_check() -> CheckResult:
    students = _load_students()
    relationships = build_student_relationships(students)
    sections = build_section_entities(students)
    s1001 = next(student for student in students if student.student_id == "S1001")
    raw = [
        SectionContext("2025FA-PHY2048-01", "PHY 2048", "2025FA", "MWF", "08:00"),
        SectionContext("2025FA-PHY2048-02", "PHY 2048", "2025FA", "TR", "11:00"),
    ]
    enriched = build_section_contexts_for_student(s1001, raw, relationships, sections)
    target = next(section for section in enriched if section.section_id == "2025FA-PHY2048-02")
    passed = target.friend_count == 1 and target.shared_pathway_score > 0 and "S1002" in target.enrolled_peer_ids
    return CheckResult(
        name="section_context_enrichment",
        passed=passed,
        details=str(asdict(target)),
    )


def main() -> None:
    qa_root = Path(__file__).resolve().parents[1]
    results_path = qa_root / "results" / "phase4_results.json"
    results = [
        _relationship_build_check(),
        _section_entity_check(),
        _social_signal_check(),
        _section_context_enrichment_check(),
    ]
    payload = {
        "phase": "phase4",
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
