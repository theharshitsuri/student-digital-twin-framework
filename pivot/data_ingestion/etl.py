from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

import pandas as pd

from pivot.data_ingestion.schema import (
    ENROLLMENT_SCHEMA,
    SECTION_SCHEMA,
    STUDENT_SCHEMA,
    TRANSCRIPT_SCHEMA,
    load_csv,
    validate_all_tables,
    validate_semantics,
)
from pivot.data_ingestion.term_utils import academic_year_label, compare_terms, next_term, previous_term, term_sort_key
from pivot.twin.state import (
    BehavioralProfile,
    CourseAttempt,
    EnrollmentRecord,
    StudentTwinState,
    infer_academic_level,
    is_in_progress_grade,
    is_passing_grade,
)


GRADE_POINTS = {
    "A": 4.0,
    "B": 3.0,
    "C": 2.0,
    "D": 1.0,
    "F": 0.0,
}


class DataValidationError(Exception):
    """Raised when raw institutional-style input files fail schema checks."""


def _normalize_optional_list(value: Any) -> list[str]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return []
        return [item.strip() for item in stripped.split("|") if item.strip()]
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def _filter_through_term(frame: pd.DataFrame, column: str, as_of_term: str) -> pd.DataFrame:
    try:
        target_key = term_sort_key(as_of_term)
        sort_keys = frame[column].map(term_sort_key)
    except ValueError as exc:
        raise DataValidationError(str(exc)) from exc
    return frame[sort_keys <= target_key].copy()


def _sort_by_term(frame: pd.DataFrame, term_column: str, extra_columns: list[str] | None = None) -> pd.DataFrame:
    """Sort a frame using academic term order rather than plain string order."""
    ordered = frame.copy()
    ordered["_term_sort"] = ordered[term_column].map(term_sort_key)
    ordered["_term_year"] = ordered["_term_sort"].map(lambda item: item[0])
    ordered["_term_season"] = ordered["_term_sort"].map(lambda item: item[1])
    sort_columns = ["_term_year", "_term_season"]
    if extra_columns:
        sort_columns.extend(extra_columns)
    ordered = ordered.sort_values(by=sort_columns).drop(columns=["_term_sort", "_term_year", "_term_season"])
    return ordered


def _derive_gpa(transcript_rows: pd.DataFrame) -> float:
    graded = transcript_rows[transcript_rows["grade"].isin(GRADE_POINTS)]
    if graded.empty:
        return 0.0
    total_points = 0.0
    total_credits = 0.0
    for row in graded.itertuples(index=False):
        total_points += GRADE_POINTS[row.grade] * float(row.credits)
        total_credits += float(row.credits)
    if total_credits == 0:
        return 0.0
    return round(total_points / total_credits, 3)


def _derive_completed_courses(transcript_rows: pd.DataFrame) -> list[str]:
    completed = transcript_rows[transcript_rows["grade"].map(is_passing_grade)]["course_code"].unique()
    return sorted(str(course) for course in completed)


def _derive_in_progress_courses(transcript_rows: pd.DataFrame, current_term: str) -> list[str]:
    in_progress = transcript_rows[
        (transcript_rows["term_code"].astype(str) == current_term)
        & (transcript_rows["grade"].astype(str).map(is_in_progress_grade))
    ]["course_code"].unique()
    return sorted(str(course) for course in in_progress)


