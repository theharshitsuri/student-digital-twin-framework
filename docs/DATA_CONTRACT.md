# Phase 1 Data Contract

This document defines the minimum raw institutional data needed to initialize the twin.

## 1. `students.csv`

One row per student in the snapshot population.

Required:

- `student_id`
- `cohort_term`
- `program_code`
- `current_term`
- `status`

Optional but strongly recommended:

- `morning_aversion`
- `workload_preference`
- `peer_influence_susceptibility`
- `schedule_compactness_preference`
- `risk_tolerance`
- `bottleneck_avoidance`
- `declared_friends`
- `holds`
- `admission_path`
- `math_placement`

Purpose:

- defines who exists in the twin as of the requested snapshot term
- carries stable state and latent preference fields

Validation expectations:

- one row per `student_id` and `current_term`
- valid term codes only
- status must be from the approved status vocabulary

## 2. `transcripts.csv`

One row per course attempt.

Required:

- `student_id`
- `term_code`
- `course_code`
- `grade`
- `credits`

Optional:

- `section_id`
- `attempt_number`

Purpose:

- reconstructs academic history
- supports GPA derivation
- supports completed-course inference
- later becomes training data for grade and sequence models

Validation expectations:

- one row per unique course attempt
- grades must be one of `A`, `B`, `C`, `D`, `F`, `W`, or `IP`
- credits must be numeric and non-negative
- referenced students must exist in `students.csv`
- referenced sections must exist in `sections.csv` when a section id is provided

## 3. `enrollments.csv`

One row per student per term.

Required:

- `student_id`
- `term_code`
- `status`
- `credits_attempted`
- `credits_earned`

Purpose:

- reconstructs term-by-term progress
- supports retention and progress tracking
- later becomes part of dropout hazard modeling

Validation expectations:

- one row per `student_id` and `term_code`
- credits must be numeric and non-negative
- `credits_earned` cannot exceed `credits_attempted`
- referenced students must exist in `students.csv`

## 4. `sections.csv`

One row per offered section.

Required:

- `term_code`
- `section_id`
- `course_code`
- `meeting_pattern`
- `start_time`

Optional:

- `instructor`
- `capacity`

Purpose:

- introduces time-of-day and schedule structure into the data model
- later supports preference-aware course selection
- creates a bridge to peer and section-level behavior modeling

Validation expectations:

- one row per `term_code` and `section_id`
- term codes must be valid

## Term Code Convention

Term codes must use the form `YYYYSP`, `YYYYSU`, or `YYYYFA`.

Examples:

- `2025SP`
- `2025SU`
- `2025FA`

This is important because academic terms do not sort correctly as plain strings.

## Snapshot Rules

When the loader creates a snapshot for an `as_of_term`:

- all rows through that academic term are included in transcript and enrollment history
- `completed_courses` comes only from passing grades `A/B/C/D`
- `in_progress_courses` comes only from `IP` grades in the snapshot term
- `active_enrollments` currently mirrors `in_progress_courses`
