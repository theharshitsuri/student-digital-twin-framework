from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from pivot.activation.mapping import load_and_map_csv
from pivot.data_ingestion.schema import (
    ENROLLMENT_SCHEMA,
    SECTION_SCHEMA,
    STUDENT_SCHEMA,
    TRANSCRIPT_SCHEMA,
    validate_all_tables,
    validate_semantics,
)


REQUIRED_FILES = {
    "students": "students.csv",
    "transcripts": "transcripts.csv",
    "enrollments": "enrollments.csv",
    "sections": "sections.csv",
}


@dataclass(slots=True)
class ActivationPreflightReport:
    base_dir: str
    files_present: dict[str, bool]
    applied_aliases: dict[str, dict[str, str]]
    row_counts: dict[str, int]
    missing_value_counts: dict[str, dict[str, int]]
    passed: bool
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def run_activation_preflight(base_dir: str | Path) -> ActivationPreflightReport:
    base_path = Path(base_dir)
    files_present = {
        table_name: (base_path / filename).exists()
        for table_name, filename in REQUIRED_FILES.items()
    }

    errors: list[str] = []
    if not all(files_present.values()):
        missing = [filename for table_name, filename in REQUIRED_FILES.items() if not files_present[table_name]]
        errors.append(f"missing required files: {missing}")
        return ActivationPreflightReport(
            base_dir=str(base_path),
            files_present=files_present,
            applied_aliases={},
            row_counts={},
            missing_value_counts={},
            passed=False,
            errors=errors,
        )

    mapped_tables = {}
    alias_report = {}
    row_counts = {}
    missing_value_counts = {}
    for table_name, filename in REQUIRED_FILES.items():
        frame, mapping_result = load_and_map_csv(base_path / filename, table_name)
        mapped_tables[table_name] = frame
        alias_report[table_name] = mapping_result.applied_aliases
        row_counts[table_name] = len(frame)
        missing_value_counts[table_name] = {
            str(column): int(count)
            for column, count in frame.isna().sum().to_dict().items()
            if int(count) > 0
        }

    errors.extend(
        validate_all_tables(
            (
                (mapped_tables["students"], STUDENT_SCHEMA),
                (mapped_tables["transcripts"], TRANSCRIPT_SCHEMA),
                (mapped_tables["enrollments"], ENROLLMENT_SCHEMA),
                (mapped_tables["sections"], SECTION_SCHEMA),
            )
        )
    )
    errors.extend(validate_semantics(mapped_tables))

    return ActivationPreflightReport(
        base_dir=str(base_path),
        files_present=files_present,
        applied_aliases=alias_report,
        row_counts=row_counts,
        missing_value_counts=missing_value_counts,
        passed=not errors,
        errors=errors,
    )


def main() -> None:
    template_dir = Path(__file__).resolve().parents[1] / "activation" / "templates"
    report = run_activation_preflight(template_dir)
    print(json.dumps(report.to_dict(), indent=2))


if __name__ == "__main__":
    main()