def build_student_state(
    student_row: pd.Series,
    transcript_rows: pd.DataFrame,
    enrollment_rows: pd.DataFrame,
) -> StudentTwinState:
    transcript = [
        CourseAttempt(
            student_id=str(row.student_id),
            term_code=str(row.term_code),
            course_code=str(row.course_code),
            grade=str(row.grade),
            credits=float(row.credits),
            section_id=str(row.section_id) if hasattr(row, "section_id") and pd.notna(row.section_id) else None,
            attempt_number=int(row.attempt_number) if hasattr(row, "attempt_number") and pd.notna(row.attempt_number) else 1,
        )
        for row in transcript_rows.itertuples(index=False)
    ]

    enrollment_history = [
        EnrollmentRecord(
            student_id=str(row.student_id),
            term_code=str(row.term_code),
            status=str(row.status),
            credits_attempted=float(row.credits_attempted),
            credits_earned=float(row.credits_earned),
        )
        for row in enrollment_rows.itertuples(index=False)
    ]

    credits_completed = round(sum(record.credits_earned for record in enrollment_history), 2)
    credits_attempted = round(sum(record.credits_attempted for record in enrollment_history), 2)
    current_term = str(student_row.current_term)
    in_progress_courses = _derive_in_progress_courses(transcript_rows, current_term)
    active_enrollments = in_progress_courses.copy()

    return StudentTwinState(
        student_id=str(student_row.student_id),
        cohort_term=str(student_row.cohort_term),
        current_term=current_term,
        program_code=str(student_row.program_code),
        academic_level=infer_academic_level(credits_completed),
        status=str(student_row.status),
        gpa=_derive_gpa(transcript_rows),
        credits_completed=credits_completed,
        credits_attempted=credits_attempted,
        completed_courses=_derive_completed_courses(transcript_rows),
        active_enrollments=active_enrollments,
        in_progress_courses=in_progress_courses,
        transcript=transcript,
        enrollment_history=enrollment_history,
        behavioral_profile=BehavioralProfile(
            morning_aversion=float(student_row.get("morning_aversion", 0.0) or 0.0),
            workload_preference=float(student_row.get("workload_preference", 0.0) or 0.0),
            peer_influence_susceptibility=float(student_row.get("peer_influence_susceptibility", 0.0) or 0.0),
            schedule_compactness_preference=float(student_row.get("schedule_compactness_preference", 0.0) or 0.0),
            risk_tolerance=float(student_row.get("risk_tolerance", 0.0) or 0.0),
            bottleneck_avoidance=float(student_row.get("bottleneck_avoidance", 0.0) or 0.0),
        ),
        declared_friends=_normalize_optional_list(student_row.get("declared_friends")),
        holds=_normalize_optional_list(student_row.get("holds")),
        metadata={
            "admission_path": student_row.get("admission_path", "unknown"),
            "math_placement": student_row.get("math_placement", "unknown"),
            "snapshot_semantics": {
                "completed_courses_include_grades": ["A", "B", "C", "D"],
                "active_enrollments_include_grades": ["IP"],
            },
        },
    )


def load_raw_tables(base_dir: str | Path) -> dict[str, pd.DataFrame]:
    base_path = Path(base_dir)
    return {
        "students": load_csv(base_path / "students.csv"),
        "transcripts": load_csv(base_path / "transcripts.csv"),
        "enrollments": load_csv(base_path / "enrollments.csv"),
        "sections": load_csv(base_path / "sections.csv"),
    }


def validate_raw_tables(tables: dict[str, pd.DataFrame]) -> None:
    errors = validate_all_tables(
        (
            (tables["students"], STUDENT_SCHEMA),
            (tables["transcripts"], TRANSCRIPT_SCHEMA),
            (tables["enrollments"], ENROLLMENT_SCHEMA),
            (tables["sections"], SECTION_SCHEMA),
        )
    )
    errors.extend(validate_semantics(tables))
    if errors:
        raise DataValidationError("; ".join(errors))


def build_snapshot(base_dir: str | Path, as_of_term: str) -> dict[str, Any]:
    tables = load_raw_tables(base_dir)
    validate_raw_tables(tables)

    students = tables["students"].copy()
    transcripts = tables["transcripts"].copy()
    enrollments = tables["enrollments"].copy()

    transcripts = _filter_through_term(transcripts, "term_code", as_of_term)
    enrollments = _filter_through_term(enrollments, "term_code", as_of_term)
    students = students[students["current_term"] == as_of_term]

    student_states: list[StudentTwinState] = []
    for student_row in students.itertuples(index=False):
        student_id = str(student_row.student_id)
        student_transcript = _sort_by_term(
            transcripts[transcripts["student_id"] == student_id],
            "term_code",
            ["course_code"],
        )
        student_enrollments = _sort_by_term(
            enrollments[enrollments["student_id"] == student_id],
            "term_code",
        )
        student_states.append(
            build_student_state(
                pd.Series(asdict(student_row) if hasattr(student_row, "__dict__") else student_row._asdict()),
                student_transcript,
                student_enrollments,
            )
        )

    return {
        "as_of_term": as_of_term,
        "previous_term": previous_term(as_of_term),
        "next_term": next_term(as_of_term),
        "academic_year": academic_year_label(as_of_term),
        "student_count": len(student_states),
        "snapshot_semantics": {
            "completed_courses": "Courses with passing grades A/B/C/D through the as_of_term",
            "active_enrollments": "Courses in the as_of_term marked with IP",
            "transcript_scope": "All attempts through and including the as_of_term",
            "enrollment_scope": "All term enrollment rows through and including the as_of_term",
        },
        "students": [student.to_dict() for student in student_states],
    }
