from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import pandas as pd

from pivot.behavior.preferences import normalized_profile
from pivot.behavior.scoring import score_course_fit, score_section_fit
from pivot.data_ingestion.etl import build_student_state, load_raw_tables, validate_raw_tables
from pivot.orchestration.decision_engine import TwinDecisionEngine
from pivot.policies.placeholders import HeuristicCourseChoicePolicy
from pivot.predictors.placeholders import RuleBasedGradePredictor, RuleBasedRetentionPredictor
from pivot.predictors.types import SectionContext
from pivot.twin.state import BehavioralProfile, StudentTwinState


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


def _preference_normalization_check() -> CheckResult:
    profile = BehavioralProfile(
        morning_aversion=1.4,
        workload_preference=-0.2,
        peer_influence_susceptibility=0.5,
        schedule_compactness_preference=2.0,
        risk_tolerance=-1.0,
        bottleneck_avoidance=1.2,
    )
    normalized = normalized_profile(profile)
    passed = (
        normalized.morning_aversion == 1.0
        and normalized.workload_preference == 0.0
        and normalized.schedule_compactness_preference == 1.0
        and normalized.risk_tolerance == 0.0
        and normalized.bottleneck_avoidance == 1.0
    )
    return CheckResult(
        name="preference_normalization",
        passed=passed,
        details=str(asdict(normalized)),
    )


def _section_utility_check() -> CheckResult:
    students = _load_students()
    student = students["S1001"]
    early = SectionContext("SEC-08", "COP 4600", "2025FA", "MWF", "08:00", enrolled_peer_ids=[])
    later_with_friend = SectionContext("SEC-11", "COP 4600", "2025FA", "TR", "11:00", enrolled_peer_ids=["S1002"])
    early_score = score_section_fit(student, early)
    later_score = score_section_fit(student, later_with_friend)
    passed = later_score.total > early_score.total
    return CheckResult(
        name="section_utility_response",
        passed=passed,
        details=f"early={early_score.total}, later_with_friend={later_score.total}",
    )


def _course_utility_check() -> CheckResult:
    students = _load_students()
    avoider = students["S1001"]
    risk_taker = students["S1002"]
    bottleneck_section = SectionContext("SEC-BOT", "COP 4600", "2025FA", "TR", "11:00", credits=4.0)
    avoider_score = score_course_fit(avoider, "COP 4600", bottleneck_section)
    risk_taker_score = score_course_fit(risk_taker, "COP 4600", bottleneck_section)
    passed = risk_taker_score.total > avoider_score.total
    return CheckResult(
        name="course_utility_bottleneck_tension",
        passed=passed,
        details=f"avoider={avoider_score.total}, risk_taker={risk_taker_score.total}",
    )


def _policy_metadata_check() -> CheckResult:
    students = _load_students()
    student = students["S1001"]
    engine = _engine()
    sections = [
        SectionContext("SEC-08", "COP 4600", "2025FA", "MWF", "08:00", credits=4.0),
        SectionContext("SEC-11", "COP 4600", "2025FA", "TR", "11:00", credits=4.0, enrolled_peer_ids=["S1002"]),
    ]
    recommendations = engine.course_recommendations(student, sections, max_recommendations=2)
    metadata = recommendations[0].metadata.get("behavioral_breakdown", {}) if recommendations else {}
    passed = bool(recommendations) and "section" in metadata and "course" in metadata
    return CheckResult(
        name="policy_behavioral_breakdown",
        passed=passed,
        details=str(metadata),
    )


def main() -> None:
    qa_root = Path(__file__).resolve().parents[1]
    results_path = qa_root / "results" / "phase3_results.json"

    results = [
        _preference_normalization_check(),
        _section_utility_check(),
        _course_utility_check(),
        _policy_metadata_check(),
    ]

    payload = {
        "phase": "phase3",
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
