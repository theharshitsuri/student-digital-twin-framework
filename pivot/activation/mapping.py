from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd


DEFAULT_COLUMN_ALIASES = {
    "students": {
        "id": "student_id",
        "student_identifier": "student_id",
        "cohort": "cohort_term",
        "term": "current_term",
    },
    "transcripts": {
        "student_identifier": "student_id",
        "course": "course_code",
        "term": "term_code",
        "final_grade": "grade",
        "credit_hours": "credits",
    },
    "enrollments": {
        "student_identifier": "student_id",
        "term": "term_code",
        "attempted_credits": "credits_attempted",
        "earned_credits": "credits_earned",
    },
    "sections": {
        "term": "term_code",
        "section": "section_id",
        "course": "course_code",
        "days": "meeting_pattern",
        "time": "start_time",
    },
}


@dataclass(slots=True)
class MappingResult:
    table_name: str
    original_columns: list[str]
    mapped_columns: list[str]
    applied_aliases: dict[str, str] = field(default_factory=dict)


def apply_column_aliases(frame: pd.DataFrame, table_name: str) -> tuple[pd.DataFrame, MappingResult]:
    aliases = DEFAULT_COLUMN_ALIASES.get(table_name, {})
    rename_map = {column: aliases[column] for column in frame.columns if column in aliases}
    mapped = frame.rename(columns=rename_map).copy()
    result = MappingResult(
        table_name=table_name,
        original_columns=[str(column) for column in frame.columns],
        mapped_columns=[str(column) for column in mapped.columns],
        applied_aliases=rename_map,
    )
    return mapped, result


def load_and_map_csv(path: str | Path, table_name: str) -> tuple[pd.DataFrame, MappingResult]:
    frame = pd.read_csv(path)
    return apply_column_aliases(frame, table_name)
