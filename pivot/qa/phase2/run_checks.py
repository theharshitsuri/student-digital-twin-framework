from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from pivot.data_ingestion.etl import build_student_state, load_raw_tables, validate_raw_tables
from pivot.orchestration.decision_engine import TwinDecisionEngine
from pivot.policies.placeholders import HeuristicCourseChoicePolicy
from pivot.predictors.placeholders import RuleBasedGradePredictor, RuleBasedRetentionPredictor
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
        students[student_id] = build_student_state(
            pd.Series(student_row._asdict()),
            transcript_rows,
            enrollment_rows,
        )
    return students


def _engine() -> TwinDecisionEngine:
    return TwinDecisionEngine(
        grade_predictor=RuleBasedGradePredictor(),
        retention_predictor=RuleBasedRetentionPredictor(),
        course_choice_policy=HeuristicCourseChoicePolicy(),
    )


def _grade_distribution_check() -> CheckResult:
    students = _load_students()
    student = students["S1001"]
    engine = _engine()
    section = SectionContext(
        section_id="QA-OS-01",
        course_code="COP 4600",
        term_code="2025FA",
        meeting_pattern="MWF",
        start_time="08:00",
    )
    prediction = engine.grade_outlook(student, "COP 4600", section)
    total = round(sum(prediction.grade_distribution.values()), 6)
    valid_grades = set(prediction.grade_distribution) == {"A", "B", "C", "D", "F"}
    passed = abs(total - 1.0) < 0.00001 and valid_grades and 0.0 <= prediction.expected_grade_points <= 4.0
    return CheckResult(
        name="grade_distribution_contract",
        passed=passed,
        details=f"distribution_sum={total}, expected_grade_points={prediction.expected_grade_points}",
    )


def _morning_penalty_check() -> CheckResult:
    students = _load_students()
    student = students["S1001"]
    engine = _engine()
    early = SectionContext("QA-ALG-08", "COT 4400", "2025FA", "MWF", "08:00")
    later = SectionContext("QA-ALG-11", "COT 4400", "2025FA", "MWF", "11:00")
    early_pred = engine.grade_outlook(student, "COT 4400", early)
    later_pred = engine.grade_outlook(student, "COT 4400", later)
    passed = later_pred.expected_grade_points > early_pred.expected_grade_points
    return CheckResult(
        name="morning_penalty_response",
        passed=passed,
        details=f"early={early_pred.expected_grade_points}, later={later_pred.expected_grade_points}",
    )


def _retention_bounds_check() -> CheckResult:
    students = _load_students()
    engine = _engine()
    moderate = engine.retention_outlook(students["S1002"])
    held = engine.retention_outlook(students["S1003"])
    passed = (
        0.0 <= moderate.dropout_risk <= 1.0
        and 0.0 <= held.dropout_risk <= 1.0
        and held.dropout_risk > moderate.dropout_risk
    )
    return CheckResult(
        name="retention_bounds_and_signal",
        passed=passed,
        details=f"S1002 risk={moderate.dropout_risk}, S1003 risk={held.dropout_risk}",
    )


def _course_policy_check() -> CheckResult:
    students = _load_students()
    student = students["S1001"]
    engine = _engine()
    sections = [
        SectionContext("SEC-08", "COP 4600", "2025FA", "MWF", "08:00"),
        SectionContext("SEC-11", "COP 4600", "2025FA", "TR", "11:00", enrolled_peer_ids=["S1002"]),
        SectionContext("SEC-COMP", "COP 3514", "2025FA", "TR", "13:00"),
    ]
    recommendations = engine.course_recommendations(student, sections, max_recommendations=5)
    passed = (
        len(recommendations) == 2
        and all(rec.course_code != "COP 3514" for rec in recommendations)
        and recommendations[0].section_id == "SEC-11"
        and recommendations[0].score > recommendations[1].score
    )
    return CheckResult(
        name="course_policy_ranking_and_exclusion",
        passed=passed,
        details=f"returned={[{'course': rec.course_code, 'section': rec.section_id, 'score': rec.score} for rec in recommendations]}",
    )


def main() -> None:
    qa_root = Path(__file__).resolve().parents[1]
    results_path = qa_root / "results" / "phase2_results.json"

    results = [
        _grade_distribution_check(),
        _morning_penalty_check(),
        _retention_bounds_check(),
        _course_policy_check(),
    ]

    payload = {
        "phase": "phase2",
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
