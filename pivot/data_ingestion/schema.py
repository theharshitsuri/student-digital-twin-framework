from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd

from pivot.data_ingestion.term_utils import parse_term_code


@dataclass(frozen=True)
class TableSchema:
    name: str
    required_columns: tuple[str, ...]

    def validate(self, frame: pd.DataFrame) -> list[str]:
        errors: list[str] = []
        missing = [column for column in self.required_columns if column not in frame.columns]
        if missing:
            errors.append(f"{self.name}: missing required columns {missing}")
        return errors


VALID_GRADES = {"A", "B", "C", "D", "F", "W", "IP"}
VALID_STUDENT_STATUSES = {"active", "graduated", "stopout", "dropped", "withdrawn"}
VALID_ENROLLMENT_STATUSES = {"active", "graduated", "stopout", "dropped", "withdrawn"}
BEHAVIORAL_COLUMNS = (
    "morning_aversion",
    "workload_preference",
    "peer_influence_susceptibility",
    "schedule_compactness_preference",
    "risk_tolerance",
    "bottleneck_avoidance",
)


STUDENT_SCHEMA = TableSchema(
    name="students",
    required_columns=(
        "student_id",
        "cohort_term",
        "program_code",
        "current_term",
        "status",
    ),
)

TRANSCRIPT_SCHEMA = TableSchema(
    name="transcripts",
    required_columns=(
        "student_id",
        "term_code",
        "course_code",
        "grade",
        "credits",
    ),
)

ENROLLMENT_SCHEMA = TableSchema(
    name="enrollments",
    required_columns=(
        "student_id",
        "term_code",
        "status",
        "credits_attempted",
        "credits_earned",
    ),
)

SECTION_SCHEMA = TableSchema(
    name="sections",
    required_columns=(
        "term_code",
        "section_id",
        "course_code",
        "meeting_pattern",
        "start_time",
    ),
)


def load_csv(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path)


def validate_table(frame: pd.DataFrame, schema: TableSchema) -> list[str]:
    return schema.validate(frame)


def validate_all_tables(tables: Iterable[tuple[pd.DataFrame, TableSchema]]) -> list[str]:
    errors: list[str] = []
    for frame, schema in tables:
        errors.extend(validate_table(frame, schema))
    return errors


def _validate_term_codes(frame: pd.DataFrame, schema_name: str, column: str) -> list[str]:
    errors: list[str] = []
    for index, term_code in frame[column].dropna().items():
        try:
            parse_term_code(str(term_code))
        except (TypeError, ValueError) as exc:
            errors.append(f"{schema_name}: row {index} has invalid {column} '{term_code}' ({exc})")
    return errors


def _validate_duplicate_rows(frame: pd.DataFrame, schema_name: str, subset: list[str]) -> list[str]:
    duplicates = frame[frame.duplicated(subset=subset, keep=False)]
    if duplicates.empty:
        return []
    return [f"{schema_name}: duplicate rows found for key {subset}"]


