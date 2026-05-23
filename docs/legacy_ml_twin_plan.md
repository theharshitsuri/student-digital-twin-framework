# ML Digital Twin — Implementation Plan

**Created:** April 10, 2026  
**Goal:** Transform the current Agent-Based Model into a Data-Driven Digital Twin

---

## Overview

We are replacing three core heuristic systems with ML models trained on real USF data:

| Component | Current (ABM) | Target (ML Twin) |
|-----------|---------------|-------------------|
| **Grade Assignment** | `random.choices()` with hardcoded weight tables | XGBoost model trained on real transcripts |
| **Dropout/Retention** | `random.random() < dropout_prob` flat check | Logistic Regression / Survival Analysis on cumulative performance |
| **Course Selection** | Hardcoded priority queue in `AdaptiveCourseSelector` | Markov chain trained on actual registration sequences |
| **Student Initialization** | Synthetic profiles from random SAT rolls | ETL pipeline ingesting real anonymized student data |

---

## BLOCKER: Data Access

**Everything below depends on getting anonymized historical USF data from your thesis chair.**

Minimum data needed:
- **Transcripts:** Student ID (anonymized), course taken, semester, grade received
- **Enrollment snapshots:** Student ID, semester, enrollment status (active/graduated/withdrawn)
- **Student profiles:** Admission term, SAT score (or similar), math placement level

Ideal: 5–10 years of data. Minimum viable: 3 years.

**Until we have this data, we can build the scaffolding (ETL pipeline, model interfaces, training scripts) but cannot train or validate anything.**

---

## Phase 1: Data Ingestion Pipeline (Weeks 1–2)

**Goal:** Build the ETL system that loads real student data and initializes the simulation.

### Tasks
- [ ] Define expected data schema (what columns, types, formats we need)
- [ ] Build CSV/SQL parser that reads anonymized transcript dumps
- [ ] Build transformer that converts raw records into `StudentAgent`-compatible profiles
- [ ] Write data validation checks (missing fields, impossible values, duplicates)
- [ ] Create a "snapshot loader" that initializes the twin at any given semester (e.g., load state as of Fall 2024)
- [ ] Test with synthetic data formatted to match expected schema (so we can develop without waiting for real data)

### Deliverables
- `data_ingestion/schema.py` — Data validation and expected format
- `data_ingestion/etl_pipeline.py` — Main ETL logic
- Synthetic test fixture matching the expected schema

---

## Phase 2: Grade Prediction Model (Weeks 3–4)

**Goal:** Replace `assign_grade()` with an ML model.

### Tasks
- [ ] Feature engineering from transcript data:
  - Prior cumulative GPA
  - Grade in prerequisite courses for this specific course
  - Current semester credit load
  - Number of times course attempted
  - Course ID (categorical)
  - Semester number (how far into degree)
- [ ] Train/test split: Use all data up to a cutoff semester for training, holdout the most recent semester(s)
- [ ] Train XGBoost classifier (output: predicted grade A/B/C/D/F)
- [ ] Evaluate: accuracy, confusion matrix, per-course accuracy
- [ ] Compare ML predictions vs current heuristic predictions on the same holdout set
- [ ] Build inference interface: `GradePredictor.predict(student_state, course_code) -> grade`
- [ ] Integrate into `StudentAgent.assign_grade()` — call model instead of `random.choices()`

### Deliverables
- `training/train_grade_model.py` — Training script
- `models/grade_predictor.py` — Inference wrapper
- Saved model artifact (`.joblib` or `.pkl`)
- Evaluation report (accuracy vs heuristic baseline)

---

## Phase 3: Dropout/Retention Model (Weeks 4–5)

**Goal:** Replace the flat `random.random() < dropout_prob` check with a learned risk score.

### Tasks
- [ ] Feature engineering:
  - Cumulative GPA at end of each semester
  - GPA trend (improving / declining)
  - Number of failed courses
  - Number of consecutive low-GPA semesters
  - Credits completed vs expected
  - Course load this semester
  - Year level
- [ ] Label: Did this student drop out after this semester? (binary)
- [ ] Train Logistic Regression as baseline
- [ ] Train XGBoost as comparison
- [ ] Evaluate: AUC-ROC, precision/recall, calibration plot
- [ ] Build inference interface: `DropoutPredictor.predict(student_state) -> dropout_probability`
- [ ] Integrate into `StudentAgent.step()` — replace the hardcoded probability checks

### Deliverables
- `training/train_dropout_model.py`
- `models/dropout_predictor.py`
- Saved model artifact
- Evaluation report

---

## Phase 4: Course Selection Model (Weeks 6–7)

**Goal:** Replace `AdaptiveCourseSelector` priority queue with a data-driven model.

### Tasks
- [ ] Extract course sequences from transcript data (for each student: ordered list of courses taken per semester)
- [ ] Build transition matrix: given a set of completed courses, what courses do students typically take next?
- [ ] Train a first-order Markov chain on these sequences
- [ ] Optionally: train a more expressive model (e.g., sequence-to-set prediction with an RNN or Transformer) if data volume supports it
- [ ] Build inference interface: `CourseSelector.predict(completed_courses, semester) -> list[course_code]`
- [ ] Integrate into `StudentAgent.step()` — replace the `AdaptiveCourseSelector`
- [ ] Validate: compare predicted schedules vs actual historical schedules

### Deliverables
- `training/train_course_model.py`
- `models/course_selector.py`
- Transition matrix artifact
- Evaluation report

---

## Phase 5: Feedback Loop & End-to-End Validation (Weeks 8–9)

**Goal:** Close the loop — make the twin updateable and validate end-to-end.

### Tasks
- [ ] Build `state_sync.py`: given new semester outcomes CSV, update the twin's state and retrain models
- [ ] End-to-end validation:
  1. Initialize twin with real data as of Fall 2023
  2. Run twin forward to predict Spring 2024 outcomes
  3. Compare predicted grades, retention, graduation vs actual Spring 2024 data
  4. Report accuracy metrics
- [ ] Sensitivity analysis: how much does prediction quality degrade as we project further into the future?
- [ ] Document the full pipeline for reproducibility

### Deliverables
- `feedback/state_sync.py`
- `evaluation/validate_twin.py`
- Final validation report with comparison tables
- Updated thesis chapter draft

---

## What We Can Start NOW (Before Getting Real Data)

Even without real USF data, we can build all the infrastructure:

1. **Schema & ETL scaffolding** — Define the expected data format and build the parser
2. **Model interfaces** — Build the `GradePredictor`, `DropoutPredictor`, `CourseSelector` classes with `.predict()` methods that the simulation can call
3. **Integration points** — Modify `StudentAgent` to call the ML interfaces instead of `random.choices()`, with a fallback to the old heuristic if no model is loaded
4. **Synthetic test data** — Generate fake data in the *real data format* so we can test the full pipeline end-to-end

This way, when real data arrives, we just plug it in and train.

---

## Success Criteria

| Metric | Target |
|--------|--------|
| Grade prediction accuracy | > 60% (5-class), better than heuristic baseline |
| Dropout AUC-ROC | > 0.75 |
| Course selection overlap with reality | > 70% of courses match |
| End-to-end graduation rate prediction | Within 5% of actual |
| End-to-end time-to-degree prediction | Within 0.3 years of actual |
