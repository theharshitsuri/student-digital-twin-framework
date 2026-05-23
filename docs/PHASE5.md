# Phase 5: Real-Data Activation Readiness

## Objective

Make the system operationally ready for the day real institutional data becomes available.

This phase is not about training models yet. It is about making activation predictable and safe.

## What was added

### Mapping utilities

The system now supports column-alias mapping so real files do not have to match the canonical schema perfectly on the first try.

Examples:

- `id` -> `student_id`
- `term` -> `term_code`
- `course` -> `course_code`

### Activation preflight

A preflight report now checks:

- required files exist
- column aliases can be mapped
- canonical schema requirements are satisfied
- semantic validation still passes after mapping

### Templates

Canonical CSV templates now exist for:

- students
- transcripts
- enrollments
- sections

These templates define the exact file shapes that institutional data should eventually match or map into.

## Why this phase matters

This phase turns data access into an onboarding workflow rather than a redesign.

When real data arrives, we will not start from scratch. We will:

1. map columns
2. run preflight
3. inspect the report
4. correct data issues
5. load the snapshot into the twin