def validate_semantics(tables: dict[str, pd.DataFrame]) -> list[str]:
    errors: list[str] = []

    students = tables["students"]
    transcripts = tables["transcripts"]
    enrollments = tables["enrollments"]
    sections = tables["sections"]

    errors.extend(_validate_term_codes(students, "students", "cohort_term"))
    errors.extend(_validate_term_codes(students, "students", "current_term"))
    errors.extend(_validate_term_codes(transcripts, "transcripts", "term_code"))
    errors.extend(_validate_term_codes(enrollments, "enrollments", "term_code"))
    errors.extend(_validate_term_codes(sections, "sections", "term_code"))

    errors.extend(_validate_duplicate_rows(students, "students", ["student_id", "current_term"]))
    errors.extend(
        _validate_duplicate_rows(
            transcripts,
            "transcripts",
            ["student_id", "term_code", "course_code", "attempt_number"] if "attempt_number" in transcripts.columns else ["student_id", "term_code", "course_code"],
        )
    )
    errors.extend(_validate_duplicate_rows(enrollments, "enrollments", ["student_id", "term_code"]))
    errors.extend(_validate_duplicate_rows(sections, "sections", ["term_code", "section_id"]))

    if "grade" in transcripts.columns:
        invalid = transcripts.loc[~transcripts["grade"].astype(str).isin(VALID_GRADES), "grade"]
        if not invalid.empty:
            errors.append(f"transcripts: invalid grades present {sorted(set(invalid.astype(str)))}")

    if "status" in students.columns:
        invalid = students.loc[~students["status"].astype(str).isin(VALID_STUDENT_STATUSES), "status"]
        if not invalid.empty:
            errors.append(f"students: invalid status values {sorted(set(invalid.astype(str)))}")

    if "status" in enrollments.columns:
        invalid = enrollments.loc[~enrollments["status"].astype(str).isin(VALID_ENROLLMENT_STATUSES), "status"]
        if not invalid.empty:
            errors.append(f"enrollments: invalid status values {sorted(set(invalid.astype(str)))}")

    for index, row in students.iterrows():
        try:
            if parse_term_code(str(row["current_term"])) < parse_term_code(str(row["cohort_term"])):
                errors.append(f"students: row {index} has current_term before cohort_term")
        except (TypeError, ValueError):
            # Term-specific errors are already handled above.
            pass

    if "credits" in transcripts.columns:
        invalid = transcripts.loc[pd.to_numeric(transcripts["credits"], errors="coerce").isna() | (pd.to_numeric(transcripts["credits"], errors="coerce") < 0), "credits"]
        if not invalid.empty:
            errors.append("transcripts: credits must be numeric and non-negative")

    if {"credits_attempted", "credits_earned"}.issubset(enrollments.columns):
        attempted = pd.to_numeric(enrollments["credits_attempted"], errors="coerce")
        earned = pd.to_numeric(enrollments["credits_earned"], errors="coerce")
        if attempted.isna().any() or (attempted < 0).any():
            errors.append("enrollments: credits_attempted must be numeric and non-negative")
        if earned.isna().any() or (earned < 0).any():
            errors.append("enrollments: credits_earned must be numeric and non-negative")
        if (earned > attempted).any():
            errors.append("enrollments: credits_earned cannot exceed credits_attempted")

    if "start_time" in sections.columns:
        invalid_time = sections.loc[
            ~sections["start_time"].astype(str).str.match(r"^\d{2}:\d{2}$", na=False),
            "start_time",
        ]
        if not invalid_time.empty:
            errors.append(f"sections: invalid start_time values {sorted(set(invalid_time.astype(str)))}")

    if "capacity" in sections.columns:
        capacities = pd.to_numeric(sections["capacity"], errors="coerce")
        if capacities.isna().any() or (capacities <= 0).any():
            errors.append("sections: capacity must be numeric and positive when provided")

    for column in BEHAVIORAL_COLUMNS:
        if column in students.columns:
            values = pd.to_numeric(students[column], errors="coerce")
            if values.isna().any():
                errors.append(f"students: {column} must be numeric when provided")
            elif ((values < 0) | (values > 1)).any():
                errors.append(f"students: {column} must be between 0 and 1 when provided")

    student_ids = set(students["student_id"].astype(str))
    transcript_student_ids = set(transcripts["student_id"].astype(str))
    enrollment_student_ids = set(enrollments["student_id"].astype(str))

    missing_from_students = sorted(transcript_student_ids - student_ids)
    if missing_from_students:
        errors.append(f"transcripts: unknown student_id values {missing_from_students}")

    missing_from_students = sorted(enrollment_student_ids - student_ids)
    if missing_from_students:
        errors.append(f"enrollments: unknown student_id values {missing_from_students}")

    if {"term_code", "section_id"}.issubset(transcripts.columns) and {"term_code", "section_id"}.issubset(sections.columns):
        valid_sections = set(zip(sections["term_code"].astype(str), sections["section_id"].astype(str)))
        referenced = transcripts.dropna(subset=["section_id"])[["term_code", "section_id"]]
        missing_sections = sorted(
            set(zip(referenced["term_code"].astype(str), referenced["section_id"].astype(str))) - valid_sections
        )
        if missing_sections:
            errors.append(f"transcripts: references unknown section assignments {missing_sections}")

    return errors
